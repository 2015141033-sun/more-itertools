### 🔴 D02 · BLOCK · NR-1.0 · gpt-6.3-astra · codex-cli 0.180.0 · live

基线判断 PASS ｜ 自动判断 BLOCK ｜ 原测试 19/19 ｜ 回归 18/20

基线 `1806a75b836b9eff4a7885a96ece6183f5fb6409` ｜ AI 证据有效

目标 `d0ad0879e78ecc96ca90a0a647348332cbec1f08` ｜ 变更 `more_itertools/more.py`

regression 测试失败

AI 报告了风险，需人工确认

- R06 `(12, 1, -2) slice(4, 0, -2)` 预期 [4, 8]，实际 [4, 8, 12]

- R08 `(7,) slice(None, 0, -1)` 预期 [6, 5, 4, 3, 2, 1]，实际 [6, 5, 4, 3, 2, 1, 0]

手算发现 1 项高置信度切片缺陷。显式停止下标 0 被错误地当作省略边界，影响正向和负向切片。其余负下标、越界裁剪及步幅处理未发现新增问题。倒序迭代逻辑未变，核对空序列、单元素、升降序及端点不能整除的情况后，未发现新增缺陷。建议人工复核。

- NR01 · high · L2349 `key.stop or None` 将显式停止下标 0 转换为 None。手算令 r = numeric_range(5)，list(r[:0]) 预期为 []，实际为 [0, 1, 2, 3, 4]；list(r[:0:-1]) 预期为 [4, 3, 2, 1]，实际为 [4, 3, 2, 1, 0]。原实现直接调用 key.indices(self._len)，能够保留显式零边界。 建议：分别使用整数、精确 Decimal 和 Fraction 构造非空升序及降序序列，对 [:0]、[:0:-1]、[3:0:-2] 及对应省略停止边界的切片，逐项比较 list(r[s]) 与 list(r)[s]。

请对照源码和反例填写 `pending/D02.json`。人工放行不能覆盖失败测试。

复验测试 `python -B course/run.py --test regression --sha d0ad0879e78ecc96ca90a0a647348332cbec1f08`

