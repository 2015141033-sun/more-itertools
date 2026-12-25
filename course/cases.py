"""把 numeric_range 的结果和 Python 原生序列对照。"""

from decimal import Decimal
from fractions import Fraction


def cases():
    # 编号、原序列参数、切片。用 None 表示调用 reversed()。
    yield "R01", (0, 10, 2), slice(None, None, -1)
    yield "R02", (0,), None
    yield "R03", (10, 0, -2), slice(None, None, -1)
    yield "R04", (1, 10, 3), slice(None, None, -1)
    yield "R05", (1, 12, 2), slice(None, None, -2)
    yield "R06", (12, 1, -2), slice(4, 0, -2)
    yield "R07", (7,), slice(0, None, -1)
    yield "R08", (7,), slice(None, 0, -1)
    yield "R09", (7,), slice(None, -1, -1)
    yield "R10", (7,), slice(-2, -6, -1)
    yield "R11", (7,), slice(80, -80, -2)
    yield "R12", (4, 4), slice(None, None, -1)
    yield "R13", (8, 3, 1), None
    yield "R14", (0, 5, -1), None
    yield "R15", (0, 1), None
    yield "R16", (-5, 8, 3), None
    yield "R17", (9, -4, -3), None
    yield "R18", (0, 10, 2), slice(1, 4, 2)
    yield "R19", (Decimal('0.5'), Decimal('3'), Decimal('0.5')), slice(None, None, -2)
    yield "R20", (Fraction(1, 3), Fraction(2), Fraction(1, 3)), None


def reference(args):
    if isinstance(args[0], int):
        return list(range(*args))
    # 两组非整数用例均为正步长，逐次相加得到独立的参照值。
    start, stop, step = args
    values = []
    while start < stop:
        values.append(start)
        start += step
    return values


def check(numeric_range):
    results = []
    for name, args, key in cases():
        values = reference(args)
        expected = values[::-1] if key is None else values[key]
        row = dict(id=name, args=repr(args), operation="reversed" if key is None else repr(key),
                   expected=repr(expected))
        try:
            seq = numeric_range(*args)
            actual = list(reversed(seq)) if key is None else list(seq[key])
            row.update(actual=repr(actual), passed=actual == expected)
        except Exception as error:
            row.update(error=repr(error), passed=False)
        results.append(row)
    return results
