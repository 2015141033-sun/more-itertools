# E14　配对实验统一离线复验

[实验报告](../../README.md) · [实验协议](../../../evaluation/实验协议.md) · [逐例对照表](results/comparison.csv) · [执行日志](results/verification.log) · [校验清单](results/manifest.json)

## 复验结论

两批共 15 份在线记录与 15 份存档回执逐例匹配，30 条原始判断全部复现。每项变更分别执行两组上游测试和改进组的回归测试。45 份测试报告中的命令、来源、代码摘要、通过数、失败明细及回归断言均与在线记录一致。6 份人工决定均与目标提交和回执指纹匹配，决定均为 BLOCK。补充批次没有风险提示。

| 范围 | 基线组 PASS / BLOCK / REVIEW | 改进组 PASS / BLOCK / REVIEW | 原始判断一致数 | 回执有效数 |
| --- | ---: | ---: | ---: | ---: |
| 原批次 13 例 | 11 / 2 / 0 | 7 / 6 / 0 | 26/26 | 13/13 |
| 补充批次 2 例 | 2 / 0 / 0 | 2 / 0 / 0 | 4/4 | 2/2 |
| 全部配对记录 | 13 / 2 / 0 | 9 / 6 / 0 | 30/30 | 15/15 |

该表按提交核对记录完整性。D09 与 V01 同源，均保留回放证据。[合并去重统计](../../../supplement/statistics/summary.md)仅保留 V01，覆盖 14 个独立变更。D05 在两组中均获放行，复验保留这项漏放。其[修正验证](../E12/README.md)独立于评分。复验只重用已有 AI 审查回执，新增模型调用为 0，离线耗时不参与在线统计。

## 逐例证据

样例编号链接到在线配对记录，提交前缀链接到完整离线回放。判断列依次给出基线组和改进组的原始结果。上游列分别列示两组通过数，每组共 19 项，回归列共 20 项。无风险提示的样例无需人工决定。

| 样例 | 目标提交与回放 | 行为标签 | 基线 → 改进 | 上游通过数 | 回归通过数 | 回执发现数 | 人工决定 |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| [D01](../../../formal/D01.json) | [`53118865`](results/replay/D01.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/D01.json) | — |
| [D02](../../../formal/D02.json) | [`d0ad0879`](results/replay/D02.json) | BLOCK | PASS → BLOCK | 19 / 19 | 18/20 | [1](../../../formal/receipts/D02.json) | [BLOCK](../E10/decisions/D02.json) |
| [D03](../../../formal/D03.json) | [`fb1d18d4`](results/replay/D03.json) | BLOCK | BLOCK → BLOCK | 18 / 18 | 18/20 | [1](../../../formal/receipts/D03.json) | [BLOCK](../E10/decisions/D03.json) |
| [D04](../../../formal/D04.json) | [`27fa81a7`](results/replay/D04.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/D04.json) | — |
| [D05](../../../formal/D05.json) | [`5541ab06`](results/replay/D05.json) | BLOCK | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/D05.json) | — |
| [D06](../../../formal/D06.json) | [`2ac3eebc`](results/replay/D06.json) | BLOCK | PASS → BLOCK | 19 / 19 | 16/20 | [1](../../../formal/receipts/D06.json) | [BLOCK](../E10/decisions/D06.json) |
| [D07](../../../formal/D07.json) | [`d5adbf84`](results/replay/D07.json) | BLOCK | PASS → BLOCK | 19 / 19 | 18/20 | [1](../../../formal/receipts/D07.json) | [BLOCK](../E10/decisions/D07.json) |
| [D08](../../../formal/D08.json) | [`82bc3a8c`](results/replay/D08.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/D08.json) | — |
| [D09](../../../formal/D09.json) | [`f78cfd61`](results/replay/D09.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/D09.json) | — |
| [V01](../../../formal/V01.json) | [`55300cd8`](results/replay/V01.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/V01.json) | — |
| [V02](../../../formal/V02.json) | [`7c3c3ef8`](results/replay/V02.json) | BLOCK | BLOCK → BLOCK | 18 / 18 | 14/20 | [1](../../../formal/receipts/V02.json) | [BLOCK](../E10/decisions/V02.json) |
| [V03](../../../formal/V03.json) | [`a300ea5d`](results/replay/V03.json) | BLOCK | PASS → BLOCK | 19 / 19 | 19/20 | [1](../../../formal/receipts/V03.json) | [BLOCK](../E10/decisions/V03.json) |
| [V04](../../../formal/V04.json) | [`abf79c29`](results/replay/V04.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../formal/receipts/V04.json) | — |
| [D10](../../../supplement/online/D10.json) | [`cac6ea10`](results/replay/D10.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../supplement/online/receipts/D10.json) | — |
| [D11](../../../supplement/online/D11.json) | [`ef10f859`](results/replay/D11.json) | PASS | PASS → PASS | 19 / 19 | 20/20 | [0](../../../supplement/online/receipts/D11.json) | — |

## 复验方法

本地运行时间为 2026 年 12 月 27 日 13:12:33 至 13:13:19（北京时间），环境为 Windows 11、Python 3.14.10、Git 2.56.0.windows.4。回放工作树的代码基准为 `1295ad0`，两批采集提交分别为 `7f5bc6e` 和 `a9ad25d`。回放基准仅标识复验时的 Git HEAD，补充记录、统计文件及核验脚本另由清单中的输入摘要绑定。

[核验脚本](verify.py)使用标准库和 Git。仓库须包含完整历史、两个冻结标签及四个样例包。以下命令均从仓库根目录执行。第一条只核对已归档文件，第二条重跑全部样例，输出路径必须为新目录。

```sh
python -I -B course/report/evidence/E14/verify.py
python -I -B course/report/evidence/E14/verify.py --out ../numeric-range-replay
```

- **输入核验**　按附注标签定位原始协议和采集程序，核对目标提交、源码、提示词、规则摘要、标签及采集时间。样例从本地 Git bundle 导入 `refs/course-samples/`，不切换分支。
- **判定复现**　原批次使用 `ci.py --formal`，补充批次使用 `batch.py verify`。两批均从目标 Git 对象加载代码。每项核对两次上游测试的失败明细及 20 项回归断言。计时和解释器版本独立记录。人工决定按目标提交与回执指纹重新验证，原始判定独立计数。
- **统计校验**　[原批次](../E11/)的配对表、指标表与[补充及合并统计](../../../supplement/statistics/)的逐例表、指标表、摘要均与复算产物逐字节一致。指标仅使用在线原始记录。日志统一采用 LF 换行并移除行尾空白。日志中的 `<REPO>` 和 `<OUT>` 分别代指仓库目录和临时输出目录。
- **归档校验**　`manifest.json` 登记 60 个输入与 17 个输出的 SHA-256。JSON、Markdown、Python 和日志统一采用 LF 换行计算，CSV 使用原始字节。对照表的 `receipt_fingerprint` 为门禁按键名排序后计算的回执指纹。复验时间、系统版本及工作树提交可随重跑变化。

本记录覆盖本地离线复验。[原批次课程 CI](../E10/正式复验报告.md)仅覆盖原 13 对记录。[补充工作流第 2 次运行](https://github.com/2015141033-sun/more-itertools/actions/runs/52059678952)覆盖新增样例预检与原批次回放，不含 D10、D11 正式回执复验。
