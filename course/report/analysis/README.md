# 正式实验统计与图表复现

[实验报告](../README.md) · [实验协议](../../evaluation/实验协议.md) · [统一复验](../evidence/E14/README.md) · [证据索引](../evidence/README.md)

## 数据来源与报告对应关系

统计单位为同一目标提交上的一对在线检查。原批次 13 对，补充批次 2 对。每个编号按目标提交关联标签和审查回执。图 4、图 5 保留全部 15 对记录。图 3 比较 14 个独立变更及其两个子集。

| 数据与程序 | 用途 |
| --- | --- |
| [原批次记录](../../formal/) · [原标签](../evidence/E10/labels.csv) · [补充记录](../../supplement/online/) · [补充标签](../../supplement/online/labels.csv) | 人工标签、原始判断、测试结果、审查回执与在线耗时 |
| [原批次统计](../evidence/E11/metrics.csv) · [分批与去重统计](../../supplement/statistics/metrics.csv) | 冻结程序分别输出 6 行和 12 行指标，原批次总体、原留出集在两份结果中均有记录 |
| [在线配对表](../../supplement/statistics/pairs.csv) · [离线复验对照表](../evidence/E14/results/comparison.csv) | 两批配对、测试结果、回执指纹、风险决定与复验判断的核验依据 |
| [E15 逐例明细](../evidence/E15/observations.csv) | 15 个目标提交的分组标记、判定、测试证据、风险提示数与分项耗时，对应图 4、图 5 |
| [E15 分组指标](../evidence/E15/metrics.csv) | 7 个统计范围各含基线组和改进组，共 14 行，对应表 8–10 和图 3 |

## 统计范围与精度

- `original` 为 D01–D09、V01–V04，分为 `dev` 和 `holdout`。`additional` 为 D10、D11。补充批次没有应阻断变更，漏放率在 CSV 中留空，报告以“—”表示。
- `distinct` 在共同父提交下按目标源码 SHA-256 去重。D09 与 V01 相同，保留 V01。`distinct_dev` 为 D01–D08、D10、D11。`unseen_holdout` 为 V02–V04，属于原留出集的子集。两批耗时合并值仅作描述。
- `baseline` 与 `improved` 为原始判断。`final` 为在线门禁结果，`human` 为单独登记的人工决定。`REVIEW` 与 `review_count` 是同一计数。原始 BLOCK 和 REVIEW 均计为拦截。
- 比率以 0 至 1 的小数存储。漏放率、误阻率和待人工复核比例的分母依次为 `should_block`、`should_pass` 和 `n`。`ai_share` 为改进组 AI 累计耗时占该组累计耗时的比例。基线组无 AI 调用，对应字段留空。
- 原始秒数按十进制读取。偶数项中位数取中间两项的算术平均。表 10 的中位数及差值保留五位小数，图 5 的逐例秒数及各图表百分数四舍五入至两位。差值及占比均按未舍入值计算。
- [冻结程序摘要](../../supplement/statistics/summary.md)以浮点数显示四位小数。合并去重基线中位数为 0.58975 秒，摘要显示 0.5897 秒。对应指标按 CSV 数值核验，绝对误差须小于 10⁻¹²。

## 复算与校验

命令从仓库根目录执行。统计校验仅需 Python 标准库，无需模型账号。所有 `--out` 参数均指向新目录。

```sh
python -I -B course/report/evidence/E14/verify.py
python -B course/report/analysis/verify_statistics.py
python -B course/report/analysis/final_statistics.py
```

[原批次校验程序](verify_statistics.py)核对原始文件、标签、人工决定、云端判断与 E11 扩展表。[两批复算程序](final_statistics.py)从在线 JSON 重算指标，核对两份冻结统计表及逐例复验结果，并逐字节比对 E15 两张 CSV、逐表核对报告表 8–10。导出副本可使用以下命令。

```sh
python -B course/report/analysis/final_statistics.py --out ../recomputed-statistics
```

## 生成图 3–5

[绘图程序](plot_results.py)与报告表格共用同一套复算函数。原图宽度为 2400 像素，环境为 Python 3.14.10、Pillow 13.0.0 和 Microsoft YaHei。其他环境可通过 `--font` 和 `--bold-font` 指定常规与粗体中文字体，字体变化可能影响图像字节。

```sh
python -m pip install Pillow==13.0.0
python -B course/report/analysis/plot_results.py --out ../recomputed-figures
```

## 原批次扩展表与冻结统计

[原批次独立复算](verify_statistics.py)对应 E11 的[逐例明细](../evidence/E11/逐例明细.csv)与[分组统计](../evidence/E11/分组统计.csv)。默认只校验，添加 `--out ../verified-tables` 可将扩展表保存到新目录。以下命令使用[冻结统计程序](../../evaluation/analyze.py)重新生成原始配对表和指标表。需先按[附录 B](../README.md#verification)导入 Git 样例对象。

```sh
python -B course/evaluation/analyze.py course/formal ../recomputed --labels course/report/evidence/E10/labels.csv
```
