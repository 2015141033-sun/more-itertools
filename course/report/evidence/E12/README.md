# E12　空区间倒序检查与开发集复验

[实验报告第七章](../../README.md)　[复验明细](results/results.csv)　[运行环境、完整版本号及文件摘要](results/manifest.json)

## 核验对象

| 对象 | 标识与用途 |
| --- | --- |
| 正式规则 | `course/part3-freeze-v1`，提交 `7f5bc6e`。保留 19 项上游测试、20 项回归检查与 NR-1.0 |
| 原始审查 | 数据提交 `eddac83` 中 D01–D09 的正式 Codex 回执。模型不重新调用 |
| 行为标签 | [开发集标签](../E03/dev_labels.csv)，与[锁定摘要](../E10/labels.lock.json)核对 |
| 补充检查 | `decimal-empty/1.0`，独立于课程门禁。可执行实现见 [guard.py](guard.py)，差异见 [guard.diff](results/guard.diff) |
| 源码修复对照 | [repair.diff](results/repair.diff) 仅作用于从 D05 提取的临时源码副本，不改变 Git 对象或工作树 |

## 离线复验命令

复验使用 Python 标准库与 Git。所需 Git 对象包括冻结标签、数据提交及开发集样例。按[附录 B](../../README.md#verification)导入样例后，从仓库根目录执行以下 PowerShell 命令。

```powershell
$out = Join-Path $env:TEMP ("decimal-empty-" + [guid]::NewGuid())
python -I -B course/report/evidence/E12/verify.py --repo . --out $out
if ($LASTEXITCODE -ne 0) { throw '补充复验失败' }
Import-Csv (Join-Path $out 'results.csv') | Format-Table id, label, before, failed, after
```

[复验脚本](verify.py)只向指定的新目录写入结果。`results` 为归档目录，已有路径不能覆盖。返回码 0 表示复验结果符合下列验收条件。单个开发提交被阻断与复验程序执行失败具有不同含义。

## 验收条件

- 冻结标签、15 个受控文件、协议、标签、提交与审查回执绑定一致。两套测试重新执行，原始判断、上游失败明细及原回归检查明细与正式记录一致。
- [D01](results/D01.json) 两种条件均为 PASS。[D02](results/D02.json) 的 R06 与 R08 失败，两种条件均为 BLOCK。两例的完整目标提交号见各自的 `binding.target`。
- [D05](results/D05.json) 原判断为 PASS。S01–S04 抛出 Overflow，S05、S06 返回空列表，补充判定为 BLOCK。其余八项原始判断不变，四个应通过提交无误阻。
- [共同父提交](results/parent.json)及[临时修复副本](results/repair.json)各通过 19 项上游测试、20 项原回归检查和 6 项补充检查。两项控制只检验行为，不生成 AI 判定。

## 版本追溯

归档清单中的脚本摘要对应[生成本组证据的原始脚本](https://github.com/2015141033-sun/more-itertools/blob/1c5d20925adf2578edc3d3faf5f4cd55b0800499/course/report/evidence/E12/verify.py)。交付版脚本从冻结提交读取原协议并核验摘要，15 个实验文件仍从工作树核验。测试、反例、修复与判定标准见[实验协议](../../../evaluation/实验协议.md)及本页验收条件。

## 结果字段与范围

每份开发样例 JSON 的 `tests` 为重新执行的原测试明细，`review` 为正式回执的审查内容，`before.raw` 为冻结版离线判断，`supplemental.cases` 包含参数、期望、实际结果或异常栈，`after` 为附加检查后的独立判定。`results.csv` 中 `upstream`、`regression` 为原有两套测试的通过数，`failed` 只列补充检查失败编号。空白表示六项补充检查均通过。

`process_seconds` 为独立补充检查子进程的墙钟耗时，含进程启动、模块加载和结果输出。时间戳、耗时和对应文件摘要随运行发生变化，跨运行一致性以提交、测试结果、审查内容和判定为准。所有补充结果均不进入正式配对指标。
