"""Build Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf (A3) + PNG previews of the part sheets.

R3.2: runs from design/tunnel_spec.json alone (no Fusion meshes / renders): every view is a hidden-line projection
computed by spec_hlr.py. Usage: python make_simple_drawings.py [part ids ...]  (ids = only those part sheets)."""
import json
import sys
import time
from pathlib import Path

from matplotlib.backends.backend_pdf import PdfPages

import simple_asm as A
from simple_sheets import draw

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
OUT = ROOT / "Drawings_PDF"
PREV = ROOT / "build" / "sheet_preview"
NAME = "ENR206_R3.2_Simple_Drawings.pdf"


def main(selected=None):
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    PREV.mkdir(parents=True, exist_ok=True)
    order = [p for p in sorted(SPEC["parts"]) if p[0] in "MP"] + ["R01", "R03", "R07"]
    if selected:
        order = [p for p in order if p in selected]
    asm = [("GA", "Whole tunnel - side + top views"), ("EX", "Exploded view + item list"), ("SN", "Where the sensors go (U5 + U10 pair)"),
           ("DT", "Close-ups: balance + U10, lid, inlet, fan, P10 pod"), ("BOM", "Parts list (2 sheets)"), ("BOM", ""), ("SEQ", "Build order")]
    total = 1 + len(asm) + len(order)
    index, n = [(1, "Cover - how to use these drawings")], 2
    for _, t in asm:
        if t:
            index.append((n, t))
        n += 1
    for pid in order:
        index.append((n, "%s  %s" % (pid, SPEC["parts"][pid]["name"])))
        n += 1
    lab = lambda i: "%d / %d" % (i, total)
    out = OUT / (NAME if not selected else NAME.replace(".pdf", "_partial.pdf"))
    with PdfPages(out) as pdf:
        A.cover(pdf, index, lab(1))
        A.overall(pdf, lab(2))
        A.exploded(pdf, lab(3))
        A.sensors(pdf, lab(4))
        A.details(pdf, lab(5))
        A.parts_list(pdf, [lab(6), lab(7)])
        A.build_order(pdf, lab(8))
        print("assembly sheets done %.0f s" % (time.time() - t0), flush=True)
        k = 9
        for pid in order:
            draw(pdf, pid, k, total, PREV)
            k += 1
        d = pdf.infodict()
        d["Title"] = "ENR206 Desktop Suction Wind Tunnel R3.2 - simple drawings"
        d["Subject"] = "All dimensions in millimetres (mm). Drawn from design/tunnel_spec.json (R3.2)."
    print("pages:", total, "->", out, "%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
