# numeric_range 审查与证据门禁

**独立标注者请先停在这里。** 在 course/part1 分支查看 course/dev 的 8 份补丁与独立复核表，另看本分支补充样例 [D09](extra/D09.patch)，按一致的行为约定独立填写判断、反例或等价理由。交叉复核前不要阅读本页后文、审查记录或 Actions 摘要。检验集单独管理。不要把整个仓库交给模型。

## 复验入口

在团队 fork 的完整 Git 仓库根目录执行。首次使用可运行以下命令。已在 course/part3 分支时，从导入开发样例开始即可。仅运行可信的课程样例，独立子进程没有安全隔离作用。

```sh
git clone --branch course/part3 https://github.com/2015141033-sun/more-itertools.git
cd more-itertools
git fetch --no-tags course/dev/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
git fetch --no-tags course/review/extra/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
python -B course/test_review.py
python -B course/run.py D01 --out pass-demo
python -B course/run.py D02 --out block-demo
python -B course/run.py D05 --provider codex --replay --out review-demo
python -B course/probe.py
```

- D01 应通过。D02 的原测试 19/19，回归测试 18/20，R06 和 R08 显示多出一项。D05 两组测试都通过，历史 Codex 记录提出可复验风险，DeepSeek 本轮未发现。
- 打开各输出目录的 summary.md，再按编号查看 JSON。退出码 0 允许放行，1 阻断或等候人工，2 配置或执行异常，禁止放行。重复执行须更换输出目录，防止覆盖历史证据。
- 回放不需要模型密钥。每次重新加载目标 Git 代码运行两套流程，仅复用保存的 AI 审查。完整课程自检用 `python -B course/ci.py`，需要全新 course-output 目录。
- 上游固定为 more-itertools 11.0.2 的 `1806a75b836b9eff4a7885a96ece6183f5fb6409`。环境为 CPython 3.13.12、标准库、Git（Windows 实测 2.51.2），课程 CI 用 Ubuntu 24.04。用 `git rev-parse HEAD` 记录团队确认的冻结提交与时间。早期单后端版本仅作历史参考。

## 本地选模型，云端只复验

| 用途 | 命令 |
|---|---|
| 默认回放 DeepSeek，不联网 | `python -B course/run.py D02 --out demo-ds` |
| 回放 Codex，不联网 | `python -B course/run.py D02 --provider codex --replay --out demo-cx` |
| 在线调用默认 DeepSeek | `python -B course/run.py D02 --live --env-file ../.env --out pilot-ds` |
| 在线调用 Codex | `python -B course/run.py D02 --provider codex --out pilot-cx` |

显式指定 --provider deepseek 或 --provider codex 会发起付费调用，除非同时指定 --replay。省略样例编号会运行全部 9 个开发样例。不要在 CI 中调用模型。无需上传密钥。

- DeepSeek 使用官方 Chat Completions，固定 deepseek-flash、thinking enabled、max_tokens 8192、JSON 输出。设置环境变量 DEEPSEEK_API_KEY，或用 --env-file 指定仓库外的本地文件（每行 KEY=VALUE，仅识别 DEEPSEEK_API_KEY 和可选的 DEEPSEEK_MODEL）。模型名不符会停止。密钥不作为命令行参数传入，测试子进程不继承该变量。返回记录只保留结构化意见、调用标识、模型、用时与 Token 用量，不保存推理过程。模型别名的实际服务版本可能随时间变化。
- Codex 在线审查固定为 npm 稳定版 `@openai/codex@0.180.0`、`gpt-6.3-astra`、`medium`。批次启动和请求发送前均核验实际版本。版本不匹配时拒绝调用，不切换模型或后端。
- 两种后端共享同一份 Skill 和 Git 输入，Codex 通过 CLI 指定输出 Schema，DeepSeek 在提示中附加合法行号和 Schema。门禁逐条核验，禁止跨模型混用。在线输出的 receipts 目录可传给 --replay。仓库中的开发记录分别在 [deepseek](deepseek/) 和本目录的 D01–D09.json。不要用本机输出覆盖历史证据。

### Codex 客户端与历史回放

推荐独立安装，避免与桌面版路径冲突。在仓库根目录执行以下 PowerShell 命令。已安装对应版本时可省略安装命令。环境变量只对当前终端及其子进程生效。

```powershell
npm install --prefix ../.course-tools/stable-0.180.0 --save-exact @openai/codex@0.180.0
$env:COURSE_CODEX_BIN = (Resolve-Path '../.course-tools/stable-0.180.0/node_modules/@openai/codex/bin/codex.js').Path
node $env:COURSE_CODEX_BIN --version
node $env:COURSE_CODEX_BIN login status
```

