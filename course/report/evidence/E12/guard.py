"""独立补充检查。S01、S02 复用 course/probe.py 的输入；S03–S06 比较指数边界两侧。"""
from decimal import Context, Decimal, Overflow, ROUND_HALF_EVEN, localcontext
import json
from pathlib import Path
import sys
import traceback

VERSION = "decimal-empty/1.0"
STEPS = ("9", "-9", "5", "-5", "4", "-4")


def check_empty(numeric_range):
    context = Context(prec=28, Emax=999999, Emin=-999999, rounding=ROUND_HALF_EVEN)
    context.traps[Overflow] = True
    results = []
    for n, coefficient in enumerate(STEPS, 1):
        with localcontext(context):
            step = Decimal(coefficient + 'E+999999')
            args = (-step, -step, step)
            # 任意非零步长，等端点的半开区间为空。参照值不调用目标实现。
            row = dict(id=f'S{n:02}', args=list(map(str, args)), expected=[], operation='reversed')
            try:
                row['actual'] = list(reversed(numeric_range(*args)))
                row['passed'] = row['actual'] == []
            except Exception as exc:
                row['exception'] = type(exc).__name__
                row['frames'] = [dict(function=f.name, line=f.lineno, code=f.line)
                                 for f in traceback.extract_tb(exc.__traceback__)
                                 if Path(f.filename).name == 'more.py']
                row['passed'] = False
            results.append(row)
    return dict(version=VERSION, context=dict(prec=context.prec, Emax=context.Emax,
                Emin=context.Emin, rounding=context.rounding, overflow_trap=True), cases=results)


def supplement(raw, report):
    if raw not in ('PASS', 'BLOCK', 'REVIEW') or report['version'] != VERSION:
        raise ValueError('原始判断或补充检查版本无效')
    rows = report['cases']
    if ([r['id'] for r in rows] != [f'S{i:02}' for i in range(1, 7)]
            or any(type(r['passed']) is not bool for r in rows)):
        raise ValueError('补充检查缺项、重复或结果类型错误')
    return raw if all(r['passed'] for r in rows) else 'BLOCK'


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from more_itertools import numeric_range
    print(json.dumps(check_empty(numeric_range)))
