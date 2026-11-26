"""Edit the team's photos for the Instructable: crop, straighten, gentle tone correction, sharpen, optional labels.

Usage:  python process_photos.py <folder with p01.jpg ... p26.jpg and v*.mp4>
Writes source/images/ph_*.jpg (long side 2000 px, JPEG quality 90, NO metadata: EXIF/GPS is dropped by re-encoding).
Labels follow the guide's monochrome style: white box, thin black border, black Arial Bold, black leader line with a
white halo so it reads on red acrylic. Label positions are fractions of the ORIGINAL photo (x, y).
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SRC = Path(sys.argv[1])
OUT = Path(__file__).resolve().parent / "images"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
LONG = 2000


def load(name):
    return ImageOps.exif_transpose(Image.open(SRC / name)).convert("RGB")


def tone(im, contrast_cut=0.6, color=0.96, bright=1.0):
    im = ImageOps.autocontrast(im, cutoff=contrast_cut, preserve_tone=True)
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    im = ImageEnhance.Color(im).enhance(color)
    return im


def finish(im, out):
    im = im.copy()
    im.thumbnail((LONG, LONG), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=3))
    im.save(OUT / out, "JPEG", quality=90, optimize=True)   # no exif= argument -> metadata dropped
    print(out, im.size)


def crop(im, box, rotate=0.0):
    if rotate:
        im = im.rotate(rotate, resample=Image.BICUBIC, expand=False)
    W, H = im.size
    x0, y0, x1, y1 = box
    return im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))), (x0, y0, x1, y1)


def label(im, box, items, arrows=()):
    """items: (text, anchor_xy, label_xy) in original-photo fractions; box = crop box used."""
    im = im.copy()
    d = ImageDraw.Draw(im)
    W, H = im.size
    x0, y0, x1, y1 = box
    to_px = lambda fx, fy: ((fx - x0) / (x1 - x0) * W, (fy - y0) / (y1 - y0) * H)
    fs = max(22, int(W * 0.021))
    font = ImageFont.truetype(FONT, fs)
    pad = int(fs * 0.45)
    lw = max(3, W // 600)
    for (start, end, text) in arrows:   # flow arrows
        sx, sy = to_px(*start)
        ex, ey = to_px(*end)
        d.line([(sx, sy), (ex, ey)], fill="white", width=lw * 5)
        d.line([(sx, sy), (ex, ey)], fill="black", width=lw * 2)
        import math
        a = math.atan2(ey - sy, ex - sx)
        L = fs * 1.1
        head = [(ex, ey), (ex - L * math.cos(a - 0.45), ey - L * math.sin(a - 0.45)),
                (ex - L * math.cos(a + 0.45), ey - L * math.sin(a + 0.45))]
        d.polygon(head, fill="black", outline="white")
        tw = d.textlength(text, font=font)
        mx, my = (sx + ex) / 2, min(sy, ey) - fs * 1.6
        d.rectangle([mx - tw / 2 - pad, my - pad * 0.6, mx + tw / 2 + pad, my + fs + pad * 0.6], fill="white", outline="black", width=2)
        d.text((mx - tw / 2, my), text, fill="black", font=font)
    boxes = []
    for text, anchor, at in items:
        ax, ay = to_px(*anchor)
        lx, ly = to_px(*at)
        lines = text.split("\n")
        tw = max(d.textlength(t, font=font) for t in lines)
        th = fs * 1.18 * len(lines)
        bx0 = min(max(lx - tw / 2 - pad, 6), W - tw - 2 * pad - 6)
        by0 = min(max(ly - th / 2 - pad, 6), H - th - 2 * pad - 6)
        bx1, by1 = bx0 + tw + 2 * pad, by0 + th + 2 * pad
        # leader from the nearest point of the box edge to the anchor
        cx = min(max(ax, bx0), bx1)
        cy = min(max(ay, by0), by1)
        d.line([(cx, cy), (ax, ay)], fill="white", width=lw + 4)
        d.line([(cx, cy), (ax, ay)], fill="black", width=lw)
        r = lw * 2.2
        d.ellipse([ax - r, ay - r, ax + r, ay + r], fill="black", outline="white", width=2)
        boxes.append((bx0, by0, bx1, by1, lines))
    for bx0, by0, bx1, by1, lines in boxes:
        d.rectangle([bx0, by0, bx1, by1], fill="white", outline="black", width=2)
        for k, t in enumerate(lines):
            d.text((bx0 + pad, by0 + pad + k * fs * 1.18), t, fill="black", font=font)
    return im


# ------------------------------------------------------------------ cover and overview
im = tone(load("p09.jpg"), bright=1.03)
c, b = crop(im, (0.0, 0.06, 0.96, 0.98))
finish(c, "ph_00_cover_side_view.jpg")
c, b = crop(im, (0.0, 0.29, 1.0, 0.87))
c = label(c, b, [
    ("Fan", (0.155, 0.53), (0.09, 0.355)),
    ("Diffuser", (0.30, 0.505), (0.255, 0.355)),
    ("Test section", (0.49, 0.535), (0.45, 0.355)),
    ("Contraction", (0.675, 0.505), (0.655, 0.355)),
    ("Settling chamber\n(straws inside)", (0.83, 0.48), (0.85, 0.35)),
    ("Inlet screen", (0.885, 0.64), (0.93, 0.815)),
    ("Balance box\n(load cell inside)", (0.497, 0.655), (0.60, 0.815)),
    ("ESP32 on two\nbreadboards", (0.36, 0.73), (0.20, 0.815)),
], arrows=[((0.995, 0.47), (0.915, 0.47), "Air in")])
finish(c, "ph_01_overview_labelled.jpg")

# ------------------------------------------------------------------ inlet, fan, overall views
c, _ = crop(tone(load("p26.jpg")), (0.06, 0.16, 1.0, 0.96))
finish(c, "ph_02_inlet_end_view.jpg")
c, _ = crop(tone(load("p16.jpg"), contrast_cut=0.4, color=0.94), (0.0, 0.10, 1.0, 1.0))
finish(c, "ph_03_tunnel_daylight.jpg")
c, _ = crop(tone(load("p11.jpg")), (0.0, 0.08, 1.0, 1.0))
finish(c, "ph_04_fan_end_view.jpg")
c, _ = crop(tone(load("p14.jpg"), color=0.93), (0.04, 0.12, 0.96, 0.92))
finish(c, "ph_05_fan_rear.jpg")
c, _ = crop(tone(load("p17.jpg")), (0.03, 0.0, 0.97, 1.0))
finish(c, "ph_06_inlet_screen_straws.jpg")
c, _ = crop(tone(load("p12.jpg")), (0.0, 0.0, 1.0, 0.74))
finish(c, "ph_07_taped_joints_top_view.jpg")

# ------------------------------------------------------------------ fabrication / assembly
c, _ = crop(tone(load("p04.jpg")), (0.0, 0.0, 1.0, 0.86))
finish(c, "ph_08_laser_parts_labelled.jpg")
c, _ = crop(tone(load("p01.jpg")), (0.0, 0.05, 1.0, 0.80))
finish(c, "ph_09_assembly_in_progress.jpg")
c, _ = crop(tone(load("p05.jpg")), (0.0, 0.0, 1.0, 1.0))
finish(c, "ph_10_assembly_top_view.jpg")

# ------------------------------------------------------------------ test section, balance, electronics
c, _ = crop(tone(load("p18.jpg"), color=0.94), (0.06, 0.0, 1.0, 0.96))
finish(c, "ph_11_test_section_cube.jpg")
c, _ = crop(tone(load("p24.jpg")), (0.0, 0.22, 1.0, 0.97))
finish(c, "ph_12_cube_on_sting.jpg")
im = tone(load("p19.jpg"), color=0.92)
c, b = crop(im, (0.20, 0.22, 0.86, 0.73))
c = label(c, b, [
    ("1 kg load cell", (0.72, 0.585), (0.74, 0.29)),
    ("Sting clamp P08\n(free end of the cell)", (0.55, 0.50), (0.31, 0.31)),
    ("Sting, Ø2 mm", (0.497, 0.665), (0.31, 0.665)),
])
finish(c, "ph_13_balance_inside.jpg")
c, _ = crop(tone(load("p20.jpg")), (0.0, 0.0, 1.0, 1.0))
finish(c, "ph_14_balance_box_front.jpg")
im = tone(load("p25.jpg"))
c, b = crop(im, (0.0, 0.0, 0.92, 0.90))
c = label(c, b, [
    ("HX711", (0.29, 0.42), (0.30, 0.74)),
    ("Load-cell wires through the\ncable hole, sealed with hot glue", (0.12, 0.44), (0.17, 0.10)),
    ("Level converter\n(wrapped in tape)", (0.64, 0.41), (0.74, 0.66)),
])
finish(c, "ph_15_hx711_outside_box.jpg")
c, _ = crop(tone(load("p22.jpg"), color=0.94), (0.0, 0.0, 1.0, 1.0))
finish(c, "ph_16_test_section_and_sensors.jpg")
c, _ = crop(tone(load("p21.jpg")), (0.06, 0.08, 0.98, 1.0))
finish(c, "ph_17_breadboards_esp32.jpg")
c, _ = crop(tone(load("p02.jpg")), (0.0, 0.0, 0.92, 0.92))
finish(c, "ph_18_lcd_module.jpg")
# p10 (bench with laptop) is not used: the laptop screen showed a chat window


# ------------------------------------------------------------------ stills from the videos
def frame(video, t, out, crop_box=None):
    tmp = OUT / "_frame.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(SRC / video), "-frames:v", "1", str(tmp)], check=True)
    im = tone(Image.open(tmp).convert("RGB"))
    if crop_box:
        im, _ = crop(im, crop_box)
    finish(im, out)
    tmp.unlink()


frame("v4.mp4", 3.1, "ph_20_laser_cutting.jpg", (0.0, 0.10, 1.0, 0.90))
# the maker still from v5 is not used (the author asked for no photo of himself)
