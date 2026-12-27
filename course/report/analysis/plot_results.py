"""Draw report figures 3–5 from independently verified live observations."""
import argparse
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from final_statistics import NAMES, compute, two

INK, MUTED, LINE = "#132F49", "#486178", "#D8E2EA"
BLUE, TEAL, LIGHT = "#395FA7", "#00786D", "#9DD6CA"
AMBER, PALE, GREY = "#9A480C", "#DCF4ED", "#F2F6FA"


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(str(args.bold_font if bold else args.font), size * S)


def box(x, y, w, h, fill, radius=0):
    bounds = tuple(round(z * S) for z in (x, y, x+w, y+h))
    draw.rounded_rectangle(bounds, radius=radius*S, fill=fill)


def text(x, y, value, size=19, color=INK, bold=False, align="l"):
    draw.text((round(x*S), round(y*S)), str(value), font=font(size, bold),
              fill=color, anchor=align + "m")


def dot(x, y, radius, fill):
    draw.ellipse(tuple(round(z*S) for z in (x-radius, y-radius, x+radius, y+radius)), fill)


def start(height, number, title, caption):
    global canvas, draw
    canvas = Image.new("RGB", (1200*S, height*S), "white")
    draw = ImageDraw.Draw(canvas)
    box(40, 35, 6, 70, TEAL, 3)
    text(65, 49, title, 32, INK, True)
    text(65, 92, caption, 18, MUTED)
    text(1160, 51, f"图  {number:02}", 21, TEAL, True, "r")


def finish(name, note):
    y = canvas.height // S - 73
    box(40, y, 1120, 1, LINE)
    text(40, y+34, note, 18, MUTED)
    canvas.save(args.out / (name + ".png"))


def rates(metrics):
    start(682, 3, "缺陷变更的漏放率", "分母为各范围内的应阻断变更数。条形越短，漏放越少。")
    x0, w = 232, 514
    for j, (label, color) in enumerate([("基线组", BLUE), ("改进组", TEAL)]):
        box(42+j*127, 137, 25, 14, color, 3)
        text(78+j*127, 143, label, 19, color, True)
    text(901, 143, "漏放率（例数）", 18, MUTED, True, "m")
    text(1083, 143, "降幅（百分点）", 18, MUTED, True, "m")
    for j in range(6):
        x = x0 + w*j/5
        box(x, 176, 0.6, 378, LINE)
        text(x, 576, f"{j*20}%", 17, MUTED, False, "m")
    for j, scope in enumerate(("distinct", "distinct_dev", "holdout")):
        y = 239 + j*126
        base, improved = (metrics[scope, g] for g in ("baseline", "improved"))
        text(42, y-15, NAMES[scope], 23, INK, True)
        text(42, y+20, f"{base['n']} 项变更", 18, MUTED)
        for dy, row, color in [(-21, base, BLUE), (21, improved, TEAL)]:
            rate = row["miss_rate"]
            if rate:
                box(x0, y+dy-12, w*float(rate), 24, color, 3)
            else:
                dot(x0, y+dy, 5, color)
            text(894, y+dy, two(rate*100)+"%", 23, color, True, "r")
            text(980, y+dy, f"{row['FN']} / {row['should_block']}", 19, MUTED, False, "r")
        delta = (base["miss_rate"] - improved["miss_rate"])*100
        box(1010, y-27, 148, 54, PALE, 8)
        text(1084, y, two(delta), 25, TEAL, True, "m")
        if j < 2:
            box(40, y+63, 1120, 0.5, LINE)
    finish("miss-rates", "去重开发集与原留出集合计 14 项独立变更。D10、D11 均应通过，未增加漏放率的分母。")


def case_rows(rows):
    for j, r in enumerate(rows):
        y = 211 + 45*j + 16*(j >= 9) + 16*(j >= 13)
        if j in (0, 9, 13):
            count, label = {0: (9, "原开发集"), 9: (4, "原留出集"), 13: (2, "补充批次")}[j]
            box(40, y-22, 106, count*45-1, GREY, 5)
            text(93, y+(count-1)*22.5, label, 18, MUTED, True, "m")
        key = r["id"]
        text(199, y, key, 19, INK, True, "m")
        if key == "D09":
            text(222, y-4, "*", 18, MUTED, True)
        box(153, y+22, 1007, 0.5, LINE)
        yield y, r


