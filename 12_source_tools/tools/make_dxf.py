"""Laser files from design/tunnel_spec.json, for two complete builds:

  Acrylic_3mm/   every flat part in 3 mm clear acrylic (professor's baseline)
  MDF_3mm/       every flat part in 3 mm MDF, except the parts tagged ACRYLIC in the spec (since 4 Nov 2026 the whole test section:
                 floor M13, both side walls M14, lid M15; before that the lid + one side wall,
                 thesis 5.4) which are cut from acrylic: MDF_3mm/acrylic_windows/

Each set: one 1:1 mm DXF per part (individual/), A3 nests (nested/), CUTTING_LIST.csv.
Also a kerf / fit coupon, HOLD parts kept apart, and a re-open check of every DXF."""
import csv
import json
import math
import shutil
from pathlib import Path

import ezdxf
import rectpack

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
OUT = ROOT / "Laser_Cutting"
HOLD = ROOT / "Holds_and_Validation" / "Laser_HOLD"
STOCK = (420.0, 297.0)       # A3 sheet
USE = (400.0, 297.0)         # nests use only 400 x 297 of it: fits a 400 x 300 laser bed (A3 trimmed to 400) or anything larger
MARGIN, GAP = 5.0, 4.0
LAYERS = {"CUT": 1, "ENGRAVE": 5, "HOLD_DO_NOT_CUT": 6, "LABEL_DO_NOT_CUT": 3, "SHEET_EDGE_DO_NOT_CUT": 8}


def new_doc():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.header["$MEASUREMENT"] = 1
    doc.header["$INSUNITS"] = 4
    for name, color in LAYERS.items():
        doc.layers.add(name, color=color)
    return doc


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def draw_part(msp, part, dx=0.0, dy=0.0, rot=False, label=None, include_hold=True):
    x0, y0, x1, y1 = bbox(part["outline"])

    def tf(p):
        x, y = p[0] - x0, p[1] - y0
        if rot:
            x, y = (y1 - y0) - y, x
        return (x + dx, y + dy)

    msp.add_lwpolyline([tf(p) for p in part["outline"]], close=True, dxfattribs={"layer": "CUT"})
    cut_len = sum(math.dist(a, b) for a, b in zip(part["outline"], part["outline"][1:] + part["outline"][:1]))
    for h in part["holes"]:
        layer = h["layer"] if h["layer"] in LAYERS else "CUT"
        if layer == "HOLD_DO_NOT_CUT" and not include_hold:
            continue
        if h["type"] == "circle":
            msp.add_circle(tf(h["c"]), h["d"] / 2, dxfattribs={"layer": layer})
            cut_len += math.pi * h["d"] if layer == "CUT" else 0
        else:
            msp.add_lwpolyline([tf(p) for p in h["pts"]], close=True, dxfattribs={"layer": layer})
            if layer == "CUT":
                cut_len += sum(math.dist(a, b) for a, b in zip(h["pts"], h["pts"][1:] + h["pts"][:1]))
    for t in part["engrave"]:
        layer = t["layer"] if t["layer"] in LAYERS else "ENGRAVE"
        x, y = tf(t["pos"])
        msp.add_text(t["text"], height=t["h"], rotation=90 if rot else 0, dxfattribs={"layer": layer}).set_placement((x, y))
    if label:
        msp.add_text(label, height=2.5, dxfattribs={"layer": "LABEL_DO_NOT_CUT"}).set_placement((dx, dy - 4.5))
    return cut_len


def area(part):
    def shoelace(pts):
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2
    a = shoelace(part["outline"])
    for h in part["holes"]:
        if h["layer"] == "CUT":
            a -= math.pi * h["d"] ** 2 / 4 if h["type"] == "circle" else shoelace(h["pts"])
    return a


def safe(name):
    return "".join(c if c.isalnum() else "_" for c in name).strip("_").replace("__", "_")


def mdf_split(pid, part, qty):
    """(mdf_qty, acrylic_window_qty) for the MDF build."""
    tag = part.get("mdf_build", "MDF")
    if tag.startswith("ACRYLIC ("):
        if "/" in tag:            # M14: +Y window acrylic, -Y wall MDF
            return qty - 1, 1
        return 0, qty
    return qty, 0


