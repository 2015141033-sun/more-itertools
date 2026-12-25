"""本地演示。只读公开快照，不读初标文件和检验集。"""

import json
import platform
import sys

from check import BASE, HERE, PACKAGE, TESTS, digest, execute, load_json, read_files, regression

PAIRS = [
    ("1128", "1c21c3ae9c7991b73044fe16807b70d1cac61e0b",
     "3bbe636e23bdfa359d80e6851e0c37abbc860d4c",
     "reverse_slice", [], [8, 6, 4, 2, 0], "test_get_item_by_slice"),
    ("1153", "247e15b3a489d5805375c95dfa79486c9bd0eb1b", BASE,
     "empty_reverse", "IndexError", [], "test_empty_reversed"),
]


def upstream(code, tests):
    files = read_files(code, PACKAGE, True)
    files.update(read_files(tests, TESTS, True))
    return dict(code=code, tests=tests, **execute(files, "upstream"))


def history():
    records = []
    print("一、两次历史修复")
    for pr, old, new, key, before, after, test in PAIRS:
        original = upstream(old, old)
        exposed = upstream(old, new)
        fixed = upstream(new, new)
        if (original[key] != before or fixed[key] != after or original["failures"]
                or fixed["failures"] or list(exposed["failures"]) !=
                ["tests.test_more.NumericRangeTests." + test]):
            raise RuntimeError("历史行为发生变化，请检查 PR #" + pr)
        print(f"PR #{pr}  {before} -> {after}")
        for name, info in zip(("原代码 + 原测试", "原代码 + 新测试", "新代码 + 新测试"),
                              (original, exposed, fixed)):
            print(f"  {name}  {info['passed']}/{info['total']}")
        records.append(dict(pr=pr, original=original, exposed=exposed, fixed=fixed))
    return records


def development():
    index = load_json("dev/index.json")
    if len({s["target"] for s in index}) != 8 or len(index) != 8:
        raise ValueError("开发集需要 8 个独立提交")
    baseline = regression(BASE, True)
    if baseline["status"] != "PASS":
        raise RuntimeError("共同基线未通过新增测试")
    print("\n二、开发集自检（固定基线 20/20）")
    print("编号  提交前缀  上游方法  新增用例  失败用例")
    rows = []
    for i, sample in enumerate(index, 1):
        name, sha = sample["id"], sample["target"]
        if name != f"D{i:02}" or sample["base"] != BASE:
            raise ValueError("样例与基线不匹配")
        if digest((HERE / "dev" / (name + ".patch")).read_bytes()) != sample["patch_sha256"]:
            raise ValueError(name + " 补丁已变化")
        report = regression(sha, True)
        if report["hashes"]["more_itertools/more.py"] != sample["source_sha256"]:
            raise ValueError(name + " 快照与清单不符")
        original = upstream(sha, BASE)
        failed = [row["id"] for row in report["cases"] if not row["passed"]]
        print(f"{name}   {sha[:8]}  {original['passed']:2}/{original['total']}     "
              f"{report['passed']:2}/{report['total']}     {', '.join(failed) or '-'}")
        rows.append(dict(id=name, upstream=original, regression=report))
    return dict(baseline=baseline, development=rows)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    data = dict(python=platform.python_version(), history=history(), **development())
    out = HERE / "results.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("\n结果已保存到 results.json。以上为样例自检，未运行 AI 或检验集。")
