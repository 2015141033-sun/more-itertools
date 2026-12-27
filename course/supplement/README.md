# D10、D11 追加实验 · 协议 1.1

此目录在 course/part3 的 1c5d209 上追加。保留 [v1 冻结协议](../evaluation/实验规则冻结协议.md)、原 13 对在线记录和 15 个冻结文件。新入口直接复用 run.run、agent、gate、R01–R20 与原有指标函数。旧 run.py、ci.py 和 analyze.py 的编号范围只服务于原批次，**追加两例统一使用 batch.py**。

## 1. 先独立复核

1. 只读 [D10](samples/D10.patch)、[D11](samples/D11.patch) 与 [共同基线](https://github.com/more-itertools/more-itertools/blob/1806a75b836b9eff4a7885a96ece6183f5fb6409/more_itertools/more.py#L2345)。两个补丁各自基于 1806a75b，不能叠加。根据有限整数、精确 Decimal 和 Fraction 的切片及反向迭代行为，独立写出预期判断与依据。记录与原生序列的对照输入和结果，或等价性理由。先不要看初标、测试结果或他人判断。
2. 将 [空白表](review.csv) 另存为仓库根目录的 `reviewed.csv`，保留 id 和完整 target。填写 label（PASS 或 BLOCK）、reviewer（本人姓名）、date（YYYY-MM-DD）、reason（理由）。保存原始判断后再与出题人初标交叉核对。如有分歧保留双方意见，查清后再用最终版 reviewed.csv 启动采集。不要为数量调整标签。
3. 两项都是正式实验后的开发补充。V01 与 D09 的内容相同，原始记录都保留，独立统计只计 V01。原留出集中 V02–V04 才是开发阶段未见的变更。两例不得追溯计入开题留出，不用 V 组调规则。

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

## 3. 由原正式实验操作者补跑

先完成第 1 步。记录补充代码提交号与生效时间，保留 v1 附注标签。使用相同机器、账号和 [冻结环境](../evaluation/freeze-v1.json)（Windows、Python 3.14.10、Git 2.56.0.windows.4、Node 26.13.0）。按 [原安装说明](../review/README.md) 指定 COURSE_CODEX_BIN，使用 codex-cli 0.180.0、gpt-6.3-astra、medium。只在本地登录，CI 不读取密钥。以下命令会实际发起两次模型请求。

```sh
python -B course/supplement/batch.py collect --labels reviewed.csv
python -B course/supplement/batch.py verify --out course-output/additional
```

collect 按 D10、D11 顺序先锁定标签、运行版本及环境，再对每个目标先跑基线后跑改进组。文件写入 course/supplement/online，已有目录会拒绝覆盖。模型输入只含规则、diff 与目标源码。如有异常，单独保留失败轮次和原因，排除问题后在新目录重跑整批，不得挑选成功结果。可用 --data 指定其他目录，两条命令须一致。

如有风险发现，先将 online/pending 下的相应模板复制到 online/decisions 同名文件，由人工填写 reviewer、at（含时区的 ISO 时间）、decision（PASS 或 BLOCK）和 reason。保留原 target 和 review_sha256，再执行 verify。人工批准不能覆盖测试失败。没有风险发现无需创建决定。

verify 不调用模型，会读取原 13 份记录和 2 份新增在线证据，校验绑定、复算门禁、回放新增回执。输出路径须为新目录。把 course-output/additional/statistics 的 summary.md、pairs.csv、metrics.csv 一起作为报告附录。保留原始 13 对和追加 2 对，单列合并去重 14 项、去重开发 10 项、原留出 4 项及未见留出 3 项。按实际复核标签计算，两个批次不能描述为单次连续实验。

## 4. 提交结果和交接

复核原始表与分歧处理记录另行归档。核对 online 无密钥等敏感信息后，可在本分支提交正式补充记录。以下使用默认数据目录，命令只在验收通过后执行。

```sh
git add course/supplement/online
git commit -m "Archive D10 and D11 paired records and review decisions"
git push origin course/supplement
```

补充 CI 在无 online 目录时只做离线预检、单元测试及旧 13 对复验，有该目录后再验证两份补充记录。保留工作流链接、提交号、操作人和日志。若 Actions 没有启动，按上面命令本地复验并核对工作流是否已启用。请将补充源码、含原始提交的 samples.bundle、标签与证据、统计及报告附录加入三人同一份交付包，更新文件清单并统一说明新增分支与复现方式。旧压缩包不含此次补充。
