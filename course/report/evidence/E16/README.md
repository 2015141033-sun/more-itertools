# E16　补充批次的课程 CI 预检

[实验报告](../../README.md) · [工作流配置](../../../../.github/workflows/course-supplement.yml) · [运行与制品元数据](runs.json) · [带时间戳的日志摘录](replay.log)

| 核查项 | 记录 |
| --- | --- |
| 分支与检出版本 | `course/supplement` · [1295ad0227d58822a05045f3cc712c9e431ec9bb](https://github.com/2015141033-sun/more-itertools/commit/1295ad0227d58822a05045f3cc712c9e431ec9bb) |
| 课程工作流 | [Course supplement D10 D11](https://github.com/2015141033-sun/more-itertools/actions/runs/52059678952) · 第 2 次运行，第 1 次尝试 |
| 任务与制品 | [check，160969585997](https://github.com/2015141033-sun/more-itertools/actions/runs/52059678952/job/160969585997) · success · [supplement-52059678952-1](https://github.com/2015141033-sun/more-itertools/actions/runs/52059678952/artifacts/17955348113) |
| 环境与检查 | Ubuntu 24.04、Python 3.13.12。15 个提交对应 14 项独立变更。D10、D11 各通过 19 项上游测试、20 项回归检查和 6 项 Decimal 检查，未调用模型 |
| 回放范围 | 原批次 13 份回执均有效。该提交不含补充批次的在线目录，条件步骤未执行 D10、D11 正式回执回放 |

制品创建时间为 2026 年 12 月 27 日 04:57:41 UTC。补充批次的[采集锁](../../../supplement/online/lock.json)时间为同日 05:00:34 UTC。工作流第 7 步以目录是否存在决定执行内容，步骤成功仅表示相应条件分支正常结束。D10、D11 的正式判定依据见[在线记录](../../../supplement/README.md)及 [E14 本地统一复验](../E14/README.md)。

同一提交的[上游 Python 工作流](https://github.com/2015141033-sun/more-itertools/actions/runs/52059678861)因 Ubuntu 26.04 缺少 Python 3.14.0-rc.2 而中止。环境错误原文见 `runs.json` 的 `upstream_error` 字段。课程检查只覆盖规定的样例与规则，不能据此推断全仓库测试结果。
