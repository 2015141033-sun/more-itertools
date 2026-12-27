# E17　两批正式记录的云端复验

[课程任务](https://github.com/2015141033-sun/more-itertools/actions/runs/52063269244/job/160980982427) · [运行元数据](run.json) · [日志摘录](replay.log) · [制品](https://github.com/2015141033-sun/more-itertools/actions/runs/52063269244/artifacts/17957102281)

`course/supplement` 分支的[数据提交 1c75ab6](https://github.com/2015141033-sun/more-itertools/commit/1c75ab6c71bfa05b4d2f66f9677557dc94f6d312)触发 Course supplement D10 D11，运行编号 52063269244，第 1 次尝试，结论为 success。环境为 Ubuntu 24.04、Python 3.13.12。日志摘录保留时间戳，移除终端颜色控制符。

| 步骤 | 可核查结果 |
| --- | --- |
| 4、5 | 15 个提交、14 项独立变更。D10、D11 的离线预检均通过，四组单元测试共 33 项 |
| 6 | 原批次 13 份回执有效。逐例状态与[本地对照表](../E14/results/comparison.csv)一致 |
| 7 | [批次核验程序](../../../supplement/batch.py)重跑 D10、D11，对照两组原始判断、回执有效性及回归断言。日志确认 `15 paired records verified`。该步骤以汇总结论输出，逐例记录位于制品的 `recheck/replay/` |
| 8 | 制品 `supplement-52063269244-1`，SHA-256 为 `d9218cf3174a7c7041a918a22e10e3b319c71c9357e0e86aa01fcfae309ac01f` |

课程任务验证判定一致性，保留 D05 的漏放。[上游构建](https://github.com/2015141033-sun/more-itertools/actions/runs/52063269264/job/160980982316)因 Ubuntu 26.04 缺少 Python 3.14.0-rc.2 失败。该构建独立于课程复验。