def decisions(rows):
    start(986, 4, "逐例判定与测试证据", "15 个目标提交  /  每例 19 项原有测试、20 项回归检查及 1 份 AI 审查回执")
    box(40, 129, 1120, 47, INK, 6)
    columns = [(93, "范围"), (199, "编号"), (309, "人工标签"), (437, "基线组"),
               (562, "原测试失败"), (690, "回归失败"), (802, "AI 提示"), (924, "改进组"), (1080, "结果")]
    for x, label in columns:
        text(x, 152, label, 18, "white", True, "m")
    for y, r in case_rows(rows):
        positive = r["label"] == "BLOCK"
        b, i = r["baseline"], r["improved"]
        text(309, y, "应阻断" if positive else "应通过", 18, INK, False, "m")
        for x, mode in [(437, b), (924, i)]:
            text(x, y, mode, 18, INK if mode == "BLOCK" else MUTED, mode == "BLOCK", "m")
        for x, n in [(562, 19-r["upstream_passed"]), (690, 20-r["regression_passed"]),
                     (802, r["findings"])]:
            text(x, y, n, 19, INK if n else "#637689", bool(n), "m")
        outcome, fg, bg = {
            ("PASS", "PASS", "PASS"): ("均放行", MUTED, GREY),
            ("BLOCK", "BLOCK", "BLOCK"): ("均拦截", BLUE, "#E7EEFC"),
            ("BLOCK", "PASS", "BLOCK"): ("新增拦截", TEAL, PALE),
            ("BLOCK", "PASS", "PASS"): ("仍漏放", AMBER, "#FFE9CF"),
        }[r["label"], b, i]
        box(1011, y-16, 138, 32, bg, 5)
        text(1080, y, outcome, 18, fg, True, "m")
    finish("paired-decisions", "* D09 与 V01 变更相同，合并去重保留 V01。失败与提示列按项计数，判定列保留门禁原始结果。")


def times(rows):
    start(986, 5, "在线检查耗时与构成", "单位为秒  /  条形全长表示改进组总耗时，圆点表示同一提交的基线组耗时。")
    x0, w = 259, 555
    dot(53, 141, 6, BLUE)
    text(71, 140, "基线组", 18, BLUE, True)
    box(173, 133, 25, 15, TEAL, 2)
    text(209, 140, "AI 调用", 18, TEAL, True)
    box(319, 133, 25, 15, LIGHT, 2)
    text(355, 140, "改进组其余耗时", 18, MUTED, True)
    for j in range(5):
        x = x0 + w*j/4
        text(x, 175, j*5, 16, MUTED, False, "m")
        box(x, 191, 0.5, 702, LINE)
    columns = [(922, "基线组", "baseline_seconds", BLUE), (1037, "改进组", "improved_seconds", INK),
               (1156, "AI 调用", "ai_seconds", TEAL)]
    for x, label, _, color in columns:
        text(x, 157, label, 18, color, True, "r")
    for y, r in case_rows(rows):
        def length(field):
            return w*float(r[field])/20
        if r["improved_seconds"] > 20:
            raise ValueError("Time outside chart scale")
        box(x0, y-3, length("improved_seconds"), 16, LIGHT)
        box(x0, y-3, length("ai_seconds"), 16, TEAL)
        dot(x0 + length("baseline_seconds"), y-11, 5, BLUE)
        for x, _, field, color in columns:
            text(x, y, two(r[field]), 19, color, True, "r")
    finish("online-time", "* D09 仅在合并去重时排除。AI 调用已计入改进组总耗时，两组均不含人工等待、CI 排队和离线复验。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"))
    parser.add_argument("--bold-font", type=Path, default=Path("C:/Windows/Fonts/msyhbd.ttc"))
    parser.add_argument("--scale", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    if not args.font.is_file() or not args.bold_font.is_file():
        parser.error("请用 --font 和 --bold-font 指定常规与粗体中文字体路径")
    S = args.scale
    observations, metrics = compute()
    args.out.mkdir(parents=True, exist_ok=False)
    rates(metrics)
    decisions(observations)
    times(observations)