def nest(parts_qty, folder, title):
    items = []
    for pid, (part, q) in parts_qty.items():
        x0, y0, x1, y1 = bbox(part["outline"])
        items += [(pid, k, x1 - x0, y1 - y0) for k in range(q)]
    if not items:
        return {}
    packer = rectpack.newPacker(rotation=True, pack_algo=rectpack.MaxRectsBssf, sort_algo=rectpack.SORT_AREA)
    for pid, k, w, h in items:
        packer.add_rect(w + GAP, h + GAP + 5, rid=(pid, k))
    for _ in range(len(items)):
        packer.add_bin(USE[0] - 2 * MARGIN, USE[1] - 2 * MARGIN - 3)    # -3: a rotated part keeps its 5 mm label offset in y
    packer.pack()
    bins = {}
    for b, x, y, w, h, rid in packer.rect_list():
        bins.setdefault(b, []).append((x, y, w, h, rid))
    sheet_of = {}
    folder.mkdir(parents=True, exist_ok=True)
    for n, (b, rects) in enumerate(sorted(bins.items()), 1):
        doc = new_doc()
        msp = doc.modelspace()
        msp.add_lwpolyline([(0, 0), (STOCK[0], 0), STOCK, (0, STOCK[1])], close=True, dxfattribs={"layer": "SHEET_EDGE_DO_NOT_CUT"})
        msp.add_lwpolyline([(0, 0), (USE[0], 0), USE, (0, USE[1])], close=True, dxfattribs={"layer": "SHEET_EDGE_DO_NOT_CUT"})
        for x, y, w, h, (pid, k) in rects:
            part = parts_qty[pid][0]
            x0, y0, x1, y1 = bbox(part["outline"])
            rot = abs((w - GAP) - (x1 - x0)) > 1e-6
            draw_part(msp, part, MARGIN + x + GAP / 2, MARGIN + y + GAP / 2 + 5, rot=rot, label=pid, include_hold=False)
            sheet_of.setdefault(pid, []).append(n)
        msp.add_text("%s - sheet %d - A3 420 x 297, parts inside 400 x 297 - cut the CUT layer only" % (title, n), height=3,
                     dxfattribs={"layer": "LABEL_DO_NOT_CUT"}).set_placement((MARGIN, 1.5))
        doc.saveas(folder / ("NEST_A3_sheet_%02d.dxf" % n))
    return {pid: sorted(set(v)) for pid, v in sheet_of.items()}


def coupon(path, material):
    doc = new_doc()
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (90, 0), (90, 45), (0, 45)], close=True, dxfattribs={"layer": "CUT"})
    for i, w in enumerate((3.0, 3.1, 3.2, 3.3, 3.4)):
        x = 6 + i * 12
        msp.add_lwpolyline([(x, 25), (x + w, 25), (x + w, 37.2), (x, 37.2)], close=True, dxfattribs={"layer": "CUT"})
        msp.add_text("%.1f" % w, height=2.2, dxfattribs={"layer": "ENGRAVE"}).set_placement((x - 1, 20))
    for i, d in enumerate((3.2, 3.4, 4.3, 6.0, 6.4, 8.0)):
        x = 8 + i * 13
        msp.add_circle((x, 10), d / 2, dxfattribs={"layer": "CUT"})
        msp.add_text("%g" % d, height=2.2, dxfattribs={"layer": "ENGRAVE"}).set_placement((x - 2.5, 2.5))
    msp.add_lwpolyline([(68, 25), (86, 25), (86, 31), (80, 31), (80, 34), (74, 34), (74, 31), (68, 31)], close=True, dxfattribs={"layer": "CUT"})
    msp.add_text("KERF COUPON (%s) - cut first, measure with calipers" % material, height=2.5, dxfattribs={"layer": "LABEL_DO_NOT_CUT"}).set_placement((0, -5))
    doc.saveas(path)