首次登录可使用 `node $env:COURSE_CODEX_BIN login`。也可将 `COURSE_CODEX_BIN` 设为稳定版可执行文件的完整路径，未设置时使用 PATH 中的 codex。

在线审查校验最终消息与输出文件的一致性，保留 CLI 版本、退出码、校验结果及用量。离线回放按回执中的 `binding.cli` 识别版本，无需安装或登录。内置 Codex 开发集保留原始 0.155.1 回执。指定回执目录支持单一版本的 0.155.1 或 0.180.0。拒绝版本缺失、未知、混用及与执行记录不符的证据。冻结实验仅接受 0.180.0 的 Codex 回执。DeepSeek 路径不依赖 Codex CLI。

以下命令仅检查 D02。第一条发起在线请求，第二条离线回放。输出目录均须为新路径。门禁退出码 1 可能代表预期的阻断，须同时核对 `improved.agent_valid` 和 `improved.raw`。

```sh
python -B course/run.py D02 --provider codex --live --out ../pilot-D02
python -B course/run.py D02 --provider codex --replay ../pilot-D02/receipts --out ../recheck-D02
```

## 数据如何流动

1. 输入仅接受登记样例。每个目标必须是固定基线的直接子提交，唯一改动文件为 more_itertools/more.py，核对清单的完整提交号和源码 SHA-256。样例分支相互平行，不合并。目标代码只从 Git 读取。
2. 基线组单独运行固定的 19 个 NumericRangeTests 方法，任一失败即 BLOCK。它模拟原有相关自动化测试对变更的判断。原项目完整构建、其他测试和人工维护者不在这个指标内。
3. 改进组独立重跑 19 项，再运行 20 个回归用例，调用 [Agent](agent.py)。即使测试失败仍保留 AI 判断，以便分析贡献。本地编排程序取得 [NR-1.0](SKILL.md)、零上下文 diff 和带行号的目标类。DeepSeek 只接收这次静态审查请求。Codex CLI 在临时目录只读执行。提示明确禁止调用工具。测试、初标、样例编号、历史结果均不拼入提示。本地按 JSON Schema 检查结果，逐条校验文件、新增行、类型、严重性、证据、验证建议。
4. [门禁](gate.py) 检查 SHA、来源、测试版本、源文件摘要、明细和汇总。测试失败固定 BLOCK。测试通过但有发现或缺少有效 AI 证据则 REVIEW。缺失或过期的审查必须重跑。测试证据异常等 ERROR 一律停止放行。AI 无发现且测试通过才自动 PASS。记录绑定输入，能发现误用旧记录，不能防范有写权限的人恶意伪造。需审阅规则和证据文件的改动。
5. [课程 CI](../../.github/workflows/course-review.yml) 在推送 course/part2 或 course/part3 时通过只读权限检出代码，导入开发集，执行门禁测试、独立探针与两种后端各 9 例回放。Actions 摘要显示逐例结论，Artifacts 保存 JSON、复核模板和摘要。全批 CI 成功表示两组记录均可复验。单个变更是否放行看该例 final 和 run.py 的退出码。这里未配置自动合并或仓库分支保护。GitHub 不接收模型凭证。
6. [首轮 8 例云端记录](https://github.com/2015141033-sun/more-itertools/actions/runs/51917385712)可查。同期[原仓库工作流](https://github.com/2015141033-sun/more-itertools/actions/runs/51917385666)在 Ubuntu 26.04 上找不到 Python 3.14.0-rc.2，未完成测试。此环境错误不计作样例缺陷。

## 待人工复核与反馈

复制 pending/D05.json，保留 target 和 review_sha256，填写 reviewer、at（带时区的 ISO 时间）、decision（PASS 或 BLOCK）和具体 reason。复核人应实际检查反例、明确适用范围。对本页的回放示例执行：

```sh
python -B course/run.py D05 --provider codex --replay --human decision.json --out checked-D05
```

复核正式记录时使用 `--replay course/formal/receipts` 并指定该轮的 `--provider codex` 或 `--provider deepseek`，选择有发现的样例及对应模板。新提交或新审查记录需要重新决定。人工批准不能覆盖测试失败。模型建议与人工判断分开保存，模板本身不算人工签字。正式结果保留原始目录，人工复核结果另存。

**开发阶段的迭代案例**　D05 将 reversed 改为迭代逆向切片。两组测试均未覆盖空区间在极端有限 Decimal 下的额外运算。历史 Codex 审查指出切片仍要算起点。起点等于终点且为 -9E+999999，步长为 9E+999999 时，这步会越过默认 Decimal 最大指数。原实现遇空直接退出。新增 [双方向探针](../probe.py) 做独立复验。相同步长正负两种情况基线均得 []，D05 均抛 Overflow。修复建议是在构造倒序切片前先判断区间为空。D04 已有相似处理。探针验证反例并纳入课程自检，不参与 20 项回归计分，以免改变既有测试范围。开发回放中 Codex 为 4 通过、4 阻断、1 待复核，DeepSeek 为 5 通过、4 阻断，唯一分歧为 D05。DeepSeek 把算术等价误推为不会抛出异常。以上是开发观察，正式实验不得挑选较有利的审查结果。

建议保留 D05 及初标，组员独立复核后按事先定义的范围裁定。若计入所有有限精确输入，建议将 D05 改判应阻断并记录理由。若难定则单列。补充 D09 仅替换空迭代器的构造，迭代值和终止行为等价，建议应通过。该样例与原 12 例分开登记，保留原始清单。最终核实两类各至少 6 个、留出各至少 2 个，不能为了配平而调整判断。

## 正式实验流程

正式实验使用 course/part3，保留开发期审查记录。原测试基线不调用模型。同一轮所有样例使用相同后端、客户端版本和配置。

1. 先完成独立标注、交叉复核与分歧记录。记录规则、测试、模型、输入范围、资源、Git 版本等冻结信息。确认冻结后才导入检验集并完成它的交叉复核。不要根据其结果调整规则。以下命令供这一阶段使用。
2. 同一机器、同一账号、串行运行。按上表选择对应模型先试跑 D02。使用 Codex 只需要上文的 Codex CLI 和对应模型权限，无需 DeepSeek 密钥。正式组以预先确认的样本清单为准，以下命令包括 13 例。若 D05 单列，在统计表中明确排除理由，保留原始记录。

```sh
git bundle verify course/holdout/samples.bundle
git fetch --no-tags course/holdout/samples.bundle "refs/heads/samples/*:refs/heads/samples/*"
```

下面以 Codex 为例。选择 DeepSeek 时将 `--provider codex` 换成 `--provider deepseek`，按上文配置本机密钥。只运行选定的一种。

```sh
python -B course/run.py D01 D02 D03 D04 D05 D06 D07 D08 D09 V01 V02 V03 V04 --frozen --live --provider codex --out course/formal
```

3. 保存 course/formal 整个目录。在 course/part3 提交该目录并推送后，CI 从 13 份正式 JSON 自动识别后端，只有对应任务导入检验集并复验正式记录，核对模型、代码指纹和原始判断。后端混用、证据缺失或过期会导致复验失败。在已导入样例的本地仓库可用 `python -B course/ci.py --formal` 离线复验。不要提前提交不完整的正式目录。每例的 baseline.raw 和 improved.raw 是两组原始判断，improved.final 是处理人工决定后的状态。自动流程把 REVIEW 和 BLOCK 都算拦截，另报 REVIEW 的比例。漏放率为应阻断中 PASS 的比例，误阻率为应通过中被拦截的比例。保留分子分母。ERROR 单独报告和排查，不能当作正确拦截。发现 agent_valid 为 false 要披露调用故障，保留原始轮次，按统一策略处理。
4. 只统计 mode 为 live 的 baseline.seconds、improved.seconds 的中位数。前者计原测试，后者计两组测试、在线调用及门禁，不计人工等待、公共输入准备和 Actions 排队。两次测试均为独立进程，固定先基线后改进，缓存预热可能影响耗时。agent.seconds 记录在线请求耗时。回放用时不可代替在线成本。
5. 逐例对照 improved.upstream、regression、agent.review.findings，区分原测试已发现、新测试独立发现及 AI 额外提示。binding、runner、rule_files、ci、attempt 对应证据来源。云端最终任务结论以 Actions 的 run ID 为准。正式复验用原命令去掉 --live，改加 --replay course/formal/receipts 和新的 --out。
6. 此处交付的是开发期记录，人工签字、留出验证和正式统计由团队后续完成。报告需保留有效发现、难例、额外成本、适用范围和一次修正复验。小样本刻意构造，不能外推到整个仓库。

## 体验评估素材

| Nielsen 准则 | 基线痛点 | 改进和验收 |
|---|---|---|
| 系统状态可见 | 任务总状态无法表达哪些改动需人判断 | 打开 Actions 摘要即可按编号识别通过、阻断、待复核，文字配合颜色 |
| 帮助识别、诊断和恢复错误 | 需从长日志中还原输入及错误位置 | D02 直接查看实际与期望、变更行、建议动作和可复制的单项测试命令 |
| 错误预防 | 旧提交的测试或审查可能被误用 | 显示完整 SHA，对照版本摘要，替换证据后停止放行，复核模板预填目标和审查指纹 |
