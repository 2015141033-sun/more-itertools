"""Recompute report tables 8–10 from live observations and locked labels."""
import argparse
import csv
import io
import json
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from statistics import median

REPORT = Path(__file__).resolve().parents[1]
EVIDENCE = REPORT / "evidence"
SUP = REPORT.parent / "supplement"
DEV = [f"D{i:02}" for i in range(1, 10)]
HOLD = [f"V{i:02}" for i in range(1, 5)]
EXTRA = ["D10", "D11"]
IDS = DEV + HOLD + EXTRA
RUNNERS = {
    "original": "7f5bc6ecb3e191d4bd27483c46179e08c5dc577c",
    "additional": "a9ad25de8a91c5715c6947ab31551067572bdc30",
}
NAMES = dict(original="原批次", dev="原开发集", holdout="原留出集",
             additional="补充批次", distinct="合并去重", distinct_dev="去重开发集",
             unseen_holdout="未见留出子集")
GROUPS = {"baseline": "基线", "improved": "改进"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def records(path, *keys):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    index = {tuple(row[k] for k in keys): row for row in rows}
    check(len(index) == len(rows), f"Duplicate keys: {path}")
    return {k[0]: v for k, v in index.items()} if len(keys) == 1 else index


def load(path):
    return json.loads(path.read_bytes(), parse_float=D)


def compare(source, computed, where):
    for key, value in source.items():
        expected = computed[key]
        if isinstance(expected, D):
            ok = abs(D(value) - expected) < D("1e-12")
        else:
            ok = value == str(expected)
        check(ok, f"{where} {key}: {value!r} vs {expected!r}")


def observations():
    labels = records(EVIDENCE / "E10/labels.csv", "id")
    extra = records(SUP / "online/labels.csv", "id")
    pairs = records(SUP / "statistics/pairs.csv", "id")
    replay = records(EVIDENCE / "E14/results/comparison.csv", "id")
    check(set(labels) == set(DEV + HOLD) and set(extra) == set(EXTRA), "Label scope")
    check(set(pairs) == set(replay) == set(IDS), "Evidence scope")
    labels.update(extra)
    rows = []
    for key in IDS:
        batch = "additional" if key in EXTRA else "original"
        folder = SUP / "online" if key in EXTRA else REPORT.parent / "formal"
        live = load(folder / f"{key}.json")
        b, i, binding = live["baseline"], live["improved"], live["binding"]
        agent = i["agent"]
        label = labels[key]["label"]
        check(live["id"] == key and live["mode"] == "live" and
              live["runner"] == RUNNERS[batch] and
              binding["target"] == labels[key]["target"] and
              binding["base"] == "1806a75b836b9eff4a7885a96ece6183f5fb6409" and
              label in ("PASS", "BLOCK"), f"Binding: {key}")
        check(i["agent_valid"] and agent == load(folder / f"receipts/{key}.json"),
              f"Receipt: {key}")
        check(b["upstream"]["passed"] == i["upstream"]["passed"] and
              i["seconds"] >= agent["seconds"] > 0 and b["seconds"] > 0, key)
        failed = [case["id"] for case in i["regression"]["cases"] if not case["passed"]]
        findings = len(agent["review"]["findings"])
        row = dict(id=key, batch=batch, target=binding["target"],
                   source_sha256=binding["source_sha256"], label=label,
                   baseline=b["raw"], improved=i["raw"], final=i["final"],
                   upstream_passed=b["upstream"]["passed"],
                   regression_passed=i["regression"]["passed"],
                   failed_cases=" ".join(failed), findings=findings,
                   human=replay[key]["human"], baseline_seconds=b["seconds"],
                   improved_seconds=i["seconds"], ai_seconds=agent["seconds"],
                   other_seconds=i["seconds"] - agent["seconds"],
                   in_distinct=int(key != "D09"), in_unseen_holdout=int(key in HOLD[1:]))
        compare(pairs[key], dict(row, mode=live["mode"], provider=live["provider"],
                                 cli=binding["cli"]), f"Online {key}")
        compare(replay[key], dict(row, baseline_live=b["raw"], improved_live=i["raw"],
                                  baseline_replay=b["raw"], improved_replay=i["raw"],
                                  baseline_passed=b["upstream"]["passed"],
                                  improved_passed=i["upstream"]["passed"],
                                  receipt_fingerprint=i["review_sha256"], match=True),
                f"Replay {key}")
        check(row["human"] == ("BLOCK" if findings else ""), f"Decision: {key}")
        rows.append(row)
    check(len({r["target"] for r in rows}) == len(IDS), "Target revisions")
    sources = {r["id"]: r["source_sha256"] for r in rows}
    check(len(set(sources.values())) == 14 and sources["D09"] == sources["V01"] and
          labels["D09"]["label"] == labels["V01"]["label"], "Duplicate scope")
    return rows


def ratio(a, b):
    return D(a) / b if b else ""


def summarize(rows, split, group):
    n = len(rows)
    positive = sum(r["label"] == "BLOCK" for r in rows)
    counts = {k: sum(r[group] == k for r in rows) for k in ("PASS", "BLOCK", "REVIEW")}
    check(sum(counts.values()) == n, f"Unknown outcome: {split}/{group}")
    fn = sum(r["label"] == "BLOCK" and r[group] == "PASS" for r in rows)
    tn = counts["PASS"] - fn
    fp = n - positive - tn
    times = [r[group + "_seconds"] for r in rows]
    ai = [r["ai_seconds"] for r in rows] if group == "improved" else []
    return dict(split=split, group=group, n=n, should_block=positive, should_pass=n-positive,
                **counts, TP=positive-fn, FP=fp, TN=tn, FN=fn, miss_rate=ratio(fn, positive),
                false_block_rate=ratio(fp, n-positive), review_count=counts["REVIEW"],
                review_rate=ratio(counts["REVIEW"], n), median_seconds=median(times),
                total_seconds=sum(times), median_ai_seconds=median(ai) if ai else "",
                total_ai_seconds=sum(ai) if ai else "",
                ai_share=ratio(sum(ai), sum(times)) if ai else "")


def compute():
    rows = observations()
    scopes = {
        "original": DEV + HOLD, "dev": DEV, "holdout": HOLD, "additional": EXTRA,
        "distinct": [r["id"] for r in rows if r["in_distinct"]],
        "distinct_dev": DEV[:-1] + EXTRA, "unseen_holdout": HOLD[1:],
    }
    metrics = {}
    for split, keys in scopes.items():
        subset = [r for r in rows if r["id"] in keys]
        for group in GROUPS:
            metrics[split, group] = summarize(subset, split, group)
    for path, splits in [
        (EVIDENCE / "E11/metrics.csv", {"all", "dev", "holdout"}),
        (SUP / "statistics/metrics.csv", set(scopes) - {"dev"}),
    ]:
        frozen = records(path, "split", "group")
        check(set(frozen) == {(s, g) for s in splits for g in GROUPS}, str(path))
        for (s, g), record in frozen.items():
            compare(record, dict(metrics["original" if s == "all" else s, g], split=s),
                    f"{path} {s}/{g}")
    return rows, metrics


def two(x):
    return str(x.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def rate(r, key, num, den):
    return f"{two(r[key]*100)}%（{r[num]}/{r[den]}）" if r[den] else "—"


def table(header, data, text_cols):
    def line(cells):
        return "| " + " | ".join(map(str, cells)) + " |"
    sep = ["---" if j < text_cols else "---:" for j in range(len(header))]
    return "\n".join([line(header), line(sep), *map(line, data)])


def tables(metrics):
    counts, rates, times = [], [], []
    for split, name in NAMES.items():
        for group, label in GROUPS.items():
            r = metrics[split, group]
            counts.append([name, label, r["n"], r["PASS"], r["BLOCK"], r["REVIEW"],
                           r["TP"], r["FP"], r["TN"], r["FN"]])
            rates.append([name, label, rate(r, "miss_rate", "FN", "should_block"),
                          rate(r, "false_block_rate", "FP", "should_pass"),
                          rate(r, "review_rate", "REVIEW", "n")])
        base = metrics[split, "baseline"]["median_seconds"]
        improved = metrics[split, "improved"]
        total = improved["median_seconds"]
        times.append([name, improved["n"], f"{base:.5f}", f"{total:.5f}",
                      f"{total-base:.5f}", f"{improved['median_ai_seconds']:.5f}",
                      two(improved["ai_share"] * 100) + "%"])
    return [
        table("范围 组别 n PASS BLOCK REVIEW TP FP TN FN".split(), counts, 2),
        table("范围 组别 漏放率 误阻率 待人工复核比例".split(), rates, 2),
        table(["范围", "n", "基线", "改进", "中位数之差", "AI 调用", "AI 累计占比"], times, 1),
    ]


def csv_bytes(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write CSVs to a new directory")
    args = parser.parse_args()
    rows, metrics = compute()
    files = {"observations.csv": csv_bytes(rows), "metrics.csv": csv_bytes(list(metrics.values()))}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            (args.out / name).write_bytes(data)
    else:
        for name, data in files.items():
            check((EVIDENCE / "E15" / name).read_bytes() == data, f"Mismatch: {name}")
        report = (REPORT / "README.md").read_text(encoding="utf-8")
        for number, body in enumerate(tables(metrics), 8):
            section = report.split(f"**表 {number}　", 1)[1].split("\n\n", 2)
            check(section[1] == body, f"Mismatch: report table {number}")
    print(f"OK: {len(rows)} pairs, {len(metrics)} metric rows, 18 frozen rows verified")
    if not args.out:
        print("OK: E15 CSVs and report tables 8-10")


if __name__ == "__main__":
    main()