def nest_check(fn, name, want):
    """re-open one nest DXF and check it independently of how it was written."""
    d = ezdxf.readfile(fn)
    msp = d.modelspace()
    boxes, problems = [], []
    for e in msp:
        if e.dxf.layer != "CUT":
            continue
        if e.dxftype() == "LWPOLYLINE":
            if not e.closed:
                problems.append("open polyline")
            boxes.append(bbox([p[:2] for p in e.get_points()]))
        elif e.dxftype() == "CIRCLE":
            cx, cy, r = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
            boxes.append((cx - r, cy - r, cx + r, cy + r))
    if d.header["$INSUNITS"] != 4:
        problems.append("units not mm")
    if any(e.dxf.layer == "HOLD_DO_NOT_CUT" for e in msp):
        problems.append("HOLD entity")
    if boxes and (min(b[0] for b in boxes) < -1e-6 or min(b[1] for b in boxes) < -1e-6 or max(b[2] for b in boxes) > USE[0] + 1e-6 or max(b[3] for b in boxes) > USE[1] + 1e-6):
        problems.append("cut outside 400 x 297")
    inside = lambda a, b: a is not b and a[0] >= b[0] - 1e-6 and a[1] >= b[1] - 1e-6 and a[2] <= b[2] + 1e-6 and a[3] <= b[3] + 1e-6
    outer = [a for a in boxes if not any(inside(a, b) for b in boxes)]
    overl = sum(1 for i, a in enumerate(outer) for b in outer[i + 1:] if min(a[2], b[2]) - max(a[0], b[0]) > 1e-6 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-6)
    if overl:
        problems.append("%d outline overlaps" % overl)
    # the nest writes one 2.5 mm part-ID label under each piece (the parts' own engraved IDs are 3.5 mm)
    labels = [e.dxf.text for e in msp.query("TEXT") if e.dxf.layer == "LABEL_DO_NOT_CUT" and e.dxf.text in SPEC["parts"] and abs(e.dxf.height - 2.5) < 1e-6]
    if len(outer) != len(labels):
        problems.append("pieces: %d outer outlines but %d labels" % (len(outer), len(labels)))
    for pid in set(labels):
        want[pid] = want.get(pid, 0) - labels.count(pid)
    return "%-6s %-30s %-24s %2d pieces  %s" % ("OK" if not problems else "CHECK", name, fn.name, len(labels), "; ".join(problems))


