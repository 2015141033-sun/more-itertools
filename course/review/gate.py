"""课程门禁。所有原始判断先保留，再处理人工决定。"""
import json
from datetime import datetime
import time

import agent
import check


def tests(sha, suite):
    start = time.monotonic()
    if suite == "upstream":
        files = check.read_files(sha, check.PACKAGE + check.TESTS, False)
        report = check.execute(files, "upstream")
        if report["total"] != 19 or report["skipped"]:
            raise ValueError("上游测试缺失或跳过")
        report.update(base=check.BASE, target=sha, suite=suite, source="git",
                      hashes={p: check.digest(b) for p, b in files.items()},
                      status="FAIL" if report["failures"] else "PASS")
    else:
        report = check.regression(sha)
    report["seconds"] = round(time.monotonic()-start, 4)
    report["command"] = f"python -B course/run.py --test {suite} --sha {sha}"
    return report


def verify(report, binding, suite):
    if (report["base"] != check.BASE or report["target"] != binding["target"]
            or report["source"] != "git" or report["hashes"][agent.FILE] != binding["source_sha256"]):
        raise ValueError("测试证据过期或来源不符")
    if suite == "upstream":
        if report["suite"] != suite or report["skipped"]:
            raise ValueError("上游测试无效")
        count, passed = 19, 19 - len(report["failures"])
    else:
        rows = report["cases"]
        if (report["suite"] != "numeric-range/1.0"
                or report["cases_sha256"] != check.digest((check.HERE / "cases.py").read_bytes())
                or [r["id"] for r in rows] != [f"R{i:02}" for i in range(1, 21)]
                or any(type(r["passed"]) is not bool for r in rows)):
            raise ValueError("回归测试版本或明细不符")
        count, passed = 20, sum(r["passed"] for r in rows)
    status = "PASS" if count == passed else "FAIL"
    if (report["total"], report["passed"], report["status"]) != (count, passed, status):
        raise ValueError("测试汇总与明细不符")
    return status


def fingerprint(data):
    return check.digest(json.dumps(data, sort_keys=True).encode())


def decide(binding, changed, reports, receipt, human=None):
    reasons = []
    for suite in ("upstream", "regression"):
        if verify(reports[suite], binding, suite) == "FAIL":
            reasons.append(suite + " 测试失败")
    valid = False
    try:
        result = agent.validate(receipt, binding, changed)
        valid = True
        attention = bool(result["findings"])
    except (KeyError, ValueError, TypeError) as error:
        reasons.append("缺少有效 AI 审查，须重新运行：" + str(error))
        attention = True
    raw = "BLOCK" if "FAIL" in [r["status"] for r in reports.values()] else "REVIEW" if attention else "PASS"
    if valid and attention:
        reasons.append("AI 报告了风险，需人工确认")
    key = fingerprint(receipt)
    final = raw
    if human is not None:
        if (not valid or human["target"] != binding["target"] or human["review_sha256"] != key
                or human["decision"] not in ("PASS", "BLOCK")
                or not all(isinstance(human[k], str) and human[k].strip() for k in ("reviewer", "reason", "at"))):
            raise ValueError("人工决定缺失字段或与当前审查不符")
        if datetime.fromisoformat(human["at"]).tzinfo is None:
            raise ValueError("复核时间须包含时区")
        if raw == "REVIEW" or human["decision"] == "BLOCK":
            final = human["decision"]
    return dict(agent_valid=valid, raw=raw, final=final, reasons=reasons, review_sha256=key, human=human)
