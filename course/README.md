# 项目 4　numeric_range 回归检测与代码审查

**研究对象**　more-itertools 11.0.2 的切片与反向迭代　·　**交付分支**　`course/supplement`

[实验协议](evaluation/实验协议.md) · [实验报告](report/README.md) · [证据索引](report/evidence/README.md) · [15 例统一离线复验](report/evidence/E14/README.md) · [复验指南](report/README.md#verification)

## 交付材料

| 内容 | 文件入口 |
| --- | --- |
| 问题与设计 | [历史缺陷与基线](report/evidence/E02/) · [系统设计与实验报告](report/README.md) |
| 源码与规则 | [目标源码](../more_itertools/more.py) · [Review Skill](review/SKILL.md) · [模型接口](review/agent.py) · [门禁](review/gate.py) · [回归测试](cases.py) · [环境说明](review/README.md) |
| 样例与标签 | [D01–D08](dev/) · [D09](review/extra/) · [D10、D11](supplement/samples/) · [V01–V04](holdout/) · [原批次标签](report/evidence/E10/labels.csv) · [补充标签](supplement/labels.csv) |
| 实验记录 | [原批次数据](formal/) · [原审查回执](formal/receipts/) · [人工决定](report/evidence/E10/decisions/) · [补充批次记录](supplement/online/) · [补充回执](supplement/online/receipts/) |
| 统计与案例 | [分组指标与耗时](report/evidence/E15/metrics.csv) · [逐例明细](report/evidence/E15/observations.csv) · [复算与绘图](report/analysis/README.md) · [D05 修正复验](report/evidence/E12/README.md) |
| 复现与体验评估 | [课程 CI](../.github/workflows/course-review.yml) · [补充 CI](../.github/workflows/course-supplement.yml) · [原批次 CI 记录](report/evidence/E10/正式复验报告.md) · [补充 CI 预检](report/evidence/E16/README.md) · [15 对云端复验](report/evidence/E17/README.md) · [复验与界面证据](report/evidence/E13/README.md) |

## 样本与结果范围

全部 15 个目标提交均以 `1806a75b836b9eff4a7885a96ece6183f5fb6409` 为唯一父提交。D09 与 V01 的代码内容相同，合并去重后为 14 个独立变更。原始记录保留两项，去重分析保留 V01。原批次独立变更中有 5 项应通过、7 项应阻断，两批合并去重后各有 7 项。原留出集中 V02–V04 为开发阶段未见变更。

[原正式批次](evaluation/正式配对实验.md)包含 13 对记录。[补充开发批次](supplement/README.md)包含 D10、D11 两对独立在线记录，两个样例在两组中均判为 PASS。[逐例表](supplement/statistics/pairs.csv)保留全部 15 对记录，[分组指标](supplement/statistics/metrics.csv)分别列示两个批次和去重结果。两批的执行条件、统计分组和冻结依据见[实验协议](evaluation/实验协议.md)。

## 离线复验

[统一复验](report/evidence/E14/README.md)覆盖原批次 13 例和补充批次 2 例。完整 Git 仓库应包含两枚冻结标签。从仓库根目录执行以下命令可重跑全部 15 例，并生成独立的回放记录、对照表、日志及 SHA-256 清单。

```sh
python -I -B course/report/evidence/E14/verify.py --out ../numeric-range-replay
```

### 分项核验

在包含完整 Git 历史的仓库根目录执行。需要 Git 和 Python 3.13 或 3.14，使用标准库。以下命令无需模型账号。每次运行使用新的输出路径。

```sh
python -B course/supplement/batch.py check --out ../numeric-range-precheck
python -B course/ci.py --formal --provider codex --out ../numeric-range-formal
python -B course/supplement/batch.py verify --out ../numeric-range-supplement
python -B course/report/analysis/verify_statistics.py
python -B course/report/analysis/final_statistics.py
```

第一条命令从四个本地 Git bundle 导入样例至 `refs/course-samples/`，核验冻结记录、目标提交和源码，运行 D10、D11 离线预检。第二条命令复用原批次回执，核对 13 对判断。第三条命令核验全部 15 对记录，回放两份补充回执并复算分组指标。第四条命令独立复算原批次指标。第五条命令核对两批统计数据、报告表 8–10 及 E15 两张 CSV。预期阻断与复验失败分别记录。

[单例复现](report/README.md#verification) · [历史缺陷演示](demo.py) · [原批次统计](evaluation/README.md) · [补充批次核验](supplement/README.md)
