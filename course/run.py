"""在仓库根目录执行 python -B course/run.py --help。"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import check

sys.path.insert(0, str(check.HERE / "review"))
import agent
import gate


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def run(row, args, key):
    name, sha = row["id"], row["target"]
    binding, prompt, changed = agent.inputs(sha, args.provider, replay_cli=args.replay_cli)
    if row["base"] != check.BASE or row["source_sha256"] != binding["source_sha256"]:
        raise ValueError("样例清单校验失败")
    record = dict(id=name, provider=args.provider, binding=binding, file=agent.FILE, lines=sorted(changed),
                  started=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                  system=platform.platform(), runner=check.git("rev-parse", "HEAD").decode().strip(),
                  mode="live" if args.live else "replay", ci=os.getenv("GITHUB_RUN_ID", "local"),
                  attempt=os.getenv("GITHUB_RUN_ATTEMPT"), rule_files={
                      p.name: check.digest(p.read_text(encoding="utf8").encode())
                      for p in [Path(__file__), Path(agent.__file__), Path(gate.__file__),
                                Path(check.__file__), check.HERE / "worker.py", check.HERE / "cases.py",
                                agent.ROOT / "SKILL.md"]})
    base = gate.tests(sha, "upstream")
    gate.verify(base, binding, "upstream")
    record["baseline"] = dict(raw="PASS" if base["status"] == "PASS" else "BLOCK",
                              seconds=base["seconds"], upstream=base)
    start = time.monotonic()
    reports = {s: gate.tests(sha, s) for s in ("upstream", "regression")}
    if args.live:
        try:
            receipt = agent.review(binding, prompt, changed, key)
            save(args.out / "receipts" / (name + ".json"), receipt)
        except (RuntimeError, ValueError, OSError, TimeoutError, subprocess.SubprocessError) as error:
            receipt = {"error": str(error)}
    else:
        receipt = args.receipts.get(name, {"error": "无审查记录"})
    human = read(args.human) if args.human else None
    decision = gate.decide(binding, changed, reports, receipt, human)
    if decision["agent_valid"] and receipt["review"]["findings"] and not human:
        save(args.out / "pending" / (name + ".json"),
             dict(target=sha, review_sha256=decision["review_sha256"], reviewer="",
                  at="", decision="", reason=""))
    record["improved"] = dict(**decision, **reports, agent=receipt,
                              seconds=round(time.monotonic()-start, 4))
    return record


def summary(data):
    b, a, g = data["binding"], data["improved"], data["baseline"]
    r = a["regression"]
    icon = {"PASS": "🟢", "BLOCK": "🔴", "REVIEW": "🟡"}[a["final"]]
    client = f" · {b['cli']}" if "cli" in b else ""
    lines = [f"### {icon} {data['id']} · {a['final']} · {b['rule']} · {b['model']}{client} · {data['mode']}",
             f"基线判断 {g['raw']} ｜ 自动判断 {a['raw']} ｜ 原测试 {a['upstream']['passed']}/19 ｜ 回归 {r['passed']}/20",
             f"基线 `{b['base']}` ｜ AI 证据{'有效' if a['agent_valid'] else '无效'}",
             f"目标 `{b['target']}` ｜ 变更 `{data['file']}`",
             *a["reasons"]]
    for case in r["cases"]:
        if not case["passed"]:
            lines.append(f"- {case['id']} `{case['args']} {case['operation']}` 预期 {case['expected']}，实际 {case.get('actual', case.get('error'))}")
    review = a["agent"]["review"] if a["agent_valid"] else {}
    lines.append(review.get("summary", a["agent"].get("error", "请重新审查")))
    for item in review.get("findings", []):
        lines.append(f"- {item['kind']} · {item['severity']} · L{item['line']} {item['evidence']} 建议：{item['verify']}")
    if a["human"]:
        lines.append(f"复核人 {a['human']['reviewer']} · {a['human']['decision']} · {a['human']['reason']}")
    elif review.get("findings"):
        lines.append(f"请对照源码和反例填写 `pending/{data['id']}.json`。人工放行不能覆盖失败测试。")
    lines.append(f"复验测试 `{r['command']}`")
    return "\n\n".join(lines) + "\n\n"


def main(argv=None):
    key = os.environ.pop("DEEPSEEK_API_KEY", "")
    p = argparse.ArgumentParser(description="默认回放开发集。正式实验使用 --live 和全新输出目录。")
    p.add_argument("ids", nargs="*")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay", type=Path, nargs="?", const=True)
    p.add_argument("--provider", choices=["deepseek", "codex"], help="显式选择即在线调用，除非指定 --replay")
    p.add_argument("--env-file", type=Path, help="仅本地在线审查读取")
    p.add_argument("--out", type=Path, default=Path("course-output"))
    p.add_argument("--human", type=Path)
    p.add_argument("--frozen", action="store_true", help="仅规则冻结后允许显式指定 V 组")
    p.add_argument("--test", choices=["upstream", "regression"])
    p.add_argument("--sha")
    args = p.parse_args(argv)
    args.live = args.live or (args.provider is not None and args.replay is None)
    args.provider = args.provider or "deepseek"
    if args.replay is None or args.replay is True:
        args.replay = agent.ROOT / "deepseek" if args.provider == "deepseek" else agent.ROOT
    if args.test and args.sha:
        agent.inputs(args.sha)
        report = gate.tests(args.sha, args.test)
        print(json.dumps(report, ensure_ascii=False))
        return int(report["status"] != "PASS")
    if args.test or args.sha:
        p.error("--test 和 --sha 必须同时指定")
    if args.live and (os.getenv("GITHUB_ACTIONS") or args.human):
        p.error("CI 和人工复核只允许回放")
    if args.env_file:
        if not args.live or args.provider != "deepseek":
            p.error("--env-file 仅供 DeepSeek 在线审查")
        config = {}
        for line in args.env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() in ("DEEPSEEK_MODEL", "DEEPSEEK_API_KEY"):
                config[name.strip()] = value.strip().strip("\"'")
        if config.get("DEEPSEEK_MODEL", agent.DEEPSEEK) != agent.DEEPSEEK:
            p.error("模型与实验配置不一致")
        key = config.get("DEEPSEEK_API_KEY", "")
    if args.live and args.provider == "deepseek" and not key:
        p.error("请配置 DEEPSEEK_API_KEY 或指定 --env-file")
    ids = args.ids or [f"D{i:02}" for i in range(1, 10)]
    if len(set(ids)) != len(ids) or (args.human and len(ids) != 1):
        p.error("样例不能重复，人工决定只适用于单个样例")
    if args.out.exists():
        p.error("输出目录已存在，请指定新的 --out")
    for name in ids:
        if not re.fullmatch("D0[1-9]|V0[1-4]" if args.frozen else "D0[1-9]", name):
            p.error("样例无效或留出集尚未启用")
    args.replay_cli = None
    if not args.live:
        try:
            args.receipts = {name: read(path) for name in ids
                             if (path := args.replay / (name + ".json")).is_file()}
            if args.provider == "codex" and args.receipts:
                args.replay_cli = agent.replay_version(
                    [r["binding"]["cli"] for r in args.receipts.values()])
                if (args.replay.resolve() == agent.ROOT.resolve()
                        and args.replay_cli != agent.LEGACY_CLI):
                    p.error("内置 Codex 开发集应使用原始 0.155.1 回执")
                if args.frozen and args.replay_cli != agent.CLI:
                    p.error("冻结实验只接受 " + agent.CLI)
        except (KeyError, TypeError, ValueError, OSError) as error:
            p.error(f"无法核验回执：{error}")
    elif args.provider == "codex":
        try:
            agent.codex_command(Path.cwd())
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            p.error(f"Codex 版本预检失败：{error}")
    code = 0
    for name in ids:
        try:
            group = "review/extra" if name == "D09" else "dev" if name.startswith("D") else "holdout"
            row, = [r for r in check.load_json(group + "/index.json") if r["id"] == name]
            data = run(row, args, key)
            message = summary(data)
            save(args.out / (name + ".json"), data)
            code = max(code, int(data["improved"]["final"] != "PASS"))
        except Exception as error:
            message = f"### 🔴 {name} · ERROR · 禁止放行\n\n{error}\n\n"
            save(args.out / (name + ".json"), dict(id=name, error=str(error), status="ERROR"))
            code = 2
        print(message, flush=True)
        for path in [args.out / "summary.md", os.getenv("GITHUB_STEP_SUMMARY")]:
            if path:
                with open(path, "a", encoding="utf8") as f:
                    f.write(message)
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    sys.exit(main())
