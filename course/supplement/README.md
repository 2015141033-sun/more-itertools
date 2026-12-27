# D10、D11 补充开发批次

[项目导航](../README.md) · [实验协议](../evaluation/实验协议.md) · [交叉复核标签](labels.csv) · [离线预检记录](precheck/) · [版本校验清单](freeze-v1.1.json)

本目录提供两个补充变更的样例、复核证据、预检和分组统计程序。原批次数据见 [13 对正式实验记录](../formal/)。D10 与 D11 仅计入补充开发批次，独立性及统计范围见实验协议第 6 节。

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

补充配对的原始证据目录为 `course/supplement/online/`。采集锁为 `lock.json`，风险决定归档于 `decisions/`。全部在线证据齐备后，以下命令离线核对 15 对记录，输出 `statistics/pairs.csv`、`metrics.csv` 和 `summary.md`。

```sh
python -B course/supplement/batch.py verify --out ../supplement-replay
```

[补充 CI](../../.github/workflows/course-supplement.yml) 在无补充在线记录时仅执行预检、单元测试及原批次复验。存在该目录时额外核验补充回执与统计结果。

## 版本追溯

清单中的历史文件名按 `course/supplement-freeze-v1.1` 对应的提交解析。交付分支直接核验冻结原文与采集程序的 Git 对象，其余受控文件从当前工作树核验。常规离线复验无需切换分支。

在线采集仅限已获授权的实验执行人，在冻结标签对应的独立工作副本中按冻结时的运行说明执行。可用 `git show course/supplement-freeze-v1.1:course/supplement/README.md` 查看说明。该操作消耗模型额度。禁止覆盖已完成的有效配对。
