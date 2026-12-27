# D10、D11 补充开发批次

[项目导航](../README.md) · [实验协议](../evaluation/实验协议.md) · [交叉复核标签](labels.csv) · [离线预检记录](precheck/) · [版本校验清单](freeze-v1.1.json)

本目录收录 D10、D11 的配对结果、审查回执与分组统计。[原批次 13 对记录](../formal/)独立归档。两个新增变更均属于补充开发集，独立性及统计范围见实验协议第 6 节。

## 在线配对结果

| 样例 | 人工标签 | 基线判断 | 改进判断 | 基线耗时（秒） | 改进耗时（秒） | AI 审查耗时（秒） | 风险项 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| [D10](online/D10.json) | PASS | PASS | PASS | 0.5491 | 13.9399 | 13.100 | [0](online/receipts/D10.json) |
| [D11](online/D11.json) | PASS | PASS | PASS | 0.5276 | 12.1366 | 11.286 | [0](online/receipts/D11.json) |

[采集锁](online/lock.json)绑定冻结提交、运行环境、代码及[标签副本](online/labels.csv)。两项均采用首轮有效结果，无补跑。基线组与改进组每例均通过 19 项上游测试，改进组另通过 20 项回归测试。两份回执均无风险提示，无需追加人工决定。补充批次误阻率为 0/2，两项均为应通过样例，漏放率不适用。

[统一离线复验](../report/evidence/E14/README.md) · [报告分组指标](../report/evidence/E15/metrics.csv) · [统计范围与精度](../report/analysis/README.md) · [15 对逐例数据](statistics/pairs.csv) · [12 行分组指标](statistics/metrics.csv)

## 离线预检

从包含完整 Git 历史的仓库根目录执行，输出路径须为新目录。以下命令只读取本地 Git 对象和存档证据。

```sh
python -B course/supplement/batch.py check --out ../supplement-precheck
python -B course/supplement/test_batch.py
python -B course/supplement/test_stats.py
```

[样例清单](samples/index.json)给出父提交、目标提交、补丁及源码摘要。预检核对 15 个提交和 14 项独立变更，分项运行 19 项上游测试、20 项回归测试及 6 项 E12 极端 Decimal 检查。原 13 对回执可按[正式批次说明](../evaluation/正式配对实验.md)单独复验。

## 证据与统计

| 文件 | 核查内容 |
| --- | --- |
| [D10](samples/D10.patch)、[D11](samples/D11.patch) | 相对于同一基线的两项独立变更 |
| [复核表](labels.csv)与[空白模板](review.csv) | 目标提交、人工判断、复核人、日期及行为依据 |
| [离线预检](precheck/) | 仅包含测试证据，不进入在线计分 |
| [批次核验程序](batch.py) | 版本绑定、回执校验、单例故障恢复及离线回放 |
| [分组统计](stats.py) | 原批次、补充批次、合并去重、去重开发集、原留出集及未见留出变更 |

补充配对的原始证据目录为 `course/supplement/online/`。采集锁为 `lock.json`，两份回执均无风险提示，未生成风险决定。以下命令离线核对 15 对记录，回放 D10、D11 并在新目录输出 `statistics/pairs.csv`、`metrics.csv` 和 `summary.md`。

```sh
python -B course/supplement/batch.py verify --out ../supplement-replay
```

[补充 CI](../../.github/workflows/course-supplement.yml) 在无补充在线记录时仅执行预检、单元测试及原批次复验。存在该目录时额外核验补充回执与统计结果。[第 2 次运行记录](../report/evidence/E16/README.md)对应预检与原批次回放，正式补充回执的本地复验见 [E14](../report/evidence/E14/README.md)，云端复验见 [E17](../report/evidence/E17/README.md)。

## 版本追溯

清单中的历史文件名按 `course/supplement-freeze-v1.1` 对应的提交解析。交付分支直接核验冻结原文与采集程序的 Git 对象，其余受控文件从当前工作树核验。常规离线复验无需切换分支。

在线采集仅限已获授权的实验执行人，在冻结标签对应的独立工作副本中按冻结时的运行说明执行。可用 `git show course/supplement-freeze-v1.1:course/supplement/README.md` 查看说明。该操作消耗模型额度。禁止覆盖已完成的有效配对。
