"""Crop the transparent part renders and composite them on white (build/part_iso -> build/part_iso_white)."""
import glob, os
from PIL import Image
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")
os.makedirs(os.path.join(root, "part_iso_white"), exist_ok=True)
for f in sorted(glob.glob(os.path.join(root, "part_iso", "*.png"))):
    im = Image.open(f).convert("RGBA")
    bb = im.getchannel("A").getbbox()
    if bb:
        im = im.crop((max(bb[0] - 20, 0), max(bb[1] - 20, 0), min(bb[2] + 20, im.width), min(bb[3] + 20, im.height)))
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    bg.convert("RGB").save(f.replace("part_iso", "part_iso_white"))
print("cropped", len(glob.glob(os.path.join(root, "part_iso_white", "*.png"))))
