"""CI 只回放已登记的证据，单个样例是否放行以 run.py 为准。"""
import argparse
import sys
from pathlib import Path

from run import main, read

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["deepseek", "codex"], default="deepseek")
    parser.add_argument("--formal", action="store_true")
    args = parser.parse_args()
    ids = [f"D{i:02}" for i in range(1, 10)]
    params = ["--provider", args.provider, "--replay"]
    out = Path("course-output")
    if args.formal:
        if args.provider != "deepseek":
            parser.error("正式实验仅使用 DeepSeek")
        ids += [f"V{i:02}" for i in range(1, 5)]
        out /= "formal"
        params += ["course/formal/receipts", "--frozen", "--out", str(out)]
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
    print(args.provider, len(ids), "份审查证据有效。实际状态", sorted(states), "自检成功不代表全部允许合并。")
