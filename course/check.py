"""python course/check.py --commit <完整提交号>，只用于可信的代码。"""

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = "1806a75b836b9eff4a7885a96ece6183f5fb6409"
PACKAGE = ("more_itertools/__init__.py", "more_itertools/more.py", "more_itertools/recipes.py")
TESTS = ("tests/__init__.py", "tests/test_more.py")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def git(*args):
    return subprocess.check_output(["git", *args], timeout=30)


def read_files(sha, paths, offline):
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("请使用完整的 40 位 Git 提交号")
    if not offline:
        if git("cat-file", "-t", sha).strip() != b"commit":
            raise ValueError("目标不是 Git 提交")
        return {p: git("show", f"{sha}:{p}") for p in paths}

    pins = load_json("pins.json")[sha]
    with ZipFile(HERE / "snapshots.zip") as archive:
        data = {p: archive.read(f"{sha}/{p}") for p in paths}
    for path, content in data.items():
        if digest(content) != pins[path]:
            raise ValueError(f"文件校验失败 {sha} {path}")
    return data


def execute(files, mode):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for name, data in files.items():
            dest = root / name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(data)
        for script in ("cases.py", "worker.py"):
            (root / script).write_bytes((HERE / script).read_bytes())
        out = subprocess.run(
            [sys.executable, "-I", "-B", "worker.py", mode], cwd=root,
            capture_output=True, text=True, timeout=15,
        )
        if out.returncode:
            raise RuntimeError(out.stderr.strip())
        return json.loads(out.stdout)


def regression(sha, offline=False):
    files = read_files(sha, PACKAGE, offline)
    rows = execute(files, "regression")
    if [row["id"] for row in rows] != [f"R{i:02}" for i in range(1, 21)]:
        raise ValueError("回归测试清单不完整")
    count = sum(row["passed"] for row in rows)
    return dict(base=BASE, target=sha, source="snapshot" if offline else "git",
                suite="numeric-range/1.0", python=platform.python_version(),
                hashes={p: digest(b) for p, b in files.items()},
                cases_sha256=digest((HERE / "cases.py").read_bytes()),
                passed=count, total=len(rows), status="PASS" if count == len(rows) else "FAIL",
                cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit", required=True)
    parser.add_argument("--offline", action="store_true", help="只从离线演示快照读取")
    args = parser.parse_args()
    try:
        result = regression(args.commit, args.offline)
    except Exception as error:
        print(json.dumps(dict(status="ERROR", target=args.commit, error=str(error))))
        sys.exit(2)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "PASS" else 1)
