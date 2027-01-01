"""Puts the pictures from shoot.py side by side (today, A, C), with a ring around every moved button."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).parent / "shots"
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
LOOKS = {"now": "Today", "a": "A  Bar moves down", "c": "C  Round button"}
W, H, GAP = 786, 1586, 50
for number, names in enumerate([["results", "home"], ["lesson", "settings"], ["setup", "deck"], ["recent", "mascot"]], 1):
    sheet = Image.new("RGB", (3 * W + 4 * GAP, 110 + len(names) * (H + GAP)), "#FFFFFF")
    draw = ImageDraw.Draw(sheet)
    for column, (look, title) in enumerate(LOOKS.items()):
        x = GAP + column * (W + GAP)
        draw.text((x + W / 2, 55), title, font=font, fill="#1F1A1C", anchor="mm")
        boxes = json.loads((OUT / f"boxes-{look}.json").read_text())
        for row, name in enumerate(names):
            y = 110 + row * (H + GAP)
            sheet.paste(Image.open(OUT / f"{name}-{look}.png").convert("RGB"), (x, y))
            draw.rectangle((x, y, x + W, y + H), outline="#D9C4C8", width=2)
            for bx, by, bw, bh in boxes[name]:
                cx, cy = x + 2 * (bx + bw / 2), y + 2 * (by + bh / 2)
                rx, ry = max(bw, 44) + 2, max(bh, 44) + 2
                draw.rounded_rectangle((cx - rx, cy - ry, cx + rx, cy + ry), 44, outline="#1769E0", width=7)
    sheet.save(OUT / f"compare-{number}.png")
