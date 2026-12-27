"""分批汇总经校验的在线配对记录，原始结果中保留重复提交。"""

from pathlib import Path

from evaluation.analyze import export, metrics, require


DEV = tuple(f"D{i:02}" for i in range(1, 10))
EXTRA = ("D10", "D11")
HOLDOUT = ("V01", "V02", "V03", "V04")
ORIGINAL = DEV + HOLDOUT
DISTINCT_DEV = DEV[:-1] + EXTRA
DISTINCT = DISTINCT_DEV + HOLDOUT
UNSEEN = HOLDOUT[1:]
SPLITS = (
    ("original", "原正式批次", ORIGINAL),
    ("additional", "追加批次", EXTRA),
    ("distinct", "合并去重", DISTINCT),
    ("distinct_dev", "去重开发集", DISTINCT_DEV),
    ("holdout", "原留出集", HOLDOUT),
    ("unseen_holdout", "开发阶段未见的留出集", UNSEEN),
)
GROUPS = {"baseline": "基线", "improved": "改进"}


def ratio(num, den):
    return f"{num}/{den} ({num / den:.1%})" if den else "—（无分母）"


def write_stats(rows, out: Path):
    """调用方先核验提交、补丁、标注与回执，再用完整两批原始记录调用。"""
    by_id = {r["id"]: r for r in rows}
    require(len(rows) == len(by_id) and set(by_id) == set(ORIGINAL + EXTRA),
            "须提供 D01–D11、V01–V04 各一条配对记录")
    for r in rows:
        require(r["mode"] == "live", "离线回放不能计入在线统计")
        require(r["label"] in ("BLOCK", "PASS"), "缺少已复核标签")
        require(all(r[g] in ("BLOCK", "PASS", "REVIEW") for g in GROUPS),
                "存在无效的原始判定")
    require(by_id["D09"]["label"] == by_id["V01"]["label"], "重复变更的人工标签不一致")
    details = [
        dict(by_id[name], batch="additional" if name in EXTRA else "original",
             in_distinct=int(name in DISTINCT), in_unseen_holdout=int(name in UNSEEN))
        for name in ORIGINAL + EXTRA
    ]
    summary = [
        "# 追加配对实验及去重分析",
        "",
        "保留冻结的 13 对在线记录。D10、D11 在原实验结束后另行评测，均属于补充开发样例。"
        "合并统计横跨两个批次，耗时仅作描述，不能当作一次连续重跑的测量。",
        "",
        "D09 与 V01 的代码变更相同。合并时按预定规则保留 V01、剔除 D09。"
        "去重开发集含 D01–D08 和 D10–D11。原留出集含 V01–V04，"
        "其中仅 V02–V04 的变更未在开发阶段出现。追加样例不能补作开题时预留的检验样例。",
        "",
        "| 样本范围 | 流程 | 样本数 | 应通过 | 应阻断 | 漏放率 | 误阻率 | 待复核率 | 中位耗时（秒） |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    stats = []
    for split, title, names in SPLITS:
        subset = [by_id[name] for name in names]
        for group, text in GROUPS.items():
            m = metrics(subset, group)
            positive = m["TP"] + m["FN"]
            negative = m["TN"] + m["FP"]
            stats.append(dict(split=split, group=group, **m))
            summary.append(
                f"| {title} | {text} | {len(subset)} | {negative} | {positive} "
                f"| {ratio(m['FN'], positive)} | {ratio(m['FP'], negative)} "
                f"| {ratio(m['review_count'], len(subset))} | {m['median_seconds']:.4f} |"
            )
    summary.extend([
        "",
        "应阻断为正类。按人工复核前的原始判断计分，BLOCK 和 REVIEW 均暂停自动放行。"
        "漏放率为 FN / (TP + FN)，误阻率为 FP / (FP + TN)。某类无样本时，其比率留空。",
        "",
        "见 [逐例记录](pairs.csv) 和 [完整计数与指标](metrics.csv)。"
        "逐例表的 in_distinct 和 in_unseen_holdout 分别标记是否纳入合并去重和未见留出分析。",
    ])
    export(out / "pairs.csv", details)
    export(out / "metrics.csv", stats)
    with (out / "summary.md").open("x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(summary) + "\n")
