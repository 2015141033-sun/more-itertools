# E13　维护任务与界面证据

[实验报告第八章](../../README.md)　[离线核验脚本](verify_ui.py)　[完整命令、退出码与输出摘要](terminal/checks.json)

## 证据来源

评估依据为 Jakob Nielsen 的[界面可用性启发式原则](https://www.nngroup.com/articles/ten-usability-heuristics/)。观察对象限于命令行、GitHub Actions 日志与 JSON 复核模板，不包含图形化 PR 审查页面或用户调查。

| 任务 | 基线输出 | 改进输出及核验依据 |
| --- | --- | --- |
| 识别状态 | [D01](terminal/D01-unittest.log) · [D02](terminal/D02-unittest.log) | [D01 放行](terminal/D01-replay.log) · [D02 阻断](terminal/D02-replay.log) · [开发与正式 CI 日志](../E10/正式复验日志摘录.log) |
| 诊断与复现 | [D03 原始断言](terminal/D03-unittest.log) | [D03 摘要](terminal/D03-replay.log) · [D03 回归复验](terminal/D03-regression.log) · [D02 回归复验](terminal/D02-regression.log) |
| 预防误用 | [独立测试结果](terminal/D01-unittest.log) | [D02 模板](terminal/pending-D02.json) · [正确绑定](terminal/D02-matched.log) · [提交错配](terminal/D02-target.log) · [回执摘要错配](terminal/D02-review_sha256.log) · [D01 误用 D02 回执](terminal/D01-wrong-receipt.log) |

基线日志来自各目标提交上 `python -B -m unittest tests.test_more.NumericRangeTests` 的标准终端输出。源码与测试文件摘要均与正式基线记录匹配。正式配对运行器使用相同测试类并将结果写入 JSON。这里的原生终端耗时不进入正式统计。临时路径以 `<TEMP>` 标记。

改进组日志来自冻结程序的离线回放。D02 的正确人工决定取自[已登记的复核表](../E10/人工复核决定汇总.csv)。两项人工决定错配分别替换一个字段，其他内容与原决定一致。误选回执对照仅将 D02 回执放入临时目录的 D01 文件中。三个异常输入只用于界面核验，不计入第六章指标。

## 复验命令

复验使用 Python 标准库与 Git。所需 Git 对象包括冻结标签、数据提交及开发集样例。按[附录 B](../../README.md#verification)导入样例后，从仓库根目录执行以下 PowerShell 命令。

```powershell
$out = Join-Path $env:TEMP ("numeric-ui-" + [guid]::NewGuid())
python -B course/report/evidence/E13/verify_ui.py --repo . --out $out
if ($LASTEXITCODE -ne 0) { throw '界面核验未通过' }
Get-Content -Encoding utf8 (Join-Path $out 'checks.json')
```

核验脚本返回 0 表示预期行为均已复现。子命令可能返回非零值。D02 与 D03 预期阻断，D01 的错配回执预期暂停放行，两项人工决定错配预期返回 2。核验结果以状态、绑定字段及失败明细为准。输出文件的时间和摘要可能随复验环境变化。
