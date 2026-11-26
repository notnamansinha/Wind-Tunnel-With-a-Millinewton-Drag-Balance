"""Picture cards for Instructables: every picture in a step with two or more pictures goes on a 3:2 light-grey card with a
thin border and a "k / n" number in the corner.

Why: Instructables shows a step's pictures as a mosaic and crops each one to fill its tile, so labels at the edges were
cut off, white diagrams ran into each other, and a reader could not tell how many pictures a step had. On equal 3:2
cards nothing important is cropped, each tile stands apart, and the number matches the picture list at the top of the
step text (added in content.py).

Run after build_page.py (which rebuilds upload_by_step/):  python make_cards.py
Single-picture steps, the intro (cover photo) and Supplies are left as they are.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence

HERE = Path(__file__).resolve().parent
UP = HERE.parent / "upload_by_step"
FONT = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 64)
W, H = 2400, 1600
BG, EDGE, FRAME = (236, 236, 236), (150, 150, 150), (178, 178, 178)
ML, MR, MT, MB = 110, 110, 150, 110       # margins; the number badge sits in the top margin
MAX_UP = 2.0                              # never enlarge a small picture more than this


def card(img, k, n, scale=1.0):
    w, h = int(W * scale), int(H * scale)
    c = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, w - 1, h - 1], outline=EDGE, width=max(2, int(4 * scale)))
    bw, bh = w - int((ML + MR) * scale), h - int((MT + MB) * scale)
    f = min(bw / img.width, bh / img.height, MAX_UP)
    im = img.convert("RGB").resize((max(1, round(img.width * f)), max(1, round(img.height * f))), Image.LANCZOS)
    x = int(ML * scale) + (bw - im.width) // 2
    y = int(MT * scale) + (bh - im.height) // 2
    c.paste(im, (x, y))
    t = max(1, int(2 * scale))
    d.rectangle([x - t, y - t, x + im.width + t - 1, y + im.height + t - 1], outline=FRAME, width=t)
    font = FONT if scale == 1.0 else ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", int(64 * scale))
    label = "%d / %d" % (k, n)
    l, tp, r, b = d.textbbox((0, 0), label, font=font)
    px, py, x0, y0 = int(26 * scale), int(14 * scale), int(30 * scale), int(28 * scale)
    d.rounded_rectangle([x0, y0, x0 + (r - l) + 2 * px, y0 + (b - tp) + 2 * py], radius=int(14 * scale), fill=(20, 20, 20))
    d.text((x0 + px - l, y0 + py - tp), label, font=font, fill=(255, 255, 255))
    return c


def main():
    made = 0
    for folder in sorted(UP.iterdir()):
        if not folder.is_dir() or folder.name.startswith(("Step_00a", "Step_00b")):
            continue
        pics = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif"))
        if len(pics) < 2:
            continue
        for k, p in enumerate(pics, 1):
            src = Image.open(p)
            if p.suffix.lower() == ".gif":          # animated: card every frame, at 0.4 size to keep the file small
                frames, durs = [], []
                for fr in ImageSequence.Iterator(src):
                    frames.append(card(fr.copy(), k, len(pics), 0.4).quantize(colors=64, method=Image.MEDIANCUT))
                    durs.append(fr.info.get("duration", 80))
                src.close()
                frames[0].save(p, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
            else:
                c = card(src, k, len(pics))
                src.close()
                if p.name.startswith(("ph_",)) or "_ph_" in p.name or p.suffix.lower() in (".jpg", ".jpeg"):
                    out = p.with_suffix(".jpg")
                    c.save(out, quality=90, optimize=True)
                else:
                    out = p.with_suffix(".png")
                    c.save(out, optimize=True)
                if out != p:
                    p.unlink()
            made += 1
    print("cards made:", made)


if __name__ == "__main__":
    main()
