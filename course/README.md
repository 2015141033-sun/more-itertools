# numeric_range 回归检测与代码审查

**追加实验 1.1**　[D10、D11 的复核、运行及统计说明](supplement/README.md)。原 13 对记录及冻结文件保持不变。

[实验报告](report/README.md)　[证据索引](report/evidence/README.md)　[统计复算与绘图](report/analysis/README.md)　[正式配对实验](evaluation/正式配对实验.md)

## 历史缺陷与测试样例

课程项目 4 的 Python 测试与样例。共同基线为 more-itertools 11.0.2 的 `1806a75b836b9eff4a7885a96ece6183f5fb6409`。所有改动都以该提交为唯一父提交，不要把补丁叠加。先单独查看 dev 和 holdout 目录内的 .patch 文件，填写各自的独立复核表，完成独立判断后再运行测试、核对初标。

## 问题与历史证据

开发者或 Agent 提交变更 → 上游 CI 运行测试 → 维护者审阅。原测试漏掉倒序边界时，用户可能拿到空结果或遇到异常。

- [PR 1128](https://github.com/more-itertools/more-itertools/pull/1128) 修复负步长切片。旧版 numeric_range(0, 10, 2)[::-1] 返回空区间。修复后依次为 8、6、4、2、0。
- [PR 1153](https://github.com/more-itertools/more-itertools/pull/1153) 修复空区间倒序。对 numeric_range(0) 调用 reversed 应得到空迭代器，旧版抛出 IndexError。

## 运行

在仓库根目录运行 `python -B course/demo.py`。实测 Python 3.10.13，仅需标准库。离线演示使用 snapshots.zip 重放两次历史修复和 8 个开发样例，生成 course/results.json。上游统计只包含 NumericRangeTests。新增 20 条检查见 cases.py，参照 Python 内置 range 与列表操作。演示不运行 4 个留出样例，也不代表正式 AI 审查效果。

## 导入独立提交

团队确认规则已冻结。dev 为 D01–D08，holdout 为 V01–V04。两个 bundle 都是 Git 增量包，需要含共同基线的完整 Git 仓库。先切换到 course/part1 分支，执行以下命令。

```sh
git bundle verify ./course/dev/samples.bundle
git bundle verify ./course/holdout/samples.bundle
git fetch --no-tags ./course/dev/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
git fetch --no-tags ./course/holdout/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
git diff 1806a75b samples/D01 -- more_itertools/more.py
python -B course/check.py --commit 531188650a16ec32a2480965a0ad794da9848223
```

把最后一行的参数替换为对应目录 index.json 的完整 target。只执行可信代码。退出码 0 表示通过，1 表示行为检查失败，2 表示执行或参数错误。审查时验证返回的 target 和 source，保留命令及 JSON。两套工作流使用相同的提交。留出集仅用于冻结后的评测，不再用来调规则。

初始标注单独放在 course/answers 分支。独立复核时只下载当前分支。请勿将答案、历史测试结果或复核记录作为模型输入。
