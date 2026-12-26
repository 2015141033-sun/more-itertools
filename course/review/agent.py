"""从固定 Git 对象生成独立的只读审查输入。"""
import json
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
CLI = "codex-cli 0.155.1"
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


def inputs(sha, provider="deepseek"):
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
        config = dict(model=MODEL, effort="medium", cli=CLI)
    else:
        raise ValueError("未知审查后端")
    binding = dict(base=BASE, target=sha, rule=VERSION, **config,
                   source_sha256=digest(src), prompt_sha256=digest(prompt.encode()),
                   schema_sha256=digest(json.dumps(SCHEMA, sort_keys=True).encode()))
    return binding, prompt, changed


def validate(receipt, binding, changed):
    if receipt["binding"] != binding:
        raise ValueError("审查证据与提交、规则或模型配置不匹配")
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


def codex(prompt):
    with tempfile.TemporaryDirectory() as folder:
        exe = shutil.which("codex")
        if not exe or subprocess.check_output([exe, "--version"], cwd=folder, timeout=15).decode().strip() != CLI:
            raise ValueError("需要 " + CLI)
        out = Path(folder) / "result.json"
        (Path(folder) / "schema.json").write_text(json.dumps(SCHEMA), encoding="utf8")
        cmd = [exe, "exec", "--ephemeral", "--skip-git-repo-check",
               "--sandbox", "read-only", "-m", MODEL, "-c", 'model_reasoning_effort="medium"',
               "--output-schema", "schema.json", "-o", "result.json", "-"]
        proc = subprocess.run(cmd, input=prompt.encode(), cwd=folder, capture_output=True, timeout=180)
        if proc.returncode:
            raise RuntimeError("Codex 执行失败，请检查登录、模型与网络")
        return dict(review=json.loads(out.read_text(encoding="utf8")))


def review(binding, prompt, changed, key):
    start = time.monotonic()
    result = deepseek(prompt, key) if binding["model"] == DEEPSEEK else codex(prompt)
    receipt = dict(binding=binding, seconds=round(time.monotonic()-start, 3), **result)
    validate(receipt, binding, changed)
    return receipt
