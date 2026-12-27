# 原批次样例复核与配对统计

[实验协议](实验协议.md) · [正式数据说明](正式配对实验.md) · [补充批次核验](../supplement/README.md)

正式批次使用[锁定标签](../report/evidence/E10/labels.csv)和[已登记回执](../formal/receipts/)。两批统一复验见[报告附录 B](../report/README.md#verification)。以下命令使用 Python 标准库和 Git，从仓库根目录执行。制表和开发回放只覆盖 D01–D09。

## 生成不含答案的复核页面

```sh
git fetch --no-tags course/dev/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
git fetch --no-tags course/review/extra/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
python -B course/evaluation/prepare.py ../review-sheet
```

页面从两个开发清单取补丁，核验父提交、文件范围和 SHA-256。HTML 页面支持逐例记录判断、证据或存疑点并导出 CSV。空白表格为备用格式。原始复核表及初标差异见[开发集证据](../report/evidence/E03/)。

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

回放统计仅产生 replay_only.csv，其中 cli 列记录 Codex 回执的版本。每批开发回放限单一版本，本项目两批正式记录均采用 Codex CLI 0.180.0。详见[客户端安装与核验](../review/README.md#codex-客户端与历史回放)。

原始测试为 19 个 NumericRangeTests 方法，改进流程重跑这些方法并增加 20 项回归检查及 AI 审查。回放耗时不用于估算在线成本。

## 原批次正式统计

原批次 13 例包含 9 个开发样例及冻结后启用的 4 个留出样例。下列命令以现有在线数据为输入。样例包由预检命令自动导入，输出路径须为新目录。

交叉复核后的独立汇总表使用 UTF-8 CSV，字段依次为 `id,target,label,reviewer,date,reason`。target 为完整提交号，label 为 PASS 或 BLOCK，保留独立意见和分歧裁定作为附件。该表不送入模型。

```sh
python -B course/supplement/batch.py check --out ../formal-precheck
python -B course/ci.py --formal --provider codex --out ../formal-replay
python -B course/evaluation/analyze.py course/formal ../formal-stats --labels course/report/evidence/E10/labels.csv
```

脚本按编号与提交匹配，不接受缺例、混合模式、混合配置、异常审查或人工覆盖后的记录作为正式主数据。出现故障保留原始轮次和错误详情，按冻结前约定处置。输出 pairs.csv 和 metrics.csv。正式组别使用 baseline.raw、improved.raw，REVIEW 计入拦截，同时单列比例。指标按总体、开发集和留出集分别计算，零分母留空。每组分别取原始 seconds 中位数。CI 排队和人工等待不在计时范围内。
