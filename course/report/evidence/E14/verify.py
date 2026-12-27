"""统一离线复验。仅使用本地 Git 对象、两批在线回执和已签署的复核决定。"""
import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COURSE = ROOT / "course"
SUP = COURSE / "supplement"
E10 = HERE.parent / "E10"
E11 = HERE.parent / "E11"
sys.path.insert(0, str(SUP))
import batch
from batch import check, gate, read, require

ORIGINAL = batch.DEV + batch.HOLD
ORDER = ORIGINAL + batch.EXTRA
SUITES = (("baseline", "upstream"), ("improved", "upstream"), ("improved", "regression"))


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    data = path.read_bytes()
    if path.suffix in {".py", ".json", ".md", ".log"}:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return check.git(*args).decode().strip()


def run_step(args, tmp, log):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for key in ("OPENAI_API_KEY", "DEEPSEEK_API_KEY", "COURSE_CODEX_BIN", "GITHUB_STEP_SUMMARY"):
        env.pop(key, None)
    cmd = ["-B", *map(str, args)]
    proc = subprocess.run([sys.executable, *cmd], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
    output = proc.stdout.decode("utf-8", errors="replace").replace("\r", "")
    message = "\n".join(line.rstrip() for line in output.splitlines())
    line = f"$ python {' '.join(cmd)}\n{message}\nexit={proc.returncode}\n"
    for folder, label in ((tmp, "<OUT>"), (ROOT, "<REPO>")):
        line = line.replace(str(folder), label).replace(folder.as_posix(), label)
    log.write(line + "\n")
    log.flush()
    require(proc.returncode == 0, args[0] + " 失败，详见 verification.log")
    print(args[0], "OK", flush=True)


def check_versions():
    tags = {batch.V1["tag_name"]: read(E10/"labels.lock.json")["runner"],
            batch.TAG: batch.FROZEN_RUNNER}
    for tag, sha in tags.items():
        require(git("cat-file", "-t", tag) == "tag" and git("rev-parse", tag+"^{}") == sha,
                tag + " 冻结标签不符")
    batch.check_freeze()
    batch.check_runner(batch.FROZEN_RUNNER)
    return tags


def compare(name, replay, label, lock, decisions, head):
    extra = name in batch.EXTRA
    folder = SUP/"online" if extra else COURSE/"formal"
    if extra:
        folder = batch.source_for(folder, name)
    file = name + ".json"
    live = read(folder/file)
    offline = read(replay)
    receipt = read(folder/"receipts"/file)
    require(live["mode"] == "live" and offline["mode"] == "replay"
            and live["runner"] == lock["runner"] and offline["runner"] == head, name+" 运行版本")
    require(datetime.fromisoformat(live["started"]) > datetime.fromisoformat(lock["locked_at"]),
            name+" 标签锁定时间")
    for key in ("id", "provider", "binding", "file", "lines", "rule_files"):
        require(live[key] == offline[key], name+" "+key)
    binding = live["binding"]
    require(live["id"] == name and live["provider"] == "codex"
            and binding["target"] == label["target"] and live["rule_files"] == batch.V1["rule_files"],
            name+" 输入绑定")
    require(all(binding[k] == batch.V1[k] for k in ("base", "model", "effort", "cli", "rule", "schema_sha256")),
            name+" 模型配置")
    a = offline["improved"]
    require(a["agent_valid"] and live["improved"]["agent_valid"]
            and live["improved"]["agent"] == a["agent"] == receipt
            and gate.fingerprint(receipt) == a["review_sha256"] == live["improved"]["review_sha256"],
            name+" 回执")
    for group in ("baseline", "improved"):
        require(live[group]["raw"] == offline[group]["raw"], name+" "+group)
    for group, suite in SUITES:
        before, after = live[group][suite], offline[group][suite]
        gate.verify(after, binding, suite)
        # 解释器版本独立登记，测试输入、断言明细、来源和命令逐项比较。
        keys = (before.keys() | after.keys()) - {"seconds", "python"}
        require(all(before[k] == after[k] for k in keys), name+" "+group+" "+suite)
    b = offline["baseline"]
    require(b["upstream"]["failures"] == a["upstream"]["failures"], name+" 上游失败明细")
    findings = receipt["review"]["findings"]
    decision_file = (SUP/"online/decisions" if extra else E10/"decisions")/file
    require(bool(findings) == decision_file.is_file(), name+" 人工决定完整性")
    decision = read(decision_file) if findings else None
    if decision:
        require(datetime.fromisoformat(decision["at"]) >= datetime.fromisoformat(live["started"]),
                name+" 人工决定时间")
        if not extra:
            require(hashlib.sha256(decision_file.read_bytes()).hexdigest() == decisions[name]["decision_sha256"],
                    name+" 决定摘要")
    reports = {k: a[k] for k in ("upstream", "regression")}
    result = gate.decide(binding, set(live["lines"]), reports, receipt, decision)
    require(result["agent_valid"] and result["raw"] == a["raw"] and result["final"] == a["final"],
            name+" 门禁复算")
    return dict(id=name, batch="additional" if extra else "original", target=binding["target"],
                label=label["label"], baseline_live=live["baseline"]["raw"], baseline_replay=b["raw"],
                improved_live=live["improved"]["raw"], improved_replay=a["raw"],
                baseline_passed=b["upstream"]["passed"], improved_passed=a["upstream"]["passed"],
                regression_passed=a["regression"]["passed"],
                failed_cases=" ".join(c["id"] for c in a["regression"]["cases"] if not c["passed"]),
                findings=len(findings), human=decision["decision"] if decision else "",
                receipt_fingerprint=result["review_sha256"], source_sha256=binding["source_sha256"],
                match=True)


def hashes(folder):
    return {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def inputs():
    paths = [HERE/"verify.py", COURSE/"evaluation/freeze-v1.json", SUP/"freeze-v1.1.json",
             SUP/"batch.py", SUP/"stats.py", SUP/"labels.csv", E10/"labels.csv", E10/"labels.lock.json",
             E10/"复核校验记录.json", E11/"pairs.csv", E11/"metrics.csv", HERE.parents[1]/"analysis/verify_statistics.py"]
    for folder in (COURSE/"formal", E10/"decisions", SUP/"online", SUP/"statistics"):
        paths.extend(p for p in folder.rglob("*") if p.is_file())
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(paths)}


def archived():
    folder = HERE/"results"
    manifest = read(folder/"manifest.json")
    check_versions()
    require(manifest["inputs_sha256"] == inputs(), "复验输入摘要不符")
    files = hashes(folder)
    files.pop("manifest.json")
    require(manifest["outputs_sha256"] == files, "复验归档摘要不符")
    print("Archive verified:", len(files), "outputs")


def execute(out):
    started = now()
    tags = check_versions()
    head = git("rev-parse", "HEAD")
    sources = inputs()
    out.mkdir(parents=True, exist_ok=False)
    (out/"replay").mkdir()
    with TemporaryDirectory() as work, (out/"verification.log").open("x", encoding="utf-8", newline="\n") as log:
        tmp = Path(work)
        for args in (
            ["course/supplement/batch.py", "check", "--out", tmp/"precheck"],
            ["course/ci.py", "--formal", "--provider", "codex", "--out", tmp/"original"],
            ["course/supplement/batch.py", "verify", "--out", tmp/"supplement"],
            ["course/evaluation/analyze.py", "course/formal", tmp/"analysis",
             "--labels", "course/report/evidence/E10/labels.csv"],
            ["course/report/analysis/verify_statistics.py"],
        ):
            run_step(args, tmp, log)
        for folder, reference, names in (
            (tmp/"analysis", E11, ("pairs.csv", "metrics.csv")),
            (tmp/"supplement/statistics", SUP/"statistics", ("pairs.csv", "metrics.csv", "summary.md")),
        ):
            for file in names:
                require((folder/file).read_bytes() == (reference/file).read_bytes(), file+" 统计复算不一致")
        locks = [read(E10/"labels.lock.json"), read(SUP/"online/lock.json")]
        labels = {}
        for path in (E10/"labels.csv", SUP/"online/labels.csv"):
            with path.open(encoding="utf-8-sig", newline="") as f:
                labels.update({r["id"]: r for r in csv.DictReader(f)})
        decisions = read(E10/"复核校验记录.json")["records"]
        rows = []
        for name in ORDER:
            extra = name in batch.EXTRA
            src = tmp/("supplement/replay" if extra else "original/formal")
            path = out/"replay"/(name+".json")
            shutil.copyfile(src/path.name, path)
            rows.append(compare(name, path, labels[name], locks[int(extra)], decisions, head))
        recorded = {p.stem for folder in (E10/"decisions", SUP/"online/decisions")
                    for p in folder.glob("*.json")}
        require({r["id"] for r in rows if r["human"]} == set(decisions) == recorded, "人工决定清单不一致")
        by_id = {r["id"]: r for r in rows}
        require({r["id"] for r in rows if r["source_sha256"] == by_id["D09"]["source_sha256"]} == {"D09","V01"}
                and len({r["source_sha256"] for r in rows}) == 14, "重复变更关系异常")
    with (out/"comparison.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    require(inputs() == sources, "复验期间输入发生变化")
    meta = dict(started_utc=started, finished_utc=now(), mode="offline-replay", online_calls=0,
                code_head=head, frozen_tags=tags, python=platform.python_version(),
                platform=platform.platform(), git=git("--version"), pairs=len(rows),
                matched_judgments=2*len(rows), matched_test_reports=len(SUITES)*len(rows),
                valid_receipts=len(rows), human_decisions=sum(bool(r["human"]) for r in rows),
                counts={g: dict(Counter(r[g+"_replay"] for r in rows)) for g in ("baseline","improved")},
                inputs_sha256=sources, outputs_sha256=hashes(out))
    (out/"manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)+"\n",
                                     encoding="utf-8", newline="\n")
    print("Verified", len(rows), "pairs.", meta["counts"])


if __name__ == "__main__":
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="新建输出目录并完整复验，省略时仅核对归档摘要")
    args = parser.parse_args()
    if args.out is None:
        archived()
    else:
        execute(args.out.resolve())