def main():
    qty = SPEC["qty"]
    sheets = {pid: p for pid, p in SPEC["parts"].items() if p["kind"] == "sheet"}
    for d in (OUT / "Acrylic_3mm", OUT / "MDF_3mm", HOLD):     # generated output only: start clean so no stale part survives
        shutil.rmtree(d, ignore_errors=True)
    HOLD.mkdir(parents=True, exist_ok=True)
    sets = {"Acrylic_3mm": {"desc": "3 mm clear cast acrylic", "parts": {}}, "MDF_3mm": {"desc": "3 mm MDF", "parts": {}},
            "MDF_3mm/acrylic_windows": {"desc": "3 mm clear acrylic (windows for the MDF build)", "parts": {}}}
    for pid, part in sorted(sheets.items()):
        if part["status"] == "HOLD":
            continue
        sets["Acrylic_3mm"]["parts"][pid] = (part, qty[pid])
        m, w = mdf_split(pid, part, qty[pid])
        if m:
            sets["MDF_3mm"]["parts"][pid] = (part, m)
        if w:
            sets["MDF_3mm/acrylic_windows"]["parts"][pid] = (part, w)
    lists = {}
    for name, st in sets.items():
        folder = OUT / name
        (folder / "individual").mkdir(parents=True, exist_ok=True)
        rows = []
        for pid, (part, q) in st["parts"].items():
            doc = new_doc()
            cut = draw_part(doc.modelspace(), part, label="%s  qty %d  %s  1:1 mm" % (pid, q, st["desc"]), include_hold=False)
            fn = folder / "individual" / ("%s_%s.dxf" % (pid, safe(part["name"])))
            doc.saveas(fn)
            x0, y0, x1, y1 = bbox(part["outline"])
            rows.append({"part": pid, "name": part["name"], "qty": q, "material": st["desc"], "size_mm": "%.2f x %.2f" % (x1 - x0, y1 - y0),
                         "net_area_mm2": round(area(part), 1), "cut_length_mm": round(cut, 1), "file": "individual/" + fn.name})
        sheet_of = nest(st["parts"], folder / "nested", "ENR206 R3.2 " + st["desc"])
        for r in rows:
            r["nest_sheets"] = " ".join(map(str, sheet_of.get(r["part"], []))) or "-"
        with open(folder / "CUTTING_LIST.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        lists[name] = {"parts": len(rows), "pieces": sum(r["qty"] for r in rows), "sheets": len({s for v in sheet_of.values() for s in v}),
                       "area_m2": round(sum(r["net_area_mm2"] * r["qty"] for r in rows) / 1e6, 3),
                       "cut_m": round(sum(r["cut_length_mm"] * r["qty"] for r in rows) / 1000, 2)}
        if "/" not in name:
            coupon(folder / ("00_KERF_FIT_COUPON_%s.dxf" % name), st["desc"])
    # HOLD parts and HOLD features
    for pid, part in sheets.items():
        if part["status"] == "HOLD":
            doc = new_doc()
            draw_part(doc.modelspace(), part, label="%s HOLD - do not cut yet" % pid)
            doc.saveas(HOLD / ("%s_%s_HOLD.dxf" % (pid, safe(part["name"]))))
        elif any(h["layer"] == "HOLD_DO_NOT_CUT" for h in part["holes"]):
            doc = new_doc()
            x0, y0, _, _ = bbox(part["outline"])
            doc.modelspace().add_lwpolyline([(p[0] - x0, p[1] - y0) for p in part["outline"]], close=True, dxfattribs={"layer": "LABEL_DO_NOT_CUT"})
            for h in part["holes"]:
                if h["layer"] == "HOLD_DO_NOT_CUT":
                    doc.modelspace().add_circle((h["c"][0] - x0, h["c"][1] - y0), h["d"] / 2, dxfattribs={"layer": "HOLD_DO_NOT_CUT"})
            doc.saveas(HOLD / ("%s_HOLD_features_overlay.dxf" % pid))
    # re-open check
    report = []
    for fn in sorted(OUT.rglob("individual/*.dxf")):
        d = ezdxf.readfile(fn)
        msp = d.modelspace()
        cut = [e for e in msp if e.dxf.layer == "CUT"]
        open_polys = [e for e in cut if e.dxftype() == "LWPOLYLINE" and not e.closed]
        pts = [p[:2] for e in cut if e.dxftype() == "LWPOLYLINE" for p in e.get_points()]
        x0, y0, x1, y1 = bbox(pts)
        pid = fn.name.split("_")[0]
        ex0, ey0, ex1, ey1 = bbox(sheets[pid]["outline"])
        hold_n = sum(1 for e in msp if e.dxf.layer == "HOLD_DO_NOT_CUT")
        ok = abs((x1 - x0) - (ex1 - ex0)) < 1e-6 and abs((y1 - y0) - (ey1 - ey0)) < 1e-6 and not open_polys and d.header["$INSUNITS"] == 4 and hold_n == 0
        report.append("%-5s %-6s %-30s cut=%2d size %.2f x %.2f mm  %s" % (pid, "OK" if ok else "CHECK", fn.parent.parent.relative_to(OUT), len(cut), x1 - x0, y1 - y0, fn.name))
    report += ["", "NESTS (re-opened): units mm, CUT outlines closed, nothing on a HOLD layer, every cut inside the 400 x 297 used area,",
               "outer outlines (cut contours not inside another contour) do not overlap, one label per outline; then every part's",
               "pieces summed over all nests of the set = its qty in CUTTING_LIST.csv"]
    for name in sets:
        rows = list(csv.DictReader(open(OUT / name / "CUTTING_LIST.csv", encoding="utf-8")))
        want = {r["part"]: int(r["qty"]) for r in rows}          # counted down by every nest that holds the part
        for fn in sorted((OUT / name / "nested").glob("NEST_*.dxf")):
            report.append(nest_check(fn, name, want))
        left = {k: v for k, v in want.items() if v != 0}
        report.append("%-6s %-30s %-24s %s" % ("OK" if not left else "CHECK", name, "pieces vs CUTTING_LIST",
                                               "all %d parts, %d pieces nested" % (len(rows), sum(int(r["qty"]) for r in rows)) if not left
                                               else "mismatch (+ = missing, - = extra): %s" % left))
    (OUT / "DXF_REOPEN_CHECK.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    (OUT / "laser_summary.json").write_text(json.dumps(lists, indent=1), encoding="utf-8")
    print("\n".join(report[-6:]))
    print(json.dumps(lists, indent=1))
    print("re-open checks: %d CHECK lines (0 = all parts and nests OK)" % sum(1 for r in report if "CHECK" in r.split()[:2]))


if __name__ == "__main__":
    main()
