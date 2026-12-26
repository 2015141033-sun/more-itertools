"""课程 CI 验证证据链及三种状态。单个样例是否放行以 run.py 为准。"""
import sys
from pathlib import Path

from run import main, read

if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("课程 CI 只接受默认开发集")
    if main() == 2:
        sys.exit(2)
    states = set()
    for i in range(1, 10):
        name = f"D{i:02}"
        result = read(Path("course-output") / (name + ".json"))["improved"]
        if not result["agent_valid"]:
            sys.exit(f"{name} 审查证据无效")
        states.add(result["raw"])
    if states != {"PASS", "BLOCK", "REVIEW"}:
        sys.exit("开发集回放未覆盖三种门禁状态")
    print("9 份审查证据有效，已复现三种状态。课程自检成功不代表全部允许合并。")
