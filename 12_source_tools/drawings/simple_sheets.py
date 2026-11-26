"""Simple part drawings (A3): big views, plain dimensions, a short 'how to make it' box.
R3.2: the views (front / top / side + a 3D view) are hidden-line projections computed straight from
design/tunnel_spec.json by spec_hlr.py - no Fusion meshes are needed. Dimensions come from the spec; every
dimension label carries "mm"."""
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

import spec_hlr
from sheetlib import Sheet, fmt, mm, INK, GREY, HOLDC

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT.parent
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
SCALES = [5, 2, 1, 0.5, 0.25, 0.2]
AREA = (16.0, 66.0, 280.0, 214.0)      # x, y, w, h for the views
BLUE = "#1d4f91"
ENGR = "#2a7a3a"


def scale_label(s):
    return "%g:1" % s if s >= 1 else "1:%g" % (1 / s)


def views_for(part):
    if part["kind"] == "sheet":
        return {"FRONT": ((1, 0, 0), (0, 1, 0)), "TOP": ((1, 0, 0), (0, 0, -1)), "RIGHT": ((0, 0, -1), (0, 1, 0))}
    return {"FRONT": ((1, 0, 0), (0, 0, 1)), "TOP": ((1, 0, 0), (0, 1, 0)), "RIGHT": ((0, 1, 0), (0, 0, 1))}


def iso_frame(part):
    """(right, up) of the 3D view: solids from front-right-above (Z up); sheets face-on, tilted to show the edges."""
    if part["kind"] == "sheet":
        toward, hint = np.array([0.45, 0.35, 1.0]), np.array([0, 1.0, 0])
    else:
        toward, hint = np.array([1.0, -1.0, 0.9]), np.array([0, 0, 1.0])
    toward = toward / np.linalg.norm(toward)
    right = np.cross(hint, toward)
    right /= np.linalg.norm(right)
    return right, np.cross(toward, right)


def dxf_name(part):
    return "%s_%s.dxf" % (part["id"], "".join(c if c.isalnum() else "_" for c in part["name"]).strip("_").replace("__", "_"))


def hole_groups(part):
    g = defaultdict(list)
    for h in part["holes"]:
        if h["type"] == "circle":
            g[("c", round(h["d"], 2), h["layer"])].append(h)
        else:
            xs = [p[0] for p in h["pts"]]
            ys = [p[1] for p in h["pts"]]
            g[("r", round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), h["layer"])].append(h)
    return g


def released_print_files(pid):
    d = PKG / "03_3D_Printing" / "Released"
    return sorted(d.glob("%s_*" % pid)) if d.exists() else []


