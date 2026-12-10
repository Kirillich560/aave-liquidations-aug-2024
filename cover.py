"""Render the dated daily liquidation figure from the saved analysis."""

import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAPER, INK, SOFT = "#f4f3ee", "#202825", "#525e58"
GRID, ACCENT, POINT = "#d4d8cf", "#a63829", "#455d52"


def font(size, family):
    windows, portable = {
        "serif": ("georgia.ttf", "DejaVuSerif.ttf"),
        "mono": ("consola.ttf", "DejaVuSansMono.ttf"),
        "bold": ("consolab.ttf", "DejaVuSansMono-Bold.ttf"),
    }[family]
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / windows
    return ImageFont.truetype(str(path) if path.is_file() else portable, size)


def millions(amount):
    return f"${amount / 1e6:,.1f}M"


def draw_cover(report, output):
    image = Image.new("RGB", (1480, 850), PAPER)
    draw = ImageDraw.Draw(image)
    days = report["days"]
    left, right, top, low, zero = 166, 1370, 238, 685, 728
    ceiling = 300_000_000
    date_font = font(25, "mono")

    def x(index):
        return left + (right - left) * index / (len(days) - 1)

    def y(amount):
        return low - math.log10(amount) / math.log10(ceiling) * (low - top)

    draw.line((76, 63, 1404, 63), fill=INK, width=2)
    draw.text((76, 86), "ETHEREUM CORE", fill=SOFT, font=date_font)
    draw.text((1404, 86), "8 JUL – 5 AUG 2024  /  UTC", anchor="ra", fill=SOFT, font=date_font)
    draw.text((72, 128), "Debt repaid on Aave V3", fill=INK, font=font(68, "serif"))
    draw.text((76, 222), "USD · LOG SCALE", fill=SOFT, font=font(22, "mono"))

    for level, label in ((100, "$100"), (10_000, "$10k"), (1_000_000, "$1m"), (100_000_000, "$100m")):
        line_y = y(level)
        draw.line((left, line_y, right, line_y), fill=GRID, width=2)
        draw.text((left - 16, line_y), label, anchor="rm", fill=SOFT, font=font(22, "mono"))

    draw.line((left, zero, right, zero), fill=GRID, width=2)
    draw.text((left - 16, zero), "0", anchor="rm", fill=SOFT, font=font(22, "mono"))
    for index, row in enumerate(days):
        cx, value = x(index), row["debt_usd"]
        if not value:
            draw.ellipse((cx - 3, zero - 3, cx + 3, zero + 3), fill=POINT)
            continue
        is_focus = index == len(days) - 1
        cy = y(value)
        color, radius = (ACCENT, 8) if is_focus else (POINT, 5)
        draw.line((cx, low, cx, cy), fill=ACCENT if is_focus else GRID, width=2)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)

    previous_y = y(days[-2]["debt_usd"])
    previous_x = x(len(days) - 2)
    draw.line((previous_x - 8, previous_y - 3, previous_x - 45, previous_y - 22), fill=POINT, width=2)
    label = "4 AUG  " + millions(days[-2]["debt_usd"])
    draw.text((previous_x - 52, previous_y - 22), label, anchor="rm", fill=INK, font=font(23, "mono"))
    focus_y = y(days[-1]["debt_usd"])
    draw.text((right - 22, focus_y - 14), millions(days[-1]["debt_usd"]), anchor="rm",
              fill=ACCENT, font=font(39, "serif"))
    for index, label in ((0, "8 JUL"), (7, "15 JUL"), (14, "22 JUL"), (21, "29 JUL"), (28, "5 AUG")):
        final_day = index == len(days) - 1
        draw.text((x(index), 771), label, anchor="ma", fill=ACCENT if final_day else SOFT,
                  font=font(24, "bold") if final_day else date_font)
    output.parent.mkdir(exist_ok=True)
    image.save(output, optimize=True)


if __name__ == "__main__":
    report = json.loads((ROOT / "data/summary.json").read_text(encoding="utf-8"))
    draw_cover(report, ROOT / "assets/cover.png")
