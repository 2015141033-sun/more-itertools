# 正式实验复算与图表

[实验报告](../README.md) · [证据索引](../evidence/README.md) · [冻结协议](../../evaluation/实验规则冻结协议.md)

## 数据与口径

[在线记录](../../formal/)按样例编号和目标提交关联[锁定标签](../evidence/E10/labels.csv)、[人工决定](../evidence/E10/decisions/)及[云端判断](../evidence/E10/逐例核对.csv)。正式分析保留 13 对观测，D09 与 V01 的代码变更相同。去重后的应通过类有 5 个变更。详见报告第 5.2 节和第九章。

| 文件 | 内容 |
| --- | --- |
| [pairs.csv](../evidence/E11/pairs.csv) 和 [metrics.csv](../evidence/E11/metrics.csv) | 冻结程序生成的 13 行配对明细和 6 行指标 |
| [逐例明细](../evidence/E11/逐例明细.csv) | 样例所属子集、目标提交、原始判断、失败用例、风险提示、人工决定及耗时 |
| [分组统计](../evidence/E11/分组统计.csv) | 原始三类计数、正负类分母、混淆矩阵、比率及中位耗时 |

## 独立复算

命令均从仓库根目录执行。统计脚本使用 Python 标准库，无需登录模型。`verify_statistics.py` 直接读取归档数据，核对标签及原始文件摘要、配对字段、人工决定、CI 判断和两张扩展表。标签锁保留采集时的文件名，开发集附件位于 E03，留出集附件位于 E10。

```sh
python -B course/report/analysis/verify_statistics.py
```

默认只校验。添加 `--out ../verified-tables` 可将扩展表保存到新目录。以下命令使用[冻结统计程序](../../evaluation/analyze.py)重新生成原始配对表和指标表。需先按[附录 B](../README.md#verification)导入 Git 样例对象。

```sh
python -B course/evaluation/analyze.py course/formal ../recomputed --labels course/report/evidence/E10/labels.csv
```

## 生成图 3–5

绘图脚本读取 E11 的两张扩展表。原图环境为 Python 3.14.10、Pillow 13.0.0 和 Microsoft YaHei。非 Windows 环境可通过 `--font` 和 `--bold-font` 指定中文字体文件。输出目录须为新路径。

```sh
python -m pip install Pillow==13.0.0
python -B course/report/analysis/plot_results.py --out ../recomputed-figures
```

## 字段与精度

- `all` 汇总全部提交，`dev` 为 D01–D09，`holdout` 为 V01–V04。D09 与 V01 的代码树相同，保留两条观测。按不同代码变更计，应通过类有 5 例。
- `baseline` 与 `improved` 对应原始判断。`final` 为在线记录中的门禁结果，`human_decision` 为单独登记的人工决定，二者均不替代原始判断。空白的人工决定表示无提示需要确认。
- 比率用 0 至 1 的小数存储。漏放率、误阻率和待人工复核比例的分母分别为 `should_block`、`should_pass` 和 `n`。`review_count` 与 `REVIEW` 表示同一计数。
- 原始秒数按十进制读取。偶数例的中位数为中间两项的算术平均。指标复算与冻结程序浮点结果的绝对误差须小于 10⁻¹²。报告按未舍入数值计算差值，时间表保留四位小数，图中逐例秒数和百分数保留两位小数。基线组的 AI 调用耗时不适用。
