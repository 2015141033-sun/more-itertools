"""独立复验开发阶段的 Decimal 风险，不影响原 20 项测试和样例标签。"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import check

PROBE = """
from decimal import Decimal
from more_itertools import numeric_range
import json
rows = []
for step in (Decimal('9E+999999'), Decimal('-9E+999999')):
    seq = numeric_range(-step, -step, step)
    row = dict(step=str(step), expected=list(seq)[::-1])
    try:
        row['actual'] = list(reversed(seq))
    except Exception as exc:
        row['actual'] = type(exc).__name__
    rows.append(row)
print(json.dumps(rows))
"""


def probe(sha):
    with TemporaryDirectory() as folder:
        for name, data in check.read_files(sha, check.PACKAGE, False).items():
            path = Path(folder, name)
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", "-E", "-s", "-c", PROBE], cwd=folder, timeout=15))


if __name__ == "__main__":
    target, = [r["target"] for r in check.load_json("dev/index.json") if r["id"] == "D05"]
    for sha, actual in [(check.BASE, []), (target, "Overflow")]:
        rows = probe(sha)
        print(json.dumps(dict(target=sha, cases=rows)))
        if not all(r["expected"] == [] and r["actual"] == actual for r in rows):
            sys.exit("未复现预期差异，请检查 Python 版本与 Decimal 上下文")
