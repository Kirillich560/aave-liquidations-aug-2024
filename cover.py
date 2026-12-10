"""Render the dated daily liquidation figure from the saved analysis."""

import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAPER, INK, SOFT = "#f7f6f2", "#182132", "#4d5663"
GRID, ACCENT, POINT = "#d1d5dc", "#b43124", "#475e7d"


def font(size, family):
    windows, portable = {
        "display": ("ariblk.ttf", "DejaVuSans-Bold.ttf"),
        "regular": ("arial.ttf", "DejaVuSans.ttf"),
        "bold": ("arialbd.ttf", "DejaVuSans-Bold.ttf"),
    }[family]
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / windows
    return ImageFont.truetype(str(path) if path.is_file() else portable, size)


def millions(amount):
    return f"${amount / 1e6:,.1f}M"


def draw_cover(report, output):
    image = Image.new("RGB", (1480, 820), PAPER)
    draw = ImageDraw.Draw(image)
    days = report["days"]
    left, right, top, low, zero = 150, 1369, 202, 657, 691
    ceiling = 300_000_000
    date_font = font(25, "regular")

    def x(index):
        return left + (right - left) * index / (len(days) - 1)

    def y(amount):
        return low - math.log10(amount) / math.log10(ceiling) * (low - top)

    draw.text((67, 55), "Debt repaid on Aave V3", fill=INK, font=font(78, "display"))
    draw.text((73, 162), "USD (log scale)", fill=SOFT, font=font(24, "regular"))

    for level, label in ((100, "$100"), (10_000, "$10K"), (1_000_000, "$1M"), (100_000_000, "$100M")):
        line_y = y(level)
        draw.line((left, line_y, right, line_y), fill=GRID, width=2)
        draw.text((left - 16, line_y), label, anchor="rm", fill=SOFT, font=font(21, "regular"))

    draw.line((left, zero, right, zero), fill=GRID, width=2)
    draw.text((left - 16, zero), "0", anchor="rm", fill=SOFT, font=font(21, "regular"))
    for index, row in enumerate(days):
        cx, value = x(index), row["debt_usd"]
        if not value:
            draw.ellipse((cx - 3, zero - 3, cx + 3, zero + 3), fill=POINT)
            continue
        is_focus = index == len(days) - 1
        cy = y(value)
        color, radius = (ACCENT, 8) if is_focus else (POINT, 5)
        draw.line((cx, low, cx, cy), fill=ACCENT if is_focus else GRID, width=3 if is_focus else 2)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)

    previous_y = y(days[-2]["debt_usd"])
    previous_x = x(len(days) - 2)
    leader_x, leader_y = previous_x - 44, previous_y + 20
    draw.line([(previous_x - 7, previous_y + 3), (leader_x, leader_y), (leader_x - 20, leader_y)],
              fill=POINT, width=2)
    label = "4 Aug   " + millions(days[-2]["debt_usd"])
    draw.text((leader_x - 28, leader_y), label, anchor="rm", fill=INK, font=font(24, "bold"))
    focus_y = y(days[-1]["debt_usd"])
    draw.text((right - 23, focus_y - 9), millions(days[-1]["debt_usd"]), anchor="rm",
              fill=ACCENT, font=font(45, "bold"))
    for index, label in ((0, "8 Jul"), (7, "15 Jul"), (14, "22 Jul"), (21, "29 Jul"), (28, "5 Aug")):
        final_day = index == len(days) - 1
        draw.text((x(index), 714), label, anchor="ma", fill=ACCENT if final_day else SOFT,
                  font=font(26, "bold") if final_day else date_font)
    draw.text((left, 767), "8 July – 5 August 2024, UTC", fill=SOFT, font=font(22, "regular"))
    output.parent.mkdir(exist_ok=True)
    image.save(output, optimize=True)


if __name__ == "__main__":
    report = json.loads((ROOT / "data/summary.json").read_text(encoding="utf-8"))
    draw_cover(report, ROOT / "assets/daily-debt.png")
