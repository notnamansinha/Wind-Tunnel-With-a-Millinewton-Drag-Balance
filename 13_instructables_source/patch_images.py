"""Fix images whose callouts no longer match the as-built tunnel (run after collect_images.py / collect_more_images.py).

- S03_04: keep only the two profile panels (the right-hand heat map is the discarded 1.0 mm empty-tunnel run)
- S15_01: replace the 'DRY-FIT ONLY NOW - glue in step C7' banner and the CAD-coordinate label
- S13_01: replace 'bolted DRY - no gasket' with the as-built note
Labels use the guide's monochrome style (white box, black border, Arial Bold).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IMG = Path(__file__).resolve().parent / "images"
FONT = r"C:\Windows\Fonts\arialbd.ttf"


def relabel(im, box, text, size=18):
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    d.rectangle(box, fill="white")
    f = ImageFont.truetype(FONT, size)
    lines = text.split("\n")
    w = max(d.textlength(t, font=f) for t in lines)
    h = size * 1.2 * len(lines)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bx0, by0 = cx - w / 2 - 8, cy - h / 2 - 5
    d.rectangle([bx0, by0, cx + w / 2 + 8, cy + h / 2 + 5], fill="white", outline="black", width=2)
    for k, t in enumerate(lines):
        d.text((cx - d.textlength(t, font=f) / 2, by0 + 5 + k * size * 1.2), t, fill="black", font=f)


p = IMG / "S03_04_cfd_uniformity.png"
im = Image.open(p)
if im.width > 1500:                       # not yet cropped
    im.crop((0, 0, int(im.width * 0.615), im.height)).save(p)

p = IMG / "S15_01_box_dry_fit.png"
im = Image.open(p).convert("RGB")
relabel(im, (355, 8, 1140, 58), "Balance-box panels: glue them in Step 20, after the force balance", 20)
relabel(im, (862, 655, 1258, 692), "M28 front side", 17)
im.save(p)

p = IMG / "S13_01_screens_joints.png"
im = Image.open(p).convert("RGB")
relabel(im, (505, 748, 893, 812), "Design: 32 × M3 × 12 bolts per joint set.\nWe glued every joint instead (Step 18).", 17)
im.save(p)
print("patched")
