"""CI 只回放已登记的证据，单个样例是否放行以 run.py 为准。"""
import argparse
import sys
from pathlib import Path

from run import agent, main, read

PROVIDERS = ("deepseek", "codex")
DEV = [f"D{i:02}" for i in range(1, 10)]
FORMAL = DEV + [f"V{i:02}" for i in range(1, 5)]


def formal_provider():
    rows = [read(Path("course/formal") / f"{name}.json") for name in FORMAL]
    providers = {row.get("provider") for row in rows}
    if len(providers) != 1 or not providers.issubset(PROVIDERS):
        sys.exit("正式记录缺少有效后端或混用了多个后端")
    provider = providers.pop()
    if provider == "codex" and any(row.get("binding", {}).get("cli") != agent.CLI for row in rows):
        sys.exit("正式实验必须统一使用 " + agent.CLI)
    return provider


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=PROVIDERS)
    parser.add_argument("--out", type=Path, default=Path("course-output"))
    parser.add_argument("--detect-formal", action="store_true")
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    if args.detect_formal:
        print(formal_provider())
        sys.exit(0)
    ids = FORMAL if args.formal else DEV
    provider = formal_provider() if args.formal else (args.provider or "deepseek")
    if args.provider and args.provider != provider:
        parser.error("指定后端与正式记录不符")
    params = ["--provider", provider, "--replay"]
    out = args.out
    if args.formal:
        out /= "formal"
        params += ["course/formal/receipts", "--frozen"]
    params += ["--out", str(out)]
    if main(ids + params) == 2:
        sys.exit(2)
    states = set()
    for name in ids:
        record = read(out / (name + ".json"))
        result = record["improved"]
        if not result["agent_valid"]:
            sys.exit(f"{name} 审查证据无效")
        if args.formal:
            original = read(Path("course/formal") / (name + ".json"))
            if (original["mode"] != "live" or original["binding"] != record["binding"]
                    or original["rule_files"] != record["rule_files"]
                    or original["baseline"]["raw"] != record["baseline"]["raw"]
                    or original["improved"]["agent"] != result["agent"]
                    or original["improved"]["raw"] != result["raw"]):
                sys.exit(f"{name} 正式记录与复验不一致")
        states.add(result["raw"])
    print(provider, len(ids), "份审查证据有效。实际状态", sorted(states), "自检成功不代表全部允许合并。")
