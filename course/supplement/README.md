# D10、D11 追加实验 · 协议 1.1

此目录在 course/part3 的 1c5d209 上追加。保留 [v1 冻结协议](../evaluation/实验规则冻结协议.md)、原 13 对在线记录和 15 个冻结文件。新入口直接复用 run.run、agent、gate、R01–R20 与原有指标函数。旧 run.py、ci.py 和 analyze.py 的编号范围只服务于原批次，**追加两例统一使用 batch.py**。

## 1. 复核与版本依据

[补充协议 1.1](实验规则补充协议.md)及[版本清单](freeze-v1.1.json)绑定新增样例、[交叉复核标签](labels.csv)、规则版本和统计口径。冻结标签为 `course/supplement-freeze-v1.1`。D10 与 D11 属于补充开发样例，复核前已知初标，按知情交叉复核记录。[原始空表](review.csv)仅作格式参考。

## 2. 安装和离线核对

在一份新克隆中，从仓库根目录执行。需要完整 Git 历史，下载 GitHub ZIP 或浅克隆不能代替。离线检查推荐 Python 3.12 或 3.13，使用标准库。Python 3.10 对旧门禁单元测试中的 Z 时区解析支持不完整。

```sh
git clone -b course/supplement https://github.com/2015141033-sun/more-itertools.git course-add
cd course-add
python -B course/supplement/batch.py check --out course-output/precheck
python -B course/supplement/test_batch.py
python -B course/supplement/test_stats.py
```

脚本从四个 Git bundle 导入样例到 refs/course-samples/，核对唯一父提交、源码摘要和冻结清单。独立样例以代码内容去重。check 只运行 19 项上游、20 项回归与 6 项 E12 极端 Decimal 复查，不生成 AI 结论，不调用在线模型。E12 不参与冻结门禁。原批次可另运行 `python -B course/ci.py --formal --provider codex --out course-output/v1`。

## 3. 在线采集与离线复验

在线采集须单独授权，且仅限原实验操作者在补充冻结标签对应提交上执行。使用相同机器、账号和 [冻结环境](../evaluation/freeze-v1.json)（Windows、Python 3.14.10、Git 2.56.0.windows.4、Node 26.13.0）。按 [原安装说明](../review/README.md) 指定 COURSE_CODEX_BIN，使用 codex-cli 0.180.0、gpt-6.3-astra、medium。只在本地登录，CI 不读取密钥。首次采集的正常请求数为两次。

```sh
python -B course/supplement/batch.py collect
```

采集固定使用 `course/supplement/online/`，按 D10、D11 顺序执行，已有目录拒绝覆盖。采集输入为冻结的 `labels.csv`，原始 `reviewed.csv` 仅在字节完全一致时可通过 `--labels` 显式指定。标签不进入模型输入。

仅限首轮故障有记录且原因已排除时，使用 `python -B course/supplement/batch.py retry --reason "故障原因及排除依据"`，引号内须填写实际情况。仅故障样例可补跑一次，证据另存于 `online/retry/<编号>/`。已完成的有效配对不得重跑，未启动项按原顺序首次执行。补跑仍无效时暂停统计。

如有风险发现，先将有效轮次的 pending/ 下的相应模板复制到 online/decisions/ 同名文件，由人工填写 reviewer、at（含时区的 ISO 时间）、decision（PASS 或 BLOCK）和 reason。保留原 target 和 review_sha256，再执行 verify。人工批准不能覆盖测试失败。没有风险发现无需创建决定。

以下离线复验要求两份补充在线证据齐备。

```sh
python -B course/supplement/batch.py verify --out course-output/additional
```

verify 不调用模型，会读取原 13 份记录和 2 份新增在线证据，校验绑定、复算门禁、回放新增回执。输出路径须为新目录。把 course-output/additional/statistics 的 summary.md、pairs.csv、metrics.csv 一起作为报告附录。保留原始 13 对和追加 2 对，单列合并去重 14 项、去重开发 10 项、原留出 4 项及未见留出 3 项。按实际复核标签计算，两个批次不能描述为单次连续实验。

## 4. 证据归档与 CI

复核原始表与分歧处理记录另行归档。核对 online 无密钥等敏感信息后，可在本分支提交正式补充记录。提交补充证据前须完成本地核验。发布分支时须一并提供补充冻结标签。

```sh
git add course/supplement/online
git commit -m "Archive D10 and D11 paired records and review decisions"
git push origin course/supplement refs/tags/course/supplement-freeze-v1.1
```

补充 CI 在无 online 目录时只做离线预检、单元测试及旧 13 对复验，有该目录后再验证两份补充记录。保留工作流链接、提交号、操作人和日志。若 Actions 没有启动，按上面命令本地复验并核对工作流是否已启用。交付材料应将补充源码、含原始提交的 samples.bundle、标签与证据、统计及报告附录加入三人同一份交付包，更新文件清单并统一说明新增分支与复现方式。旧压缩包不含此次补充。
