# numeric_range 审查与证据门禁

[项目导航](../README.md) · [实验协议](../evaluation/实验协议.md) · [正式复验命令](../report/README.md#verification) · [证据索引](../report/evidence/README.md)

交付分支为 `course/supplement`。正式实验采用 Codex CLI 0.180.0。开发期 Codex 0.155.1 和 DeepSeek 回执用于历史对照。未指定后端时，开发示例默认回放 DeepSeek，不能据此复现正式判定。

## 两批正式记录的离线复验

从完整仓库根目录执行以下命令。运行环境为 Git 和 Python 3.13 或 3.14，仅使用标准库。命令导入四份本地样例包，核验冻结版本并重跑两组测试，不调用模型。输出目录须为新路径。

```sh
python -I -B course/report/evidence/E14/verify.py --out ../numeric-range-replay
python -B course/report/analysis/final_statistics.py
```

[原批次 13 例](../evaluation/正式配对实验.md)和[补充批次 2 例](../supplement/README.md)分别保存正式回执。单例验收命令须显式指定 `--provider codex`、正式回执目录及 `--frozen`，见[报告附录 B](../report/README.md#verification)。

## 开发阶段的历史回放

在团队 fork 的完整 Git 仓库根目录执行。首次使用可运行以下命令。已在交付分支时，从导入开发样例开始即可。仅运行可信的课程样例，独立子进程没有安全隔离作用。

```sh
git clone --branch course/supplement https://github.com/2015141033-sun/more-itertools.git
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
- 上游固定为 more-itertools 11.0.2 的 `1806a75b836b9eff4a7885a96ece6183f5fb6409`。环境为 CPython 3.13.12、标准库、Git（Windows 实测 2.51.2），课程 CI 用 Ubuntu 24.04。本节为开发回放环境，正式在线版本和设备见[实验协议第 2 节](../evaluation/实验协议.md)。

## 审查后端与安装说明

| 用途 | 命令 |
|---|---|
| 默认回放 DeepSeek，不联网 | `python -B course/run.py D02 --out demo-ds` |
| 回放 Codex，不联网 | `python -B course/run.py D02 --provider codex --replay --out demo-cx` |
| 在线调用默认 DeepSeek | `python -B course/run.py D02 --live --env-file ../.env --out pilot-ds` |
| 在线调用 Codex | `python -B course/run.py D02 --provider codex --out pilot-cx` |

显式指定后端且未提供 `--replay` 时会发起在线请求，可能消耗额度。省略样例编号会运行全部 9 个原开发样例。课程 CI 只复用回执，无需模型凭证。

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

## 证据来源与判定条件

1. 输入仅接受登记样例。每个目标必须是固定基线的直接子提交，唯一改动文件为 more_itertools/more.py，核对清单的完整提交号和源码 SHA-256。样例分支相互平行，不合并。目标代码只从 Git 读取。
2. 基线组单独运行固定的 19 个 NumericRangeTests 方法，任一失败即 BLOCK。它模拟原有相关自动化测试对变更的判断。原项目完整构建、其他测试和人工维护者不在这个指标内。
3. 改进组独立重跑 19 项，再运行 20 个回归用例，调用 [Agent](agent.py)。即使测试失败仍保留 AI 判断，以便分析贡献。本地编排程序取得 [NR-1.0](SKILL.md)、零上下文 diff 和带行号的目标类。DeepSeek 只接收这次静态审查请求。Codex CLI 在临时目录只读执行。提示明确禁止调用工具。测试、初标、样例编号、历史结果均不拼入提示。本地按 JSON Schema 检查结果，逐条校验文件、新增行、类型、严重性、证据、验证建议。
4. [门禁](gate.py) 检查 SHA、来源、测试版本、源文件摘要、明细和汇总。测试失败固定 BLOCK。测试通过但有发现或缺少有效 AI 证据则 REVIEW。缺失或过期的审查必须重跑。测试证据异常等 ERROR 一律停止放行。AI 无发现且测试通过才自动 PASS。记录绑定输入，能发现误用旧记录，不能防范有写权限的人恶意伪造。需审阅规则和证据文件的改动。
5. [课程 CI](../../.github/workflows/course-review.yml) 在推送 `course/part2` 或 `course/part3` 时通过只读权限检出代码，导入开发集，执行门禁测试、独立探针与两种后端各 9 例回放。Actions 摘要显示逐例结论，Artifacts 保存 JSON、复核模板和摘要。单个变更的放行依据为 `final` 与 `run.py` 的退出码。工作流未配置自动合并，无需模型凭证。
6. [首轮 8 例云端记录](https://github.com/2015141033-sun/more-itertools/actions/runs/51917385712)可查。同期[原仓库工作流](https://github.com/2015141033-sun/more-itertools/actions/runs/51917385666)在 Ubuntu 26.04 上找不到 Python 3.14.0-rc.2，未完成测试。此环境错误不计作样例缺陷。

## 待人工复核与反馈

开发期 D05 的历史 Codex 回放会生成 `review-demo/pending/D05.json`。复核模板包含 `target` 和 `review_sha256`，决定记录另需 `reviewer`、`at`（带时区的 ISO 时间）、`decision`（PASS 或 BLOCK）及 `reason`。以下命令适用于已具备相应历史决定文件 `decision.json` 的情形。

```sh
python -B course/run.py D05 --provider codex --replay --human decision.json --out checked-D05
```

正式实验的 [6 份人工决定](../report/evidence/E10/decisions/)均绑定原批次目标提交和回执指纹。人工批准不能覆盖失败测试，提交或回执变更后原决定失效。D10、D11 均无风险提示，无需人工决定。

**D05 的跨版本差异。** 历史 Codex 回放为 REVIEW，历史 DeepSeek 回放为 PASS。两组正式判定均为 PASS。[行为探针](../report/evidence/E04/probe.jsonl)表明 D05 在合法的极端 Decimal 空区间上抛出溢出异常，正式标签为[应阻断](../report/evidence/E10/labels.csv)。该例计为漏放。独立的[检测修正](../report/evidence/E12/README.md)只用于验证失效机制。

## 工作流与验收依据

| 范围 | 核验内容 |
| --- | --- |
| [原批次工作流](../../.github/workflows/course-review.yml) | [原批次 CI](../report/evidence/E10/正式复验报告.md)的 Codex 任务复验 13 对记录。DeepSeek 仅用于开发回放 |
| [补充工作流](../../.github/workflows/course-supplement.yml) | 样例预检与原批次复验。检出版本包含补充在线目录时，另执行补充回执回放与分组统计。[第 2 次运行](../report/evidence/E16/README.md)仅含预检、单元测试和原批次回放 |
| [正式统计](../report/analysis/README.md) | `baseline.raw` 和 `improved.raw` 为计分依据。BLOCK 与 REVIEW 均计为拦截。证据异常的处理、标签与在线计时范围见[实验协议](../evaluation/实验协议.md) |
| [界面评估](../report/evidence/E13/README.md) | 终端状态、错误定位与证据误用三项维护任务，含验收命令、日志和退出码 |
