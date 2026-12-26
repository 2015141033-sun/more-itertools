"""从固定 Git 对象生成独立的只读审查输入。"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from check import BASE, digest, git

ROOT = Path(__file__).resolve().parent
FILE = "more_itertools/more.py"
VERSION = "NR-1.0"
MODEL = "gpt-6.3-astra"
CLI = "codex-cli 0.180.0"
LEGACY_CLI = "codex-cli 0.155.1"
DEEPSEEK = "deepseek-flash"
API = "https://api.deepseek.com/chat/completions"
OPTIONS = dict(thinking={"type": "enabled"}, max_tokens=8192,
               response_format={"type": "json_object"})
TEXT = {"type": "string"}


def obj(**fields):
    return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)


ITEM = obj(file=dict(type="string", enum=[FILE]), line=dict(type="integer"),
           kind=dict(type="string", enum=["NR01", "NR02"]),
           severity=dict(type="string", enum=["high", "uncertain"]),
           evidence=TEXT, verify=TEXT)
SCHEMA = obj(summary=TEXT, findings=dict(type="array", items=ITEM))


def replay_version(versions):
    """Only a single, known CLI version is admissible in a replay batch."""
    if not versions or any(v not in (LEGACY_CLI, CLI) for v in versions):
        raise ValueError("Codex 回执缺少 CLI 版本或版本不受支持")
    if len(set(versions)) != 1:
        raise ValueError("同批回放禁止混用 Codex CLI 版本")
    return versions[0]


def inputs(sha, provider="deepseek", *, replay_cli=None):
    if not re.fullmatch("[0-9a-f]{40}", sha) or git("rev-parse", sha + "^@").decode().split() != [BASE]:
        raise ValueError("目标必须是固定基线的独立子提交")
    if git("diff", "--name-only", BASE, sha).decode().splitlines() != [FILE]:
        raise ValueError("超出课程检查范围")
    src = git("show", sha + ":" + FILE)
    lines = src.decode().splitlines()
    start = lines.index("class numeric_range(Sequence):")
    end = next(i for i in range(start+1, len(lines)) if lines[i].startswith(("def ", "class ")))
    patch = git("diff", "--no-ext-diff", "--no-color", "--abbrev=40", "-U0", BASE, sha, "--", FILE).decode()
    changed = set()
    for n, size in re.findall(r"^@@ .*? \+(\d+)(?:,(\d+))? @@", patch, re.M):
        changed.update(range(int(n), int(n)+int(size or 1)))
    if not changed or not all(start < n <= end for n in changed):
        raise ValueError("变更行超出 numeric_range")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf8")
    code = "\n".join(f"{i+1}: {lines[i]}" for i in range(start, end))
    prompt = f"{skill}\n变更如下\n{patch}\n目标源码\n{code}"
    if provider == "deepseek":
        config = dict(model=DEEPSEEK, api=API, options=OPTIONS)
        prompt += f"\n新增行仅限 {sorted(changed)}。只输出符合以下 JSON Schema 的 JSON 对象。\n{json.dumps(SCHEMA)}"
    elif provider == "codex":
        version = CLI if replay_cli is None else replay_version([replay_cli])
        config = dict(model=MODEL, effort="medium", cli=version)
    else:
        raise ValueError("未知审查后端")
    binding = dict(base=BASE, target=sha, rule=VERSION, **config,
                   source_sha256=digest(src), prompt_sha256=digest(prompt.encode()),
                   schema_sha256=digest(json.dumps(SCHEMA, sort_keys=True).encode()))
    return binding, prompt, changed


def validate(receipt, binding, changed):
    if receipt["binding"] != binding:
        raise ValueError("审查证据与提交、规则或模型配置不匹配")
    if binding["model"] == MODEL and "execution" in receipt:
        expected = dict(cli=binding["cli"], returncode=0, event_matches_output=True)
        if receipt["execution"] != expected:
            raise ValueError("CLI 执行记录与绑定信息不一致")
    if binding["model"] == DEEPSEEK and (receipt["response_model"] != DEEPSEEK or not receipt["request_id"]):
        raise ValueError("缺少有效的 DeepSeek 返回标识")
    result = receipt["review"]
    if not isinstance(result, dict) or set(result) != set(SCHEMA["required"]):
        raise ValueError("审查结果结构错误")
    if not isinstance(result["summary"], str) or not result["summary"].strip() or not isinstance(result["findings"], list):
        raise ValueError("审查结果不完整")
    for row in result["findings"]:
        if not isinstance(row, dict) or set(row) != set(ITEM["required"]):
            raise ValueError("发现字段不完整")
        if type(row["line"]) is not int or row["line"] not in changed:
            raise ValueError("发现未定位到新增行")
        for key, spec in ITEM["properties"].items():
            if key != "line" and (not isinstance(row[key], str) or not row[key].strip()
                                  or row[key] not in spec.get("enum", [row[key]])):
                raise ValueError("无效发现字段 " + key)
    return result


def deepseek(prompt, key):
    if not key:
        raise ValueError("缺少 DEEPSEEK_API_KEY")
    body = dict(model=DEEPSEEK, messages=[dict(role="user", content=prompt)], **OPTIONS)
    req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            data = json.load(response)
        choice = data["choices"][0]
        if choice["finish_reason"] != "stop":
            raise ValueError("模型未完成审查")
        return dict(request_id=data["id"], response_model=data["model"], usage=data["usage"],
                    review=json.loads(choice["message"]["content"]))
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"DeepSeek 请求失败 HTTP {error.code}") from None
    except (KeyError, TypeError, IndexError, json.JSONDecodeError):
        raise ValueError("DeepSeek 响应格式不完整") from None


def codex_command(folder):
    # An explicit npm JS entry avoids PATH collisions with the desktop app.
    path = os.getenv("COURSE_CODEX_BIN") or shutil.which("codex")
    if not path or not Path(path).is_file():
        raise ValueError("未找到 Codex，请设置 COURSE_CODEX_BIN 或检查 PATH")
    exe = str(Path(path).resolve())
    command = ["node", exe] if exe.endswith(".js") else [exe]
    version = subprocess.check_output(command + ["--version"], cwd=folder, timeout=15).decode().strip()
    if version != CLI:
        raise ValueError(f"在线审查需要 {CLI}，实际为 {version}。请检查 COURSE_CODEX_BIN 或 PATH")
    return command


def codex(prompt):
    with tempfile.TemporaryDirectory() as folder:
        command = codex_command(folder)
        out = Path(folder) / "result.json"
        (Path(folder) / "schema.json").write_text(json.dumps(SCHEMA), encoding="utf8")
        cmd = [*command, "exec", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "read-only", "-m", MODEL, "-c", 'model_reasoning_effort="medium"',
               "--json", "--output-schema", "schema.json", "-o", "result.json", "-"]
        proc = subprocess.run(cmd, input=prompt.encode(), cwd=folder, capture_output=True, timeout=180)
        if proc.returncode:
            if b"model_not_in_accessible_catalog" in proc.stdout + proc.stderr:
                raise RuntimeError(f"{CLI} 当前登录环境无法访问 {MODEL}")
            raise RuntimeError(f"Codex 退出码 {proc.returncode}，请检查登录、模型与网络")
        review = json.loads(out.read_text(encoding="utf8"))
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        completed = [e for e in events if e.get("type") == "turn.completed"]
        items = [e["item"] for e in events if e.get("type") == "item.completed"]
        messages = [i["text"] for i in items if i["type"] == "agent_message"]
        if (len(completed) != 1 or not messages or json.loads(messages[-1]) != review
                or any(i["type"] not in ("agent_message", "reasoning") for i in items)):
            raise ValueError("Codex 事件不完整、存在额外操作或最终消息与输出文件不一致")
        return dict(review=review, usage=completed[0].get("usage"),
                    execution=dict(cli=CLI, returncode=proc.returncode, event_matches_output=True))


def review(binding, prompt, changed, key):
    if binding["model"] != DEEPSEEK and binding.get("cli") != CLI:
        raise ValueError("历史 CLI 版本仅可回放")
    start = time.monotonic()
    result = deepseek(prompt, key) if binding["model"] == DEEPSEEK else codex(prompt)
    receipt = dict(binding=binding, seconds=round(time.monotonic()-start, 3), **result)
    validate(receipt, binding, changed)
    return receipt
