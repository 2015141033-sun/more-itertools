# 原批次样例复核与配对统计

[实验协议](实验协议.md) · [正式数据说明](正式配对实验.md) · [补充批次核验](../supplement/README.md)

从仓库根目录执行，使用 Python 标准库和 Git。开发期只导入 D01–D09。个人复核完成前不要查看模型输出、初标或 CI 摘要。

## 生成不含答案的复核页面

```sh
git fetch --no-tags course/dev/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
git fetch --no-tags course/review/extra/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
python -B course/evaluation/prepare.py ../review-sheet
```

页面从两个开发清单取补丁，核验父提交、文件范围和 SHA-256。用浏览器打开生成的 HTML，逐份填写个人判断、证据或存疑点，最后导出 CSV。空白表格是同一任务的备用格式。保留个人原件后再比较初标。复核人与日期由实际参与者确认。

## 核对开发期回放

以下命令仅使用开发期存档，输出目录必须全新。运行器返回 1 表示存在拦截或待复核，返回 2 表示执行问题。切换后端时同时更换目录。

```sh
python -B course/test_review.py
python -B course/evaluation/test_analysis.py
python -B course/run.py --provider codex --replay --out ../replay-cx
python -B course/evaluation/analyze.py ../replay-cx ../check-cx
python -B course/run.py --provider deepseek --replay --out ../replay-ds
python -B course/evaluation/analyze.py ../replay-ds ../check-ds
```

回放统计仅产生 replay_only.csv，其中 cli 列记录 Codex 回执的版本。每批开发回放限单一版本，正式在线记录只接受稳定版 0.180.0 或单一 DeepSeek 后端。详见[客户端安装与核验](../review/README.md#codex-客户端与历史回放)。

原始测试为 19 个 NumericRangeTests 方法，改进流程重跑这些方法并增加 20 项回归检查及 AI 审查。回放耗时不用于估算在线成本。

## 原批次正式统计

先完成开发集交叉复核，记录冻结时间、规则、环境、输入范围和后端，再导入并交叉复核四个留出样例。按正式协议运行 13 例，使用同一在线后端，保留全部原始证据。在正式实验的仓库版本中执行。正式结果目录与课程 CI 的输出目录均应使用全新路径。

交叉复核后的独立汇总表使用 UTF-8 CSV，字段依次为 `id,target,label,reviewer,date,reason`。target 为完整提交号，label 为 PASS 或 BLOCK，保留独立意见和分歧裁定作为附件。该表不送入模型。

```sh
python -B course/ci.py --formal
python -B course/evaluation/analyze.py course/formal ../formal-stats --labels course/report/evidence/E10/labels.csv
```

脚本按编号与提交匹配，不接受缺例、混合模式、混合配置、异常审查或人工覆盖后的记录作为正式主数据。出现故障保留原始轮次和错误详情，按冻结前约定处置。输出 pairs.csv 和 metrics.csv。正式组别使用 baseline.raw、improved.raw，REVIEW 计入拦截，同时单列比例。指标按总体、开发集和留出集分别计算，零分母留空。每组分别取原始 seconds 中位数。CI 排队和人工等待不在计时范围内。
