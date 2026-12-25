"""在独立进程中导入一个版本，避免 Python 复用上一次的模块。"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from more_itertools import numeric_range


def probe(args, reverse):
    try:
        seq = numeric_range(*args)
        return list(reversed(seq)) if reverse else list(seq[::-1])
    except Exception as error:
        return type(error).__name__


def upstream():
    from tests.test_more import NumericRangeTests
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NumericRangeTests)
    report = unittest.TestResult()
    suite.run(report)
    failures = {case.id(): trace.strip().splitlines()[-1]
                for case, trace in report.failures + report.errors}
    return dict(total=report.testsRun, skipped=len(report.skipped), failures=failures,
                passed=report.testsRun - len(failures) - len(report.skipped),
                reverse_slice=probe((0, 10, 2), False), empty_reverse=probe((0,), True))


if __name__ == "__main__":
    if sys.argv[1] == "upstream":
        result = upstream()
    else:
        from cases import check
        result = check(numeric_range)
    print(json.dumps(result))
