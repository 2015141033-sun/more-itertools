# 项目 4 实验证据索引

[返回实验报告](../README.md)　[离线复验说明](../README.md#verification)　[统计与绘图](../analysis/README.md)　[统一离线复验](E14/README.md)　[原批次 GitHub Actions](E10/正式复验报告.md)

E10 与 E11 对应原批次 13 对在线记录及其统计。E14 核对两批共 15 对记录与 30 条原始判断，关联补充批次回执和去重统计。E15 对应报告表 8–10 及图 3–5。E16 收录补充批次的云端预检记录。离线回放、预实验及 D05 修正验证不增加正式观测数。

## E01　原批次冻结版本与校验摘要

- [冻结标签.txt](E01/冻结标签.txt)
- [版本清单.json](E01/版本清单.json) · [原批次清单](../../evaluation/freeze-v1.json) · [补充批次清单](../../supplement/freeze-v1.1.json) · [统一实验协议](../../evaluation/实验协议.md)

## E02　历史缺陷与修复差异

- [history.json](E02/history.json)
- [PR1128.diff](E02/PR1128.diff)
- [PR1153.diff](E02/PR1153.diff)

## E03　开发集标注与分歧裁定

- [D01-D09_交叉复核与最终结论.csv](E03/D01-D09_交叉复核与最终结论.csv)
- [D01-D09_独立复核.csv](E03/D01-D09_独立复核.csv)
- [dev_labels.csv](E03/dev_labels.csv)

## E04　D05 边界探针与历史回放

- [codex-D05.json](E04/codex-D05.json)
- [codex-replay.csv](E04/codex-replay.csv)
- [deepseek-D05.json](E04/deepseek-D05.json)
- [deepseek-replay.csv](E04/deepseek-replay.csv)
- [probe.jsonl](E04/probe.jsonl)

## E05　D01 稳定版预实验

- [live.json](E05/live.json)
- [receipt.json](E05/receipt.json)
- [replay.json](E05/replay.json)
- [summary.md](E05/summary.md)

## E06　D02 稳定版预实验

- [live.json](E06/live.json)
- [receipt.json](E06/receipt.json)
- [replay.json](E06/replay.json)
- [summary.md](E06/summary.md)

## E07　门禁、统计与开发回放自检

- [codex-ci.log](E07/codex-ci.log)
- [deepseek-ci.log](E07/deepseek-ci.log)
- [统计测试.log](E07/统计测试.log)
- [门禁测试.log](E07/门禁测试.log)

## E08　GitHub Actions 任务与日志摘录

- [Actions.json](E08/Actions.json)

## E09　D02 客户端兼容性诊断记录

- [D02-01.json](E09/D02-01.json)
- [D02-02.json](E09/D02-02.json)
- [D02-03.json](E09/D02-03.json)

## E10　原批次输入、审查回执与复验

- [正式在线记录与回执](https://github.com/2015141033-sun/more-itertools/tree/eddac83e362e407c0ebc7eb8f02ff599c1507f9c/course/formal)　[归档校验摘要](E10/归档校验.json)
- [留出集交叉复核](E10/V01-V04_交叉复核与最终结论.csv)　[行为标签与依据](E10/labels.csv)　[标签锁定与重复变更记录](E10/labels.lock.json)
- [高风险提示与人工决定](E10/人工复核决定汇总.csv)　[课程 CI 正式任务](https://github.com/2015141033-sun/more-itertools/actions/runs/51980336344/job/160715100350)　[逐例核对](E10/逐例核对.csv)

- [在线逐例摘要](../../formal/summary.md)　[离线复验对照](E10/逐例复验对照.csv)　[课程 CI 复验报告](E10/正式复验报告.md)
- [正式复验日志摘录](E10/正式复验日志摘录.log)　[Actions 运行记录](E10/Actions运行记录.json)

- [留出集启用记录](E10/留出集校验记录.json)　[原始初标](E10/V01-V04_原始初标.json)　[独立复核](E10/V01-V04_独立复核.csv)
- [环境预检](E10/preflight.json)　[首轮执行记录](E10/round-01.run.json)　[配对记录索引](E10/配对记录索引.csv)
- [人工决定](E10/decisions/)　[复核校验记录](E10/复核校验记录.json)　[反例核验](E10/反例核验.json)

## E11　原批次配对数据与分组统计

- [冻结版统计程序](https://github.com/2015141033-sun/more-itertools/blob/7f5bc6ecb3e191d4bd27483c46179e08c5dc577c/course/evaluation/analyze.py)　[配对表](E11/pairs.csv)　[指标表](E11/metrics.csv)
- [逐例明细](E11/逐例明细.csv)包含子集、目标提交、原始判断、失败用例、风险提示数、人工决定和分项耗时。空白人工决定表示无风险提示需要确认。
- [分组统计](E11/分组统计.csv)包含原始三类计数、正负类分母、混淆矩阵、各项比率与耗时中位数。基线组无 AI 调用，相应字段留空。

## E12　有效发现、漏放归因与修正验证

- D02　[变更差异](E12/results/D02.diff)　[测试、审查与判定](E12/results/D02.json)
- D05　[变更差异](E12/results/D05.diff)　[复验明细与异常栈](E12/results/D05.json)　[临时修复差异](E12/results/repair.diff)
- [补充检查](E12/guard.py)　[复验脚本](E12/verify.py)　[运行命令与验收条件](E12/README.md)
- [开发集前后对照](E12/results/results.csv)　[共同父提交](E12/results/parent.json)　[临时修复副本](E12/results/repair.json)　[归档清单](E12/results/manifest.json)

## E13　用户体验评估与界面核验

- [三项维护任务的证据与复验命令](E13/README.md)　[核验脚本](E13/verify_ui.py)　[退出码及校验摘要](E13/terminal/checks.json)
- 状态可见性　[D01 原测试](E13/terminal/D01-unittest.log)　[D01 放行](E13/terminal/D01-replay.log)　[D02 原测试](E13/terminal/D02-unittest.log)　[D02 阻断](E13/terminal/D02-replay.log)
- 错误诊断　[D03 断言日志](E13/terminal/D03-unittest.log)　[改进摘要](E13/terminal/D03-replay.log)　[复验结果](E13/terminal/D03-regression.log)
- 错误预防　[复核模板](E13/terminal/pending-D02.json)　[正确绑定](E13/terminal/D02-matched.log)　[目标错配](E13/terminal/D02-target.log)　[摘要错配](E13/terminal/D02-review_sha256.log)　[回执错配](E13/terminal/D01-wrong-receipt.log)

## E14　两批样例的统一离线复验

- [复验报告与证据导航](E14/README.md) · [复验脚本](E14/verify.py) · [执行日志](E14/results/verification.log)
- [逐例对照表](E14/results/comparison.csv) · [15 份回放记录](E14/results/replay/) · [运行环境及输入输出摘要](E14/results/manifest.json)
- [补充标签与采集锁](../../supplement/online/) · [补充回执](../../supplement/online/receipts/) · [冻结分组指标](../../supplement/statistics/metrics.csv)

## E15　正式配对统计与图表

- [15 对逐例明细](E15/observations.csv) · [7 个范围的分组指标](E15/metrics.csv) · [统计复算及精度说明](../analysis/README.md)
- [两批复算程序](../analysis/final_statistics.py) · [图表生成程序](../analysis/plot_results.py)
- [图 3　分组漏放率](../figures/miss-rates.png)　[图 4　逐例判断](../figures/paired-decisions.png)　[图 5　在线检查耗时](../figures/online-time.png)

## E16　补充批次的课程 CI 预检

- [运行范围与版本](E16/README.md) · [任务及制品元数据](E16/runs.json) · [日志摘录](E16/replay.log)
- [样例清单](../../supplement/samples/index.json) · [知情交叉复核表](../../supplement/labels.csv) · [D10 离线检查](../../supplement/precheck/D10.json) · [D11 离线检查](../../supplement/precheck/D11.json) · [采集锁](../../supplement/online/lock.json)

## E17　两批正式记录的云端复验

- [核验范围与制品摘要](E17/README.md) · [任务元数据](E17/run.json) · [云端日志摘录](E17/replay.log)
