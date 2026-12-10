"""Render the dated daily liquidation figure from the saved analysis."""

import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAPER, INK, SOFT = "#fbfaf7", "#142a30", "#51646a"
GRID, ACCENT, POINT = "#dedfda", "#b74724", "#66838a"


def font(size, bold=False):
    family = "segoeuib.ttf" if bold else "segoeui.ttf"
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / family
    portable = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(windows) if windows.is_file() else portable, size)


def millions(amount):
    return f"${amount / 1e6:,.1f}M"


def draw_cover(report, output):
    image = Image.new("RGB", (1480, 890), PAPER)
    draw = ImageDraw.Draw(image)
    days = report["days"]
    left, right, top, low, zero = 145, 1370, 211, 723, 770
    ceiling = 300_000_000
    x = lambda index: left + (right - left) * index / (len(days) - 1)
    y = lambda amount: low - (math.log10(max(1, amount)) / math.log10(ceiling)) * (low - top)

    draw.text((64, 46), "Aave liquidations, day by day", fill=INK, font=font(65, True))
    draw.text((68, 139), "Debt repaid · USD, log scale", fill=SOFT, font=font(24))
    draw.text((1415, 147), "8 JUL – 5 AUG 2024  /  UTC", anchor="ra", fill=INK, font=font(22))

    for level, label in ((100, "$100"), (10_000, "$10K"), (1_000_000, "$1M"), (100_000_000, "$100M")):
        line = y(level)
        draw.line((left, line, right, line), fill=GRID, width=2)
        draw.text((left - 16, line), label, anchor="rm", fill=SOFT, font=font(20))

    previous_total = report["before"]["debt_usd"]
    prior_y = y(previous_total)
    draw.line((left, prior_y, x(27), prior_y), fill=POINT, width=2)
    draw.text((left + 11, prior_y - 34), millions(previous_total) + " across the prior 28 days", fill=INK, font=font(22, True))

    for index, row in enumerate(days):
        cx, value = x(index), row["debt_usd"]
        color = ACCENT if index == len(days) - 1 else POINT
        if not value:
            draw.ellipse((cx - 3, zero - 3, cx + 3, zero + 3), fill=POINT)
            continue
        cy = y(value)
        draw.line((cx, low, cx, cy), fill=color if index == len(days) - 1 else GRID, width=3 if index == len(days) - 1 else 2)
        radius = 8 if index == len(days) - 1 else 5
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)

    prev_peak = max(enumerate(days[:-1]), key=lambda item: item[1]["debt_usd"])
    prev_x, prev_y = x(prev_peak[0]), y(prev_peak[1]["debt_usd"])
    draw.line((prev_x - 8, prev_y + 3, prev_x - 37, prev_y + 17), fill=POINT, width=2)
    draw.text((prev_x - 45, prev_y + 18), "Aug 4  " + millions(prev_peak[1]["debt_usd"]),
              anchor="rm", fill=INK, font=font(22))
    focus_y = y(days[-1]["debt_usd"])
    draw.text((right - 22, focus_y - 4), millions(days[-1]["debt_usd"]), anchor="rm", fill=ACCENT, font=font(31, True))

    draw.line((left, zero, right, zero), fill=GRID, width=1)
    draw.text((left - 16, zero), "No events", anchor="rm", fill=SOFT, font=font(17))
    for index, label in ((0, "Jul 8"), (7, "Jul 15"), (14, "Jul 22"), (21, "Jul 29"), (28, "Aug 5")):
        draw.text((x(index), 815), label, anchor="ma",
                  fill=ACCENT if index == 28 else SOFT, font=font(22, index == 28))
    output.parent.mkdir(exist_ok=True)
    image.save(output, optimize=True)


if __name__ == "__main__":
    report = json.loads((ROOT / "data/summary.json").read_text(encoding="utf-8"))
    draw_cover(report, ROOT / "assets/cover.png")