def draw(pdf, pid, sheet_no, total, png_dir=None):
    part = SPEC["parts"][pid]
    qty = SPEC["qty"].get(pid, 0)
    vd = views_for(part)
    hl = {k: spec_hlr.view(part, *v) for k, v in vd.items()}
    size = {k: hl[k][2][1] - hl[k][2][0] for k in hl}
    wF, hF = size["FRONT"]
    hT, wR = size["TOP"][1], size["RIGHT"][0]
    gx, gy = 40.0, 34.0
    ax0, ay0, AW, AH = AREA
    s = SCALES[-1]
    for c in SCALES:
        if c * (wF + wR) + gx + 40 <= AW and c * (hF + hT) + gy + 40 <= AH:
            s = c
            break
    x0 = ax0 + 26 + (AW - 40 - (s * (wF + wR) + gx)) / 2
    y0 = ay0 + 22 + (AH - 40 - (s * (hF + hT) + gy)) / 2
    org = {"FRONT": (x0, y0), "TOP": (x0, y0 + s * hF + gy), "RIGHT": (x0 + s * wF + gx, y0)}
    sh = Sheet()
    sh.frame()
    taken = []                      # paper boxes of the callout texts placed so far

    def callout(p, q, lab, h=2.6, color=INK, ha="left"):
        """Leader whose text box does not overlap an earlier callout (moved up in 5 mm steps)."""
        lines = lab.split("\n")
        w, hh = max(len(l) for l in lines) * 0.56 * h, len(lines) * h * 1.3
        for _ in range(14):
            x0 = q[0] + 7 if ha == "left" else q[0] - 7 - w
            box = (x0, q[1] - hh / 2, x0 + w, q[1] + hh / 2)
            if not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in taken):
                break
            q = (q[0], q[1] + 5)
        taken.append(box)
        sh.leader(p, q, lab, h=h, color=color, ha=ha)

    def tp(k, v):
        lo = hl[k][2][0]
        return (org[k][0] + (v[0] - lo[0]) * s, org[k][1] + (v[1] - lo[1]) * s)

    for k in hl:
        vis, hid, (lo, hi) = hl[k]
        sh.lines([[tp(k, a) for a in pl] for pl in hid], lw=0.18, color=GREY, dashed=True, z=2)
        sh.lines([[tp(k, a) for a in pl] for pl in vis], lw=0.5, color=INK, z=3)
        bl = tp(k, lo)
        name = {"FRONT": "FRONT", "TOP": "TOP", "RIGHT": "SIDE (right)"}[k]
        if k == "TOP":
            sh.text(bl[0], tp(k, hi)[1] + 4, name + " VIEW", h=3.0, weight="bold")
        else:
            sh.text(bl[0], bl[1] - (24 if k == "FRONT" else 16), name + " VIEW", h=3.0, weight="bold")
    (fl, fh) = hl["FRONT"][2]
    P = lambda x, y: tp("FRONT", (x, y))
    howto = []
    if part["kind"] == "sheet":
        xs0 = min(p[0] for p in part["outline"])
        ys0 = min(p[1] for p in part["outline"])
        ox, oy = fl[0] - xs0, fl[1] - ys0           # spec frame -> view frame offset (0 for the spec views)
        Q = lambda x, y: P(x + ox, y + oy)
        sh.dim(P(fl[0], fl[1]), P(fh[0], fl[1]), -14, value=fh[0] - fl[0], kind="h", h=3.0)
        sh.dim(P(fl[0], fl[1]), P(fl[0], fh[1]), 16, value=fh[1] - fl[1], kind="v", h=3.0)
        (tl, th) = hl["TOP"][2]
        sh.dim(tp("TOP", (th[0], tl[1])), tp("TOP", (th[0], th[1])), -8, value=part["thickness"], kind="v", h=3.0)
        sh.text(tp("TOP", (th[0], th[1]))[0] + 15, tp("TOP", (th[0], th[1]))[1] - 2.5, "thickness", h=2.4, color="#555555")
        for dd in part.get("simple_dims", []):
            sh.dim(Q(*dd["p1"]), Q(*dd["p2"]), (dd["off"] * s) if abs(dd["off"]) > 20 else dd["off"], label=dd.get("label"), kind=dd["kind"], h=2.7, color=BLUE)
        cx_mid, cy_mid = (min(p[0] for p in part["outline"]) + max(p[0] for p in part["outline"])) / 2, (min(p[1] for p in part["outline"]) + max(p[1] for p in part["outline"])) / 2
        k = 0
        for key, hs in hole_groups(part).items():
            hold = key[-1] != "CUT"
            col = HOLDC if hold else BLUE
            h0 = hs[0]
            if key[0] == "c":
                c = Q(*h0["c"])
                for h in hs:
                    sh.centre_mark(Q(*h["c"]), h["d"] / 2 * s)
                lab = "%d hole%s Ø%s mm" % (len(hs), "s" if len(hs) > 1 else "", fmt(key[1]))
                if len(hs) <= 3:
                    lab += "  at " + ", ".join("(%s, %s)" % (fmt(h["c"][0] - xs0), fmt(h["c"][1] - ys0)) for h in hs) + " mm"
                if hold:
                    lab += "  HOLD - do not cut"
                note = h0.get("note", "")
                tap = "tap" in note.lower()
                if tap:
                    it = next(i for i in SPEC["instances"] if i["part"] == pid)
                    wpt = [it["origin"][j] + it["u"][j] * h0["c"][0] + it["v"][j] * h0["c"][1] for j in range(3)]
                    lab = "Ø%s mm static-pressure TAP at (%s, %s) mm\n(= X %s mm, Z %s mm in the tunnel)  NEW in R3.2" % (
                        fmt(key[1]), fmt(h0["c"][0] - xs0), fmt(h0["c"][1] - ys0), fmt(wpt[0]), fmt(wpt[2]))
                if tap:             # R3.2 tap: callout to the free space left of the front view
                    callout((c[0] - h0["d"] / 2 * s * 0.7, c[1] + h0["d"] / 2 * s * 0.7), (P(fl[0], fh[1])[0] - 4, P(fl[0], fh[1])[1] + 12),
                            lab, h=2.6, color="#7b1fa2", ha="right")
                else:
                    q = (c[0] + 16 + (k % 2) * 8, c[1] + 11 + (k % 3) * 5)
                    callout((c[0] + h0["d"] / 2 * s * 0.7, c[1] + h0["d"] / 2 * s * 0.7), q, lab, h=2.6, color=col)
            else:
                xs = [p[0] for p in h0["pts"]]
                ys = [p[1] for p in h0["pts"]]
                cxh, cyh = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                centred = abs(cxh - cx_mid) < 0.05 and abs(cyh - cy_mid) < 0.05
                lab = "%sopening %s x %s mm%s" % ("%d x " % len(hs) if len(hs) > 1 else "", fmt(key[1]), fmt(key[2]),
                                                   ", centred" if centred else "  (centre %s, %s mm)" % (fmt(cxh - xs0), fmt(cyh - ys0)) if len(hs) == 1 else " slots")
                if "relief" in h0.get("note", ""):
                    lab = "opening %s mm sq + 4 x Ø9 mm reliefs\nat +/-52.5 mm from the centre" % h0["note"].split()[2]
                if hold:
                    lab += "  HOLD"
                c = Q(max(xs), max(ys))
                callout(c, (c[0] + 14, c[1] + 10 + (k % 3) * 5), lab, h=2.6, color=col)
            k += 1
        # engraved marks (ENGRAVE layer: marked, never cut through)
        eng = [e for e in part.get("engrave", []) if e.get("layer") == "ENGRAVE"]
        for e in eng:
            a = Q(*e["pos"])
            sh.text(a[0], a[1], e["text"], h=max(e["h"] * s * 0.85, 1.2), color=ENGR)
        flow = [e for e in eng if "FLOW" in e["text"]]
        if flow:
            e = flow[0]
            a = Q(e["pos"][0], e["pos"][1] + e["h"] * 0.4)
            left, bottom = P(fl[0], fl[1])
            if left - 4 - 7 - 27 >= 13:      # room left of the front view
                callout(a, (left - 4, a[1] - 14), "engraved \"%s\"\n(points downstream)" % e["text"], h=2.4, color=ENGR, ha="right")
            else:                            # wide plate: one line under it, between the width dimension and the view title
                sh.leader(a, (left + 3, bottom - 18.2), "engraved \"%s\" (points downstream)" % e["text"], h=2.2, color=ENGR, ha="left")
        sh.text(P(fl[0], fl[1])[0] - 2, P(fl[0], fl[1])[1] - 5.5, "(0,0)", h=2.2, ha="right", color="#555555")
        mdf = part.get("mdf_build", "MDF")
        howto = ["Material: 3 mm clear acrylic (acrylic build) / %s (MDF build)." % ("3 mm MDF" if mdf == "MDF" else mdf.lower()),
                 ("Cut file (HOLD, after measuring): 02_Laser_Cutting/HOLD_not_cut_yet/%s_%s_HOLD.dxf" % (part["id"], dxf_name(part)[len(part["id"]) + 1:-4])
                  if part["status"] == "HOLD" else
                  "Cut file: 02_Laser_Cutting/<Acrylic_3mm or %s>/individual/%s (CUT layer only). Shop: ENR206_R3.2_LASER_READY_TO_CUT.zip."
                  % ("MDF_3mm/acrylic_windows" if part.get("mdf_build", "MDF").startswith("ACRYLIC") else "MDF_3mm", dxf_name(part))),
                 "Cut the kerf coupon first. Check the size with calipers: %s x %s mm." % (fmt(fh[0] - fl[0]), fmt(fh[1] - fl[1])),
                 "Peel the film, deburr the holes. Glue acrylic with solvent cement; MDF with wood glue."]
        if eng:
            howto.append("Engrave (blue ENGRAVE layer, optional, never cut through): %s." % ", ".join('"%s"' % e["text"] for e in eng))
        if part.get("notes"):
            howto.append(part["notes"])
    else:
        sph = next((f["d"] for f in part["features"] if f["op"] == "sphere"), None)
        sh.dim(P(fl[0], fl[1]), P(fh[0], fl[1]), -14, value=sph or fh[0] - fl[0], kind="h", h=3.0)
        sh.dim(P(fl[0], fl[1]), P(fl[0], fh[1]), 16, value=sph or fh[1] - fl[1], kind="v", h=3.0)
        (tl, th) = hl["TOP"][2]
        sh.dim(tp("TOP", (tl[0], tl[1])), tp("TOP", (tl[0], th[1])), 14, value=sph or th[1] - tl[1], kind="v", h=3.0)
        done = set()
        for f in part["features"]:
            if f["op"] == "cyl" and f["mode"] == "cut" and f.get("axis") != "x":
                key = (round(f["d"], 2), round(f["h"], 2))
                c = tp("TOP", (f["c"][0], f["c"][1]))
                sh.centre_mark(c, f["d"] / 2 * s)
                if key in done:
                    continue
                done.add(key)
                n = sum(1 for g in part["features"] if g["op"] == "cyl" and g["mode"] == "cut" and g.get("axis") != "x" and (round(g["d"], 2), round(g["h"], 2)) == key)
                callout((c[0] + f["d"] / 2 * s * 0.7, c[1] + f["d"] / 2 * s * 0.7), (c[0] + 16, c[1] + 12),
                        "%s hole Ø%s mm, %s mm deep" % ("%d x" % n if n > 1 else "1", fmt(f["d"]), fmt(f["h"])), h=2.6, color=BLUE)
            if f["op"] == "box" and f["mode"] == "cut" and pid == "P10":
                a = P(f["p0"][0], f["p0"][2])
                b = P(f["p0"][0] + f["d"][0], f["p0"][2] + f["d"][2])
                sh.dim(a, (b[0], a[1]), 5, value=f["d"][0], kind="h", h=2.6, color=BLUE)
                sh.dim(a, (a[0], b[1]), 5, value=f["d"][2], kind="v", h=2.6, color=BLUE)
                sh.leader(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (P(fh[0], fh[1])[0] + 8, P(fh[0], fh[1])[1] + 6),
                          "cavity %s x %s x %s mm deep, open toward\nthe wall (3 mm walls). Its open face goes\non the wall over the Ø2 mm tap." % (
                              fmt(f["d"][0]), fmt(f["d"][2]), fmt(f["d"][1])), h=2.4, color=BLUE)
            if f["op"] == "sphere":
                c = P(f["c"][0], f["c"][2])
                sh.leader((c[0] + f["d"] / 2 * s * 0.7, c[1] + f["d"] / 2 * s * 0.7), (c[0] + 20, c[1] + 16), "ball Ø%s mm" % fmt(f["d"]), h=2.8, color=BLUE)
        pr = part.get("print") or {}
        if part["process"].startswith("FDM"):
            files = released_print_files(pid)
            if part["status"] == "HOLD":
                ftxt = "Files (HOLD placeholders): 12_Checks_and_HOLDs/HOLD_files_do_not_make_yet/print/%s*" % pid
            elif files:
                ftxt = "Files: 03_3D_Printing/Released/%s*.stl and .3mf." % pid
            else:
                ftxt = ("Files: NOT in 03_3D_Printing/Released yet - the R3.2 STL / 3MF come from the Fusion rebuild. "
                        "The shape on this sheet is the R3.2 design.")
            howto = ["3D print in %s. Orientation: %s. Layer %s mm, %s walls, infill %s, supports: %s." % (
                part["material"], pr.get("orientation", "-"), pr.get("layer", "-"), pr.get("walls", "-"), pr.get("infill", "-"), pr.get("supports", "-")),
                ftxt, "Fit: %s" % pr.get("fit", "-")]
        else:
            howto = ["%s." % part["process"]]
        side = [f for f in part["features"] if f["op"] == "cyl" and f.get("axis") == "x"]
        if side:                                                   # holes along X (cell screws, stop inserts, pulley axle)
            groups = {}
            for f in side:
                groups.setdefault((round(f["d"], 2), f.get("note", "")), []).append(f["c"])
            howto.append("Side holes (through, along X - see the side view): " + "; ".join(
                "%d x Ø%s mm at %s%s" % (len(cs), fmt(d), ", ".join("Y %s Z %s mm" % (fmt(c[0]), fmt(c[1])) for c in cs), " (%s)" % nt if nt else "")
                for (d, nt), cs in groups.items()) + " - part frame.")
        if part.get("notes"):
            howto.append(part["notes"])
    if part["status"] == "HOLD":
        howto.insert(0, "HOLD: depends on an owned part that is not measured yet. Do not make it yet.")
    # 3D view: a hidden-line isometric of the same spec geometry (visible edges only)
    r3, u3 = iso_frame(part)
    V3, _, (lo3, hi3) = spec_hlr.view(part, r3, u3)
    bw, bh = 100, 66
    k3 = min(bw / max(hi3[0] - lo3[0], 1e-6), bh / max(hi3[1] - lo3[1], 1e-6))
    ox3 = 305 + (bw - (hi3[0] - lo3[0]) * k3) / 2
    oy3 = 206 + (bh - (hi3[1] - lo3[1]) * k3) / 2
    sh.lines([[(ox3 + (p[0] - lo3[0]) * k3, oy3 + (p[1] - lo3[1]) * k3) for p in pl] for pl in V3], lw=0.3, color=INK)
    sh.text(303, 200, "3D VIEW (from tunnel_spec, not to scale)", h=2.4, weight="bold")
    # how-to box
    sh.text(303, 190, "HOW TO MAKE IT", h=3.0, weight="bold")
    y = 184
    for n in howto[:8]:
        col = HOLDC if n.startswith("HOLD") else INK
        words, line = [], ""
        for wd in n.replace("/", "/ ").split():        # paths may break after a slash
            while len(wd) > 50:
                words.append(wd[:50])
                wd = wd[50:]
            words.append(wd)
        for wd in words:
            if len(line) + len(wd) + 1 > 52:
                sh.text(303, y, line, h=2.45, color=col)
                y -= 4.1
                line = wd
            else:
                line = (line + wd) if line.endswith("/") else (line + " " + wd).strip()
        if line:
            sh.text(303, y, line, h=2.45, color=col)
            y -= 4.1
        y -= 1.6
        if y < 64:
            break
    sh.text(16, 21, "All dimensions in mm. Sizes are measured from the corner marked (0,0). Hidden edges dashed.", h=2.3, color="#555555")
    sh.text(16, 16.5, "Views computed from design/tunnel_spec.json (R3.2); scale shown in the title block.", h=2.3, color="#555555")
    st = {"REVIEW": "MAKE (after the fit check)", "HOLD": "HOLD - not released", "REFERENCE": "BUY / OWNED - reference only"}.get(part["status"], part["status"])
    mat = "%s - t %s mm" % (part["material"], fmt(part["thickness"])) if part["kind"] == "sheet" else part["material"]
    sh.title_block({"title": part["name"], "id": pid, "material": mat, "qty": "%d per tunnel  -  %s" % (qty, part.get("process", "")),
                    "status": st, "scale": scale_label(s), "sheet": "%d / %d" % (sheet_no, total)})
    sh.save(pdf, png_dir / ("%02d_%s.png" % (sheet_no, pid)) if png_dir else None)
