"""ENR206 wind tunnel R3.2 - 3 Test and Calibration Manual (A4 landscape, same family as docstyle.py).

One test per page: a picture, a few numbered actions, the PASS limit in a green box, a red warning only where
something can break or give wrong data. T1-T6 here = bench tests B1-B6 of 99_Source_Files/Calibration_and_Data/Calibration_and_Uncertainty.md.

Sources: 99_Source_Files/Calibration_and_Data (Calibration_and_Uncertainty, Build_Roadmap_1.5_weeks, airspeed_pair, measurement_chain,
Design_Checks, README), 05_Firmware_and_Logger/README.md + the firmware header, the retired Build Guide (sections 6.x, bring-up C)
and Part E of the old assembly manual.

    python make_test_manual.py --render   (pictures -> build/test_img/, ~2 min; uses the step_images.py helpers, read only)
    python make_test_manual.py            -> 01_START_HERE/ENR206_R3.2_3_Test_and_Calibration_Manual.pdf  (TEST_MANUAL_OUT overrides)
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import Paragraph, Table, TableStyle

import docstyle as ds
from docstyle import PW, PH, NAVY, ORANGE, ORANGE_D, INK, GREY, RED, GREEN, PALE, PALE_B, PALE_R, PALE_G, WHITE, LINE

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
PKG = SRC.parent
TIMG = SRC / "build" / "test_img"
TIMG.mkdir(parents=True, exist_ok=True)
MIMG = SRC / "build" / "manual_img"
AIMG = SRC / "build" / "test_img" / "asm"
OUT = Path(os.environ.get("TEST_MANUAL_OUT", PKG / "01_START_HERE" / "ENR206_R3.2_3_Test_and_Calibration_Manual.pdf"))
CHAIN = json.loads((PKG / "99_Source_Files/Calibration_and_Data" / "measurement_chain.json").read_text(encoding="utf-8"))
def ev_file(rel):
    """an image kept in 99_Source_Files/evidence_images.zip, unpacked to the build cache (matched below the top folder)."""
    import zipfile
    out = SRC / "build" / "ev_cache" / Path(rel).name
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        key = rel.split("/", 1)[1]
        with zipfile.ZipFile(SRC / "evidence_images.zip") as z:
            name = next(n for n in z.namelist() if n.split("/", 1)[-1] == key)
            out.write_bytes(z.read(name))
    return out


WOKWI_PLOT = ev_file("06_Simulations/3_Wokwi_firmware/drag_steps_plot.png")
DATE = "11 Nov 2026"

F, FB, FK, FM = "Body", "Bold", "Black", "Mono"
registerFontFamily("Body", normal="Body", bold="Bold", italic="Body", boldItalic="Bold")
TEAL = colors.HexColor("#0f6e78")                        # bench-test band
RUNB = colors.HexColor("#5a3d8c")                        # test-run band
AMBER = colors.HexColor("#8a5a00")
TOP = PH - 27.5 * mm
BOT = 12 * mm


# =============================================================================================== pictures (--render)
def render_pictures():
    import time
    import step_images as si
    from annot import RED as ARED, NAVY as ANAVY, BLUE as ABLUE
    from raster import Obj
    from scene import cyl_obj, rod_obj, box_obj
    import scene as sc
    si.OUT = TIMG
    S, XM, ZC = si.S, si.XM, si.ZC
    L = 19                                                    # label size (px in the final image)

    def done(name, im):
        si.save(name, si.finish(im))
        print("render", name, flush=True)

    # ---------------------------------------------------------------- the whole tunnel, ready to run (cover / T4)
    t = time.time()
    o = si.O(si.EVERYTHING)
    im, cam, a = si.R(o, view=si.V_MAIN, size=(1200, 760))
    a.flow((-60, -20, 120), (1, 0, 0), 120, "AIR IN")
    a.flow((640, -20, 120), (1, 0, 0), 100, "AIR OUT")
    a.label((XM, -6, 126), "model on the sting\n(cube P04)", (-40, -200), "print", L)
    a.label(si.centre(["M29 Balance box cover"]), "sealed balance box: load cell,\nHX711, BMP280 U10", (-60, 160), "part", L)
    a.label((49, 85, 120), "pod P10 with BMP280 U5\n(+Y side, behind)", (-110, -130), "part", L)
    a.label(si.centre(["R01 Fan P12 Pro"]), "fan, duty 0-100 %", (20, -170), "buy", L)
    done("t_tunnel", im)
    print("  %.1f s" % (time.time() - t))

    # ---------------------------------------------------------------- numbered points: before every run / tissue test
    def points(name, pts, view=si.V_MAIN):
        im, cam, a = si.R(si.O(si.EVERYTHING), view=view, size=(1250, 800))
        for k, (p, off) in enumerate(pts):
            a.ring(p, 20, ARED, 5)
            q = cam.p(p) / cam.ss + np.array(off, float) * 0.8
            a.d.line([tuple(cam.p(p)), tuple(q * cam.ss)], fill=ARED, width=3 * cam.ss)
            a.num(tuple(q), k + 1, color=ARED, r=22)
        done(name, im)

    zl = 155.0                                                # wall top = lid underside
    points("t_prerun", [((XM - 30, -38, zl + 1.5), (-60, -110)),                       # 1 lid seam
                        ((390.0, -20, zl + 2), (60, -120)),                            # 2 lid end gap
                        ((XM, 0, 158.5), (40, -150)),                                  # 3 P12 plug
                        (si.centre(["M29 Balance box cover"]) + [0, 0, 1.5], (-140, 90)),  # 4 M29 cover
                        ((283.16, 0, 53.3), (-150, 40)),                               # 5 S2 hex-key hole
                        ((XM, -10, 60), (100, 150)),                                   # 6 stops (inside the box)
                        ((49, 85, 106), (-120, -60))])                                 # 7 pod P10 (+Y, behind)
    st = si.ST
    points("t_leak", [((-3, -88, 150), (-70, -90)),                                    # 1 inlet flange
                      ((st["J1"], -88, 160), (-40, -120)),                              # 2 J1
                      ((st["J2"], -53, 150), (-30, -130)),                              # 3 J2
                      ((st["J3"], -53, 150), (20, -150)),                               # 4 J3
                      ((st["J4"], -73, 160), (40, -110)),                               # 5 J4
                      ((XM + 30, -38, zl + 1.5), (60, -170)),                           # 6 lid seams + end gaps
                      ((274.66, -18, 163), (-120, -150)),                               # 7 probe ports
                      (si.centre(["M29 Balance box cover"]) + [0, -18, -10], (-150, 80)),   # 8 box seams
                      ((49, 85, 134), (-60, -110))])                                    # 9 pod P10 rim (+Y)

    # ---------------------------------------------------------------- the airspeed pair, see-through from +Y
    t = time.time()
    duct = si.X(si.DUCT + si.LID + si.SAD1 + si.SAD23 + ["R01 Fan P12 Pro"] + si.STRAWS + si.LIDBLK)
    for o_ in duct:
        o_.alpha, o_.fit = 0.26, False
    base = si.G(si.BASE + si.SPLICE)
    hot = si.O(["P10 BMP280 tap pod", "R14 BMP280 module", "M28 Balance box side +Y", "M30 Box end plate S2 side", "M30 Box end plate S3 side",
                "M28 Balance box side -Y (moved)", "M29 Balance box cover",
                "R14 BMP280 #2 (U10, 0x77) in the balance box", "M24 Sting", "P04 Model A cube (installed)", "P12 Anemometer port plug"])
    for o_ in hot:
        if o_.name.startswith(("M28", "M30", "M29")):
            o_.alpha = 0.3
        if o_.name.startswith("P10"):
            o_.alpha = 0.55
    for o_ in hot:
        o_.fit = False
    im, cam, a = si.R(base + duct + hot, view=(-0.45, 1.0, 0.55), size=(1100, 800), margin=0.04,
                      fit_pts=np.array([[-5, -90, 0], [395, 95, 0], [-5, 95, 175], [395, -90, 175], [-5, -90, 175], [395, 95, 175]]))
    a.label((49, 79, 120), "U5 (0x76) in the sealed pod P10:\nsettling-chamber static\n(Ø2 mm tap at X 57 mm)", (-30, -170), "buy", L)
    a.label((343, 33, 58), "U10 (0x77) in the sealed balance box:\ntest-section static via the\nØ8 mm sting hole", (130, 130), "buy", L)
    a.label((XM, 0, 158.5), "P12 plug:\nfinger test", (40, -120), "print", L)
    a.tag((550, 36), "dp = p(U5) - p(U10) = DP_K x q,  DP_K = 1.05", "blue", 20)
    done("t_pair", im)
    print("  %.1f s" % (time.time() - t))

    # ---------------------------------------------------------------- the balance (T1)
    box = si.X(si.BOX + si.SAD23 + ["M13 Test floor"])
    for o_ in box:
        o_.alpha = 0.18
    g = si.G(["M02 Base segment B"])
    bal = si.O(si.BAL + ["M24 Sting", "P04 Model A cube (installed)"])
    c = si.SP["cell"]
    zst = c["z_stop"]
    paper = [box_obj((XM - 11.5 - 0.15 - 4, -6, zst - 10), (0.15, 12, 20), (0.98, 0.98, 0.98), fit=False),
             box_obj((XM + 11.5 + 4, -6, zst - 10), (0.15, 12, 20), (0.98, 0.98, 0.98), fit=False)]
    im, cam, a = si.R(g + box + bal + paper, view=(-0.55, -1.0, 0.55), size=(1000, 860), margin=0.02,
                      fit_pts=np.array([[XM - 40, -75, 0], [XM + 40, 20, 128], [XM - 40, 20, 128], [XM + 40, -75, 0]]))
    a.label((XM, -40, c["z_axis"] + 6), "1 kg load cell -> HX711\n(hx_raw, 10 Hz)", (-200, 60), "buy", L)
    a.label((XM - 16, -6, zst + 10), "paper strip (80 gsm = 0.1 mm)\nslides at BOTH stops", (-200, -150), "note", L)
    a.label((XM, 0, 100), "sting Ø2 mm: 3 mm clear\nin the Ø8 mm floor hole", (190, -60), "warn", L)
    a.label((XM, 6, 120), "cube P04", (150, -40), "print", L)
    done("t_balance", im)

    # ---------------------------------------------------------------- overload stops close-up (instrument checks)
    names = ["P13 Overload-stop frame", "P08 Sting clamp", "R03 Load cell", "M24 Sting"]
    o = si.O(names)
    sc1 = sc.screw((XM - 21.5 - 0.6 - 3, 0, zst), (1, 0, 0), 3.0, 12.0, head="socket", fit=False)
    sc2 = sc.screw((XM + 21.5 + 0.6 + 3, 0, zst), (-1, 0, 0), 3.0, 12.0, head="socket", fit=False)
    im, cam, a = si.R(o + [sc1, sc2] + paper + si.G(["M02 Base segment B"]), view=(-0.25, -1.0, 0.35), size=(700, 520),
                      fit_pts=np.array([[XM - 45, -20, 0], [XM + 45, 20, 95], [XM - 45, 20, 95], [XM + 45, -20, 0]]))
    a.arrow((XM, -8, 108), (XM + 25, -8, 108), ABLUE, 9, 22)
    a.arrow((XM, -8, 108), (XM - 25, -8, 108), ABLUE, 9, 22)
    done("t_stops", im)

    # ---------------------------------------------------------------- force calibration (T2), after step_images.c11
    g = si.G(si.TS + ["M12 contraction outlet", "M12 diffuser inlet"] + si.LIDBLK + ["M24 Sting", "P08 Sting clamp"], fit=False)
    for o_ in g:
        if o_.alpha < 1:
            o_.alpha = 0.3
    cube = S.obj("P04 Model A cube (installed)")
    xp = si.SP["cell"]["pulley_x"]
    p14m = sc.part_mesh("P14")
    p14 = Obj(sc.to_world(p14m[0], (xp, 0, 155.0), (0, 1, 0), (-1, 0, 0)), p14m[1], sc.PRINT)
    p15m = sc.part_mesh("P15")
    p15 = Obj(sc.to_world(p15m[0], (xp, -2.5, 110.0), (0, 0, 1), (1, 0, 0)), p15m[1], sc.PRINT)
    thread = rod_obj((XM + 6, 0, ZC), (xp, 0, ZC), 0.6, (0.1, 0.1, 0.1))
    thread2 = rod_obj((xp + 10, 0, 110), (xp + 10, 0, 92), 0.6, (0.1, 0.1, 0.1))
    mass = cyl_obj((xp + 10, 0, 86), (0, 0, 1), 8, 6, (0.75, 0.6, 0.2))
    axle = rod_obj((xp, -9, 110), (xp, 9, 110), 2.0)
    im, cam, a = si.R(g + [cube, p14, p15, thread, thread2, mass, axle], view=(-0.35, -1.0, 0.55), size=(1050, 800),
                      fit_pts=np.array([[290, -60, 80], [380, 60, 175], [290, 60, 175], [380, -60, 80]]))
    a.label((xp, 0, 158), "P14 across the wall tops at X ~355 mm,\nlips inside the walls (lid OFF)", (-90, -90), "print", L)
    a.label((xp, -2.5, 110), "P15 pulley on a 20 mm\npiece of Ø2 mm rod", (150, -40), "print", L)
    a.label((xp + 10, 0, 86), "0.1-5 g on a light hook\n(under ~20 mm tall)", (140, 60), "buy", L)
    a.label((XM, -6, ZC), "thread tied to the model centre,\nleaves it level along +X", (-110, 120), "note", L)
    a.dim((xp + 16, 0, 85), (xp + 16, 0, 110), "axle 25 mm\nabove the floor", off3=(14, 0, 0), size=17)
    done("t_cal", im)

    # ---------------------------------------------------------------- ambient NTC (T5)
    g = si.G(si.TS + si.LID + si.LIDBLK + ["P12 Anemometer port plug", "P06 Collar heated probe"], fit=True)
    for o_ in g:
        if o_.alpha < 1:
            o_.alpha = 0.3
    p = si.O(["P06 Collar ambient NTC", "R17 NTC probe"])
    im, cam, a = si.R(g + p, view=(0.45, -1.0, 0.75), size=(1050, 760))
    tip = np.array([274.66, -18.0, 133.0])
    a.label(tip, "NTC bead, 22 mm below the lid\n(ambient port, upstream)", (-170, 60), "buy", L)
    a.label(si.centre(["P06 Collar ambient NTC"]), "P06 collar, sealed with Blu-Tack", (-90, -120), "print", L)
    a.label(si.centre(["P06 Collar heated probe"]), "heated-probe port: HOLD, taped", (140, -90), "note", L)
    a.dim((262, -18, 133), (262, -18, 155), "22 mm", off3=(0, -8, 0), size=17)
    a.flow((352, -42, 98), (1, 0, 0), 100)
    done("t_ntc", im)

    # ---------------------------------------------------------------- the three run set-ups (R1)
    for nm, extra, lab in (("t_run_sting", [], "sting alone:\n34 mm in the flow"), ("t_run_cube", ["P04 Model A cube (installed)"], "cube 12 mm:\n29 mm of sting in the flow"),
                           ("t_run_sphere", ["SPHERE"], "sphere Ø13.54 mm:\n29 mm of sting in the flow")):
        g = si.G(["M13 Test floor", "M14 Test side -Y", "M14 Test side +Y (window)", "M12 test inlet", "M12 test outlet"], fit=False)
        for o_ in g:
            o_.alpha = 0.25
        objs = si.O(["M24 Sting"])
        if extra == ["SPHERE"]:
            V, Fc = sc.part_mesh("P05")
            V = np.asarray(V, float)
            ctr = (V.min(0) + V.max(0)) / 2
            objs.append(Obj(V - ctr + [XM, 0, 114 + 6.77], Fc, sc.PRINT))
        else:
            objs += si.O(extra)
        im, cam, a = si.R(g + objs, view=(-0.4, -1.0, 0.3), size=(430, 470), margin=0.02,
                          fit_pts=np.array([[XM - 28, -30, 82], [XM + 28, 30, 135], [XM - 28, 30, 135], [XM + 28, -30, 82]]))
        top = 119.0 if not extra else 114.0
        a.dim((XM + 12, 0, 85), (XM + 12, 0, top), "%d mm\nin the flow" % round(top - 85), off3=(8, 0, 0), size=30)
        done(nm, im)


def charts():
    """model curves from 99_Source_Files/Calibration_and_Data/measurement_chain.json (no measured data)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    steps = CHAIN["steps"]
    duty = [s["duty_pct"] for s in steps]
    rpm = [s["rpm"] for s in steps]
    ima = [s["ina219"]["I_mA"] for s in steps]
    fig, ax = plt.subplots(figsize=(7.6, 5.0), dpi=200)
    ax.plot([6] + duty[1:], [625] + rpm[1:], "o-", color="#18345c", lw=2.2, ms=5, label="rpm (model)")
    ax.bar([6], [690 - 560], bottom=560, width=4, color="#16823c", alpha=0.35)
    ax.bar([100], [3300 - 2700], bottom=2700, width=4, color="#16823c", alpha=0.35, label="PASS window")
    ax.annotate("6 %: 560-690 rpm", (6, 690), (10, 1250), fontsize=10, color="#16823c", arrowprops=dict(arrowstyle="-", color="#16823c"))
    ax.annotate("100 %: 2700-3300 rpm", (98, 2700), (52, 3330), fontsize=10, color="#16823c", arrowprops=dict(arrowstyle="-", color="#16823c"))
    ax.set_xlabel("duty (%)", fontsize=11)
    ax.set_ylabel("fan speed (rpm)", fontsize=11, color="#18345c")
    ax.set_xlim(0, 104)
    ax.set_ylim(0, 3500)
    ax.grid(alpha=0.3)
    ax2 = ax.twinx()
    ax2.plot(duty, ima, "s--", color="#e2700c", lw=1.8, ms=4, label="fan current (model)")
    ax2.axhline(330, color="#c62828", lw=1.2, ls=":")
    ax2.text(3, 336, "330 mA = fan rating (limit)", color="#c62828", fontsize=9)
    ax2.set_ylabel("fan current fan_mA (mA)", fontsize=11, color="#e2700c")
    ax2.set_ylim(0, 380)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="center right", bbox_to_anchor=(1.0, 0.42), fontsize=9, frameon=True, framealpha=0.9)
    ax.set_title("T3 sweep: what the model expects (no measured data yet)", fontsize=11)
    fig.tight_layout()
    fig.savefig(TIMG / "t3_model.png")
    plt.close(fig)
    print("chart t3_model")


# =============================================================================================== PDF helpers
def st(size, bold=False, color=INK, lead=1.25, font=None, **kw):
    return ParagraphStyle("t%g%s" % (size, bold), fontName=font or (FB if bold else F), fontSize=size, leading=size * lead,
                          textColor=color, **kw)


def paras(items, w, sz, numbered=False, color=INK, bullet=True, start=1):
    gap = sz * 0.4
    out, tot = [], 0
    for k, t in enumerate(items):
        if numbered:
            t = '<para leftIndent="%g" firstLineIndent="-%g"><b>%d</b>&nbsp;&nbsp;%s</para>' % (sz * 1.35, sz * 1.35, k + start, t)
        elif bullet:
            t = '<para leftIndent="%g" firstLineIndent="-%g">&bull;&nbsp;%s</para>' % (sz * 0.95, sz * 0.95, t)
        p = Paragraph(t, st(sz, color=color))
        _, h = p.wrap(w, 2000)
        out.append((p, h))
        tot += h + gap
    return out, tot - (gap if out else 0)


def draw_paras(c, built, x, y_top, sz):
    y = y_top
    for p, h in built:
        y -= h
        p.drawOn(c, x, y)
        y -= sz * 0.4
    return y


def image_fit(c, path, x, y, w, h, align="c", valign="m"):
    im = Image.open(path)
    iw, ih = im.size
    s = min(w / iw, h / ih)
    dw, dh = iw * s, ih * s
    dx = {"c": x + (w - dw) / 2, "l": x, "r": x + w - dw}[align]
    dy = {"m": y + (h - dh) / 2, "t": y + h - dh, "b": y}[valign]
    c.drawImage(str(path), dx, dy, dw, dh, mask="auto")
    return dx, dy, dw, dh


def icon(c, kind, x, y, r=3.0 * mm):
    if kind == "do":
        c.setFillColor(NAVY)
        c.circle(x, y, r, stroke=0, fill=1)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.5)
        c.line(x - r * 0.45, y, x + r * 0.45, y)
        c.line(x + r * 0.1, y + r * 0.35, x + r * 0.45, y)
        c.line(x + r * 0.1, y - r * 0.35, x + r * 0.45, y)
    elif kind == "warn":
        c.setFillColor(RED)
        p = c.beginPath()
        p.moveTo(x, y + r)
        p.lineTo(x + r * 1.1, y - r * 0.85)
        p.lineTo(x - r * 1.1, y - r * 0.85)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, r * 1.25)
        c.drawCentredString(x, y - r * 0.62, "!")
    elif kind == "pass":
        c.setFillColor(GREEN)
        c.circle(x, y, r, stroke=0, fill=1)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.7)
        c.line(x - r * 0.5, y, x - r * 0.1, y - r * 0.42)
        c.line(x - r * 0.1, y - r * 0.42, x + r * 0.55, y + r * 0.45)
    elif kind in ("fail", "setup", "note"):
        c.setFillColor({"fail": colors.HexColor("#d79a19"), "setup": TEAL, "note": GREY}[kind])
        c.circle(x, y, r, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, r * 1.3)
        c.drawCentredString(x, y - r * 0.45, {"fail": "?", "setup": "i", "note": "i"}[kind])


def table(c, rows, widths, x, y_top, fs=8.4, head=NAVY, zebra=True, bold_col=None):
    data = []
    for r, row in enumerate(rows):
        data.append([Paragraph(str(v), st(fs, bold=(r == 0 or k == bold_col), color=WHITE if r == 0 else INK)) for k, v in enumerate(row)])
    t = Table(data, colWidths=widths)
    sty = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9ced6")),
           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 1.8),
           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2), ("BACKGROUND", (0, 0), (-1, 0), head)]
    if zebra:
        for r in range(2, len(rows), 2):
            sty.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#f3f5f8")))
    t.setStyle(TableStyle(sty))
    _, h = t.wrap(sum(widths), PH)
    t.drawOn(c, x, y_top - h)
    return h


def table_h(rows, widths, fs):
    data = [[Paragraph(str(v), st(fs, bold=(r == 0))) for v in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths)
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 1.8),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2)]))
    return t.wrap(sum(widths), PH)[1]


def head(c, text, x, y, color=NAVY, size=11.5):
    c.setFillColor(color)
    c.setFont(FK, size)
    c.drawString(x, y, text)


class TDoc(ds.Doc):
    def footer(self):
        c = self.c
        c.setFont("Body", 7.5)
        c.setFillColor(GREY)
        c.drawString(12 * mm, 7 * mm, "ENR206 Wind Tunnel R3.2  -  3 Test and Calibration Manual  -  all sizes in mm  -  model numbers are "
                                      "predictions until you measure them  -  %s" % DATE)
        c.drawRightString(PW - 12 * mm, 7 * mm, "page %d" % self.n)

    def blank(self, bookmark):
        self._close()
        self.n += 1
        self.open = True
        key = "p%d" % self.n
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(bookmark, key, level=0)
        return self.c


# --------------------------------------------------------------------------------------------- the standard test page
def blocks_height(blocks, w, sz):
    """right-column blocks: (kind, items). Returns [(kind, built, h, pad)], total."""
    out, tot = [], 0
    for kind, items in blocks:
        if not items:
            continue
        pad = 0 if kind == "do" else 3 * mm
        built, h = paras(items, w - 2 * pad, sz, numbered=(kind == "do"), bullet=(kind != "setup"))
        hh = h + (9.5 * mm if kind == "do" else 13.5 * mm)
        out.append((kind, built, hh, pad))
        tot += hh + 3 * mm
    return out, tot


TITLES = {"setup": ("SET UP", TEAL, PALE_B), "do": ("DO THIS", NAVY, None), "pass": ("PASS", GREEN, PALE_G),
          "warn": ("WATCH OUT", RED, PALE_R), "fail": ("IF IT FAILS", AMBER, PALE), "note": ("GOOD TO KNOW", GREY, colors.HexColor("#f3f4f6"))}


def right_column(c, blocks, x, w, y_top=TOP, y_bot=BOT, sizes=(10, 9.6, 9.2, 8.8, 8.4, 8.0, 7.6)):
    for sz in sizes:
        built, tot = blocks_height(blocks, w, sz)
        if tot <= y_top - y_bot + 3 * mm or sz == sizes[-1]:
            break
    y = y_top
    for kind, bl, hh, pad in built:
        title, col, fill = TITLES[kind]
        if fill is not None:
            c.setFillColor(fill)
            if kind in ("pass", "warn"):
                c.setStrokeColor(col)
                c.setLineWidth(1.3)
                c.roundRect(x, y - hh, w, hh, 2.5 * mm, stroke=1, fill=1)
            else:
                c.roundRect(x, y - hh, w, hh, 2.5 * mm, stroke=0, fill=1)
        boxed = fill is not None
        icon(c, kind, x + pad + 3 * mm, y - 4.6 * mm - (1.5 * mm if boxed else 0))
        c.setFillColor(col)
        c.setFont(FK, 10)
        c.drawString(x + pad + 8 * mm, y - 6 * mm - (1.5 * mm if boxed else 0), title)
        draw_paras(c, bl, x + pad, y - (11 * mm if boxed else 9.5 * mm), sz)
        y -= hh + 3 * mm
    return y


def test_page(d, big, title, sub, img=None, blocks=(), band=TEAL, lw=150 * mm, under=None, img_valign="t", caption=None, below=()):
    """picture left (lw wide), text blocks right; under(c, x, y_top, w) draws below the picture and returns its height
    (called once with c=None to measure); `below` = text blocks placed in the gap under the picture."""
    c = d.page(title, sub, band=band, big=big, bookmark="%s  %s" % (big, title))
    x0 = 10 * mm
    uh = under(None, x0, 0, lw) if under else 0
    ib = BOT + (uh + 4 * mm if uh else 0) + (6 * mm if caption else 0)
    if img is not None:
        r = image_fit(c, img, x0, ib, lw, TOP - ib, valign=img_valign)
        if caption:
            c.setFont(F, 8)
            c.setFillColor(GREY)
            c.drawString(x0, r[1] - 4.5 * mm, caption)
        if below:
            right_column(c, list(below), x0, lw, y_top=r[1] - 6 * mm, y_bot=ib)
    if under:
        under(c, x0, BOT + uh, lw)
    rx = x0 + lw + 6 * mm
    right_column(c, list(blocks), rx, PW - 10 * mm - rx)
    return c


# =============================================================================================== pages
def cover(d):
    c = d.blank("Cover")
    c.setFillColor(colors.HexColor("#eef3f9"))
    c.rect(0, 0, PW, PH, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(0, PH - 36 * mm, PW, 36 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 30)
    c.drawString(12 * mm, PH - 17 * mm, "ENR206 DESKTOP WIND TUNNEL")
    c.setFont(FK, 17)
    c.drawString(12 * mm, PH - 28 * mm, "3  TEST AND CALIBRATION MANUAL")
    c.setFont(FB, 12)
    c.drawString(12 * mm + pdfmetrics.stringWidth("3  TEST AND CALIBRATION MANUAL", FK, 17) + 6 * mm, PH - 28 * mm,
                 "firmware, bench tests T1-T6, calibration, test runs  -  design R3.2")
    image_fit(c, TIMG / "t_tunnel.png", 8 * mm, 42 * mm, 168 * mm, PH - 84 * mm)
    image_fit(c, WOKWI_PLOT, 180 * mm, 42 * mm, PW - 190 * mm, PH - 84 * mm)
    c.setFont(F, 7.5)
    c.setFillColor(GREY)
    c.drawRightString(PW - 10 * mm, 39 * mm, "logger plot: replay of the Wokwi drag-step simulation (06_Simulations)")
    cards = [("F", NAVY, "Firmware + logger", "flash, live plot, first start"), ("T", TEAL, "Bench tests T1-T6", "leak, air, noise, calibration"),
             ("R", RUNB, "Test runs", "off / on / off, drag, Cd")]
    bw = 62 * mm
    for k, (p, col, t, s) in enumerate(cards):
        x = 10 * mm + k * (bw + 4 * mm)
        c.setFillColor(col)
        c.roundRect(x, 13 * mm, bw, 22 * mm, 3 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 24)
        c.drawString(x + 4 * mm, 20 * mm, p)
        c.setFont(FK, 11)
        c.drawString(x + 15 * mm, 25 * mm, t)
        c.setFont(FB, 9)
        c.drawString(x + 15 * mm, 18.5 * mm, s)
    x = 10 * mm + 3 * (bw + 4 * mm)
    w = PW - 10 * mm - x
    c.setFillColor(WHITE)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.4)
    c.roundRect(x, 13 * mm, w, 22 * mm, 3 * mm, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont(FK, 10.5)
    c.drawString(x + 4 * mm, 28.5 * mm, "BEFORE THIS")
    c.setFont(FB, 10)
    c.drawString(x + 4 * mm, 22.5 * mm, "1  Assembly Manual")
    c.drawString(x + 4 * mm, 16.5 * mm, "2  Electronics Manual")


FLOW = [  # (id, title, line, page key)
    [("F1", "Flash firmware", "Arduino IDE / esptool", "F1"), ("F2", "Live logger", "plot + raw CSV", "F2"),
     ("F3", "First start", "switch-on, i2cscan", "F3"), ("T6.1", "Pair on the bench", "BEFORE the pod is glued", "T6.1")],
    [("R0", "Before every run", "seals, stops, warm-up", "R0"), ("LEAK", "Tissue test", "fan 100 %", "LEAK"),
     ("T4", "Air acceptance", "v_dp >= 5.25 m/s", "T4"), ("T6", "Pair installed", "leak + steps", "T6")],
    [("T1", "HX711 noise", "fan off / on", "T1"), ("T2", "Force calibration", "0.1-5 g, cal <k>", "T2"),
     ("T3", "PWM sweep", "rpm, mA, vibration", "T3"), ("T5", "NTC 2-point", "+ instrument checks (IC)", "T5")],
    [("R1", "Test matrix", "runs A-D, 3 repeats", "R1"), ("R2", "Reduce the data", "drag, V, rho -> Cd", "R2"),
     ("R3", "Uncertainty", "report Cd with its band", "R3"), ("DONE", "Store + report", "", "DONE")]]


def order_page(d, pages):
    c = d.page("ORDER OF WORK", "do the pages in this order - each box is one page", band=NAVY)
    x0, w0 = 12 * mm, 182 * mm
    bw, bh, gx, gy = (w0 - 3 * 7 * mm) / 4, 23 * mm, 7 * mm, 11.5 * mm
    row_col = [NAVY, TEAL, TEAL, RUNB]
    row_name = ["FIRMWARE", "AIR PATH", "BALANCE + SENSORS", "TEST RUNS"]
    y = TOP - 4 * mm
    for r, row in enumerate(FLOW):
        c.setFillColor(row_col[r])
        c.setFont(FK, 8.5)
        c.drawString(x0, y - 1 * mm, row_name[r])
        yb = y - 3 * mm - bh
        for k, (bid, t, ln, key) in enumerate(row):
            x = x0 + k * (bw + gx)
            col = RED if bid == "T6.1" else row_col[r]
            c.setFillColor(WHITE)
            c.setStrokeColor(col)
            c.setLineWidth(1.6)
            c.roundRect(x, yb, bw, bh, 2.5 * mm, stroke=1, fill=1)
            c.setFillColor(col)
            c.roundRect(x, yb + bh - 6.5 * mm, bw, 6.5 * mm, 2.5 * mm, stroke=0, fill=1)
            c.rect(x, yb + bh - 6.5 * mm, bw, 3 * mm, stroke=0, fill=1)
            c.setFillColor(WHITE)
            c.setFont(FK, 9.5)
            c.drawString(x + 2.5 * mm, yb + bh - 4.8 * mm, bid)
            c.setFont(FB, 7.5)
            if key in pages:
                c.drawRightString(x + bw - 2.5 * mm, yb + bh - 4.8 * mm, "page %d" % pages[key])
            c.setFillColor(INK)
            c.setFont(FB, 10.4)
            c.drawString(x + 2.5 * mm, yb + 8.5 * mm, t)
            c.setFont(F, 8.6)
            c.setFillColor(GREY)
            c.drawString(x + 2.5 * mm, yb + 3.4 * mm, ln)
            if k < len(row) - 1:
                ax = x + bw + 1 * mm
                ay = yb + bh / 2
                c.setFillColor(GREY)
                p = c.beginPath()
                p.moveTo(ax, ay + 1.6 * mm)
                p.lineTo(ax + gx - 2 * mm, ay)
                p.lineTo(ax, ay - 1.6 * mm)
                p.close()
                c.drawPath(p, stroke=0, fill=1)
        if r == 0:
            c.setFillColor(RED)
            c.setFont(FB, 8)
            c.drawString(x0 + 3 * (bw + gx), yb - 4 * mm, "then: Assembly C2-C10")
        y = yb - gy
    # right panel: the three rules
    rx = x0 + w0 + 8 * mm
    rw = PW - 10 * mm - rx
    built, tot = paras(["<b>Warm up 15 min</b> (SW1 + laptop USB on) before T1, T2 and every drag run.",
                        "<b>Off / on / off:</b> every measured point = 30 s fan off, 30 s at the duty, 30 s fan off. It removes the zero drift.",
                        "<b>Paper test:</b> the 80 gsm strip (0.1 mm) slides at both overload stops, before and after every test.",
                        "<b>Names:</b> T1-T6 here = bench tests <b>B1-B6</b> in 99_Source_Files/Calibration_and_Data / Calibration_and_Uncertainty.md (full method).",
                        "<b>No measured data yet.</b> 'Model' numbers are predictions; your tests replace them. Write every reading down."],
                       rw - 2 * mm, 9.8, numbered=True)
    built2, tot2 = paras(["Force: <b>219 000 counts per N</b> (1.0 mV/V until the cell label is read); 1 count = 4.6 µN = 0.47 mg-force.",
                          "Noise, fan off: <b>25 counts rms</b> per 10 Hz sample (0.012 g-force).",
                          "Cube drag: <b>307 counts</b> (1.40 mN) at 4 m/s; <b>755 counts</b> at 6.27 m/s (100 % duty).",
                          "Pair: dp 1.3 Pa at 10 % to 24.5 Pa at 100 %; u(v) about 4.5 % (1 sigma).",
                          "Cube Cd: about ±19 % (k = 2) at 4-6.3 m/s."], rw - 2 * mm, 9.2)
    bh = 11 * mm + tot + 12 * mm + tot2 + 5 * mm
    c.setFillColor(PALE)
    c.roundRect(rx - 3 * mm, TOP - bh, rw + 3 * mm, bh, 3 * mm, stroke=0, fill=1)
    head(c, "Every test, every time", rx, TOP - 6 * mm, ORANGE_D, 12)
    draw_paras(c, built, rx, TOP - 11 * mm, 9.8)
    yk = TOP - 11 * mm - tot - 8 * mm
    head(c, "Key model numbers", rx, yk, NAVY, 10.5)
    draw_paras(c, built2, rx, yk - 4 * mm, 9.2)


DAYS = ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6-7", "Day 8-9", "Day 10-11"]
PLAN = {  # mechanical, electronics / software, gate, pages
    "Day 1": ("Read the 1 kg cell's label (capacity, mV/V) if you can. Measure one straw wall and the sheet thickness. Cut the kerf coupon.",
              "Install the logger, flash the firmware. I2C scan: 0x76 and 0x77 both found. T6 step 1: both BMP280s side by side, 5 min.",
              "Coupon fits; straw wall <= 0.5 mm; T6.1 passes", "F1-F3, T6.1"),
    "Day 2": ("Laser the nests. Print the 2 PLA plates (Assembly Manual B1).",
              "Perfboard: jack -> F1 -> D1 1N5822 -> SW1 -> C1 -> fan header; INA219; LM2596 at 5.00 V before any load. PWM + tach quick check.",
              "Speed control works", "Assembly A1-A3, B1"),
    "Day 3": ("Saddles; settling chamber, stops, straws, screens. Pod P10 airtight over the +Y tap (U5 in), -Y tap taped. Balance: P03, P13, cell, P08, "
              "stops 0.1 mm; HX711 + U10 in the +Y M28; S2 / S3, M30, -Y M28.",
              "Perfboard finished; LM2596 at 5.00 V.",
              "Paper slides both sides; pod bead closed all round", "Assembly A4-A12, C2, C4-C7"),
    "Day 4": ("Bolt the joints dry (M3 x 12 mm; J1 +Y middle bolt head upstream), tape the seams, duct in the saddles, sting into P08, M29 cover; "
              "fan on M25 (4x M4 x 35 mm, no guard), M25 on M18.",
              "Wire the ESP32 + both BMP280s first. T4 air test at 100 % (off / on / off) + T6 step 2 leak check; log rpm. Then the HX711 "
              "(30 cm M-F leads through the M28 hole) and the rest one by one; T1, fan off / on.",
              "v_dp >= 5.25 m/s; dp steady when seams are pressed; T1 <= 40 / 60 counts", "A10, A13, A14, C8; LEAK, T4, T6, T1"),
    "Day 5": ("Lid off; P14 + P15 pulley at the model height.",
              "T2 force calibration (0.1-5 g, up / down), cal <k>. T3 PWM sweep. T5 NTC 2-point.",
              "Residuals <= 0.02 g; k within 15 % of the label", "T2, T3, T5"),
    "Day 6-7": ("Model removed (sting alone), P12 plug in, lid on.",
                "T6 step 3 / run D: v_dp brackets 30-100 %; build Logger/speed_cal.csv (rpm -> m/s) from the v_dp means. INA219, BMP280 (U5 vs METAR), tach PPR checks.",
                "v_dp / rpm constant within 5 % above 30 %; speed_cal.csv done", "T6, IC, R1"),
    "Day 8-9": ("Test matrix: sting alone, cube, sphere; each duty off / on / off (30 s each), 3 repeats. Tape the lid end gaps before each run.",
                "reduce_bracketed.py after each run (dp and v_dp bracketed like the force).",
                "All steps logged; force and dp zeros return", "R1, R2"),
    "Day 10-11": ("Cd vs speed with uncertainty (cube about ±19 %, k = 2, at 4-6.3 m/s); compare cube / sphere at the same duty (no DP_K).",
                  "Clean plots, report.", "Submit", "R3"),
}


def dayplan_page(d):
    c = d.page("THE 1.5-WEEK PLAN", "days count from the day the parts arrive (ordered 31 Oct 2026)", band=NAVY)
    x0 = 40 * mm
    cw = (PW - 10 * mm - x0) / len(DAYS)
    rows = [("MECHANICAL", WOODISH, 0), ("ELECTRONICS\n/ SOFTWARE", NAVY, 1), ("GATE\n(must pass)", GREEN, 2)]
    y_head = TOP - 2 * mm
    sz = 8.3
    # measure the rows
    heights = []
    for _, _, k in rows:
        hmax = 0
        for day in DAYS:
            _, h = paras([PLAN[day][k]], cw - 4 * mm, sz, bullet=False)
            hmax = max(hmax, h)
        heights.append(hmax + 6 * mm)
    # day header
    for i, day in enumerate(DAYS):
        x = x0 + i * cw
        c.setFillColor(NAVY)
        c.roundRect(x + 1 * mm, y_head - 9 * mm, cw - 2 * mm, 9 * mm, 2 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 10.5)
        c.drawCentredString(x + cw / 2, y_head - 6.2 * mm, day.upper())
    y = y_head - 11 * mm
    for (name, col, k), hh in zip(rows, heights):
        c.setFillColor(col)
        c.roundRect(10 * mm, y - hh, x0 - 12 * mm, hh, 2 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 9)
        for j, ln in enumerate(name.split("\n")):
            c.drawString(12.5 * mm, y - 6 * mm - j * 4.2 * mm, ln)
        for i, day in enumerate(DAYS):
            x = x0 + i * cw
            fill = {0: colors.HexColor("#f7f0e6"), 1: colors.HexColor("#e9eef6"), 2: PALE_G}[k]
            c.setFillColor(fill)
            if k == 2:
                c.setStrokeColor(GREEN)
                c.setLineWidth(1)
                c.roundRect(x + 1 * mm, y - hh, cw - 2 * mm, hh, 2 * mm, stroke=1, fill=1)
            else:
                c.roundRect(x + 1 * mm, y - hh, cw - 2 * mm, hh, 2 * mm, stroke=0, fill=1)
            built, _ = paras([PLAN[day][k]], cw - 4 * mm, sz, bullet=False, color=INK if k != 2 else colors.HexColor("#0d5a2a"))
            draw_paras(c, built, x + 2 * mm, y - 3 * mm, sz)
        y -= hh + 2.5 * mm
    # pages row
    c.setFillColor(GREY)
    c.setFont(FK, 8.5)
    c.drawString(12 * mm, y - 5 * mm, "PAGES")
    for i, day in enumerate(DAYS):
        x = x0 + i * cw
        built, h = paras([PLAN[day][3]], cw - 4 * mm, 7.6, bullet=False, color=ORANGE_D)
        draw_paras(c, built, x + 2 * mm, y - 2 * mm, 7.6)
    y -= 14 * mm
    built, tot = paras(["<b>Each gate must pass before the next day.</b> P03 / P08 are UNIVERSAL (4 Nov): no caliper values of the cell are needed.",
                        "<b>If T1 fails badly</b> after the fixes, the only allowed changes are the 13.7 mm cube / flat plate, 60 s segments or an LCD "
                        "moving average - the air path stays as it is."], PW - 30 * mm, 9.6)
    c.setFillColor(PALE)
    c.roundRect(10 * mm, y - tot - 8 * mm, PW - 20 * mm, tot + 8 * mm, 2.5 * mm, stroke=0, fill=1)
    draw_paras(c, built, 15 * mm, y - 4 * mm, 9.6)


WOODISH = colors.HexColor("#8a5a2b")


def firmware_picture(c, x, y, w, h):
    """laptop - USB - ESP32 sketch with SW1 OFF."""
    cx = x + w / 2
    # laptop
    lw_, lh = w * 0.42, h * 0.36
    lx, ly = x + 4 * mm, y + h - lh - 8 * mm
    c.setFillColor(colors.HexColor("#2b2f36"))
    c.roundRect(lx, ly, lw_, lh, 2 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#dfe8f3"))
    c.rect(lx + 2.5 * mm, ly + 2.5 * mm, lw_ - 5 * mm, lh - 5 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#2b2f36"))
    c.rect(lx - 4 * mm, ly - 4 * mm, lw_ + 8 * mm, 4 * mm, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.setFont(FK, 11)
    c.drawString(lx + 5 * mm, ly + lh - 10 * mm, "Arduino IDE 2")
    c.setFont(FM, 8.5)
    c.setFillColor(INK)
    for i, t in enumerate(["Board: ESP32 Dev Module", "esp32 core 3.3.12", "ENR206_WindTunnel.ino", "[ Upload ]"]):
        c.drawString(lx + 5 * mm, ly + lh - 17 * mm - i * 5 * mm, t)
    # ESP32
    ew, eh = w * 0.3, h * 0.2
    ex, ey = x + w - ew - 6 * mm, y + h - lh - 2 * mm
    c.setFillColor(colors.HexColor("#1d1d1f"))
    c.roundRect(ex, ey, ew, eh, 1.5 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#a9b0b8"))
    c.rect(ex + ew * 0.25, ey + eh * 0.3, ew * 0.5, eh * 0.5, stroke=0, fill=1)
    for i in range(15):
        c.setFillColor(colors.HexColor("#d4af37"))
        c.rect(ex + 1.5 * mm + i * (ew - 3 * mm) / 15, ey + 0.8 * mm, 1 * mm, 1.2 * mm, stroke=0, fill=1)
        c.rect(ex + 1.5 * mm + i * (ew - 3 * mm) / 15, ey + eh - 2 * mm, 1 * mm, 1.2 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 9.5)
    c.drawCentredString(ex + ew / 2, ey + eh * 0.47, "ESP32")
    c.setFillColor(INK)
    c.setFont(FB, 9)
    c.drawCentredString(ex + ew / 2, ey - 5 * mm, "ESP32 DevKit V1")
    c.setFont(F, 8)
    c.drawCentredString(ex + ew / 2, ey - 9.5 * mm, "hold BOOT if it stalls at 'Connecting...'")
    # cable
    c.setStrokeColor(colors.HexColor("#555b66"))
    c.setLineWidth(3)
    p = c.beginPath()
    p.moveTo(lx + lw_ + 4 * mm, ly - 2 * mm)
    p.curveTo(lx + lw_ + 30 * mm, ly - 25 * mm, ex - 30 * mm, ey + eh / 2 - 10 * mm, ex, ey + eh / 2)
    c.drawPath(p, stroke=1, fill=0)
    c.setFillColor(INK)
    c.setFont(FB, 9)
    c.drawCentredString(cx, ly - 22 * mm, "DATA micro-USB cable")
    c.setFont(F, 8)
    c.drawCentredString(cx, ly - 26.5 * mm, "no COM port? driver of the USB chip: CP210x or CH340")
    # SW1 OFF
    sx, sy = x + 10 * mm, y + 10 * mm
    c.setFillColor(colors.HexColor("#2b2f36"))
    c.roundRect(sx, sy, 22 * mm, 12 * mm, 2 * mm, stroke=0, fill=1)
    c.setFillColor(RED)
    c.roundRect(sx + 2 * mm, sy + 2 * mm, 9 * mm, 8 * mm, 1.2 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 8)
    c.drawCentredString(sx + 6.5 * mm, sy + 4.6 * mm, "OFF")
    c.setFillColor(RED)
    c.setFont(FK, 12)
    c.drawString(sx + 26 * mm, sy + 6.5 * mm, "SW1 OFF while you flash")
    c.setFont(F, 9)
    c.setFillColor(INK)
    c.drawString(sx + 26 * mm, sy + 1.5 * mm, "a resetting ESP32 lets the fan run at FULL speed")


def switch_on_picture(c, x, y, w, h):
    steps = [("1", "SW1 OFF", "12 V off"), ("2", "laptop USB in", "ESP32 boots"), ("3", "knob to zero", "interlock clears"), ("4", "SW1 ON", "12 V on")]
    bw = (w - 3 * 6 * mm) / 4
    yb = y + h - 34 * mm
    head(c, "Switch on - every time", x, y + h - 4 * mm, NAVY, 12)
    for k, (n, t, s) in enumerate(steps):
        bx = x + k * (bw + 6 * mm)
        c.setFillColor(PALE_B)
        c.roundRect(bx, yb, bw, 24 * mm, 3 * mm, stroke=0, fill=1)
        c.setFillColor(NAVY)
        c.circle(bx + 7 * mm, yb + 17 * mm, 4.5 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 12)
        c.drawCentredString(bx + 7 * mm, yb + 15.2 * mm, n)
        c.setFillColor(INK)
        c.setFont(FK, 10)
        c.drawString(bx + 3 * mm, yb + 7.5 * mm, t)
        c.setFont(F, 8.5)
        c.setFillColor(GREY)
        c.drawString(bx + 3 * mm, yb + 3 * mm, s)
        if k < 3:
            c.setFillColor(GREY)
            p = c.beginPath()
            ax, ay = bx + bw + 1 * mm, yb + 12 * mm
            p.moveTo(ax, ay + 2 * mm)
            p.lineTo(ax + 4 * mm, ay)
            p.lineTo(ax, ay - 2 * mm)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
    yy = yb - 10 * mm
    head(c, "i2cscan must find all five", x, yy, NAVY, 12)
    chips = [("0x27 / 0x3F", "LCD"), ("0x40", "INA219"), ("0x68", "MPU6050"), ("0x76", "BMP280 U5 (pod)"), ("0x77", "BMP280 U10 (box)")]
    xx = x
    for a_, b_ in chips:
        tw = max(pdfmetrics.stringWidth(a_, FM, 10), pdfmetrics.stringWidth(b_, FB, 8)) + 6 * mm
        c.setFillColor(colors.HexColor("#1d2330"))
        c.roundRect(xx, yy - 17 * mm, tw, 12 * mm, 2 * mm, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#7ee2a8"))
        c.setFont(FM, 10)
        c.drawString(xx + 3 * mm, yy - 10.5 * mm, a_)
        c.setFillColor(WHITE)
        c.setFont(FB, 8)
        c.drawString(xx + 3 * mm, yy - 15 * mm, b_)
        xx += tw + 2.5 * mm


def bracket_picture(c, x, y, w, h, title=True):
    """off / on / off bracket sketch (not data): force trace, dropped settling, interpolated zero, the step."""
    if title:
        head(c, "One point = one off / on / off bracket", x, y + h - 3 * mm, NAVY, 11)
        h -= 8 * mm
    ax0, ax1 = x + 10 * mm, x + w - 4 * mm
    ay0, ay1 = y + 14 * mm, y + h - 4 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(1)
    c.line(ax0, ay0, ax1, ay0)
    c.line(ax0, ay0, ax0, ay1)
    seg = (ax1 - ax0) / 3
    names = [("FAN OFF 30 s", colors.HexColor("#eef1f5")), ("FAN ON 30 s (duty)", colors.HexColor("#e3eefb")), ("FAN OFF 30 s", colors.HexColor("#eef1f5"))]
    for k, (t, col) in enumerate(names):
        c.setFillColor(col)
        c.rect(ax0 + k * seg, ay0, seg, ay1 - ay0, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#c9ced6"))
        c.rect(ax0 + k * seg, ay0, seg * 0.1, ay1 - ay0, stroke=0, fill=1)        # first 3 s dropped
        c.setFillColor(INK)
        c.setFont(FB, 8.5)
        c.drawCentredString(ax0 + k * seg + seg / 2, ay0 - 5 * mm, t)
    c.setFont(F, 7.5)
    c.setFillColor(GREY)
    c.drawString(ax0 + 1 * mm, ay1 - 4 * mm, "grey: first 3 s dropped")
    # trace with a slow linear drift
    z0, z1 = ay0 + (ay1 - ay0) * 0.18, ay0 + (ay1 - ay0) * 0.30
    hi = (ay1 - ay0) * 0.45
    rng = np.random.default_rng(3)
    pts = []
    n = 180
    for i in range(n + 1):
        t = i / n
        zero = z0 + (z1 - z0) * t
        on = 1.0 if (1 / 3 + 0.02) < t < (2 / 3) else 0.0
        if 1 / 3 < t < 1 / 3 + 0.02:
            on = (t - 1 / 3) / 0.02
        if 2 / 3 < t < 2 / 3 + 0.025:
            on = 1 - (t - 2 / 3) / 0.025
        pts.append((ax0 + t * (ax1 - ax0), zero + on * hi + rng.normal(0, 1.1)))
    c.setStrokeColor(colors.HexColor("#1f5fbe"))
    c.setLineWidth(1.1)
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    c.drawPath(p, stroke=1, fill=0)
    # interpolated zero
    c.setStrokeColor(ORANGE_D)
    c.setDash(4, 2)
    c.setLineWidth(1.2)
    c.line(ax0, z0, ax1, z1)
    c.setDash()
    zm = (z0 + z1) / 2
    xm = ax0 + 1.5 * seg
    c.setStrokeColor(GREEN)
    c.setLineWidth(1.6)
    c.line(xm, zm, xm, zm + hi)
    c.setFillColor(GREEN)
    p = c.beginPath()
    p.moveTo(xm, zm + hi)
    p.lineTo(xm - 1.5 * mm, zm + hi - 3 * mm)
    p.lineTo(xm + 1.5 * mm, zm + hi - 3 * mm)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFont(FB, 9)
    c.setFillColor(WHITE)
    tw = pdfmetrics.stringWidth("step = on mean - zero", FB, 9)
    c.rect(xm - tw - 4 * mm, zm + hi * 0.45 - 1.2 * mm, tw + 2 * mm, 4.4 * mm, stroke=0, fill=1)
    c.setFillColor(GREEN)
    c.drawRightString(xm - 3 * mm, zm + hi * 0.45, "step = on mean - zero")
    c.setFillColor(ORANGE_D)
    c.setFont(FB, 8.5)
    c.drawRightString(ax1 - 2 * mm, z0 - 5 * mm, "zero: line between the 2 off means")
    c.saveState()
    c.translate(x + 4 * mm, ay0 + (ay1 - ay0) / 2)
    c.rotate(90)
    c.setFillColor(INK)
    c.setFont(FB, 8.5)
    c.drawCentredString(0, 0, "force (hx_raw or N), dp")
    c.restoreState()


def ic_page(d):
    c = d.page("INSTRUMENT CHECKS", "once, after T5 - compare each sensor with something you trust", band=TEAL, big="IC",
               bookmark="IC  Instrument checks")
    tiles = [(None, "INA219 fan meter", "Multimeter in series with the fan (+) and across the fan, at 20 / 60 / 100 % duty.",
              "current within 2 % + 1 mA; voltage within 0.05 V"),
             (MIMG / "hw_bmp280.png", "BMP280 U5 (p_Pa, density)", "Compare with the airport METAR (station pressure, not sea level) or a second "
              "barometer; T with the reference thermometer. U10 (p_test_Pa) is checked against U5 in T6.",
              "within 1.5 hPa; T within 1.5 °C"),
             (MIMG / "thumb_R01.png", "Tach pulses per revolution", "Mark one blade. Fan at 50 %: phone slow-motion video or a strobe; count turns per second.",
              "rpm (tach, PPR 2) within 3 % of the video; otherwise set TACH_PPR in the firmware and re-flash"),
             (TIMG / "t_stops.png", "Overload stops",
              "Paper strip (0.1 mm) at both stops. Push the model gently +X and -X with a finger, watch the reading.",
              "strip slides; the reading stops rising (stop engaged) before ~3 N and returns to zero ±10 counts")]
    cw, ch = (PW - 20 * mm - 6 * mm) / 2, (TOP - BOT - 6 * mm) / 2
    for k, (im, t, how, ok) in enumerate(tiles):
        x = 10 * mm + (k % 2) * (cw + 6 * mm)
        y = TOP - (k // 2 + 1) * ch - (k // 2) * 6 * mm
        c.setStrokeColor(LINE)
        c.setFillColor(WHITE)
        c.roundRect(x, y, cw, ch, 3 * mm, stroke=1, fill=1)
        if im is None:
            meter_sketch(c, x + 3 * mm, y + 3 * mm, 52 * mm, ch - 6 * mm)
        else:
            image_fit(c, im, x + 3 * mm, y + 3 * mm, 52 * mm, ch - 6 * mm)
        tx, tw = x + 58 * mm, cw - 61 * mm
        head(c, t, tx, y + ch - 8 * mm, NAVY, 12)
        built, hh = paras([how], tw, 10.2, bullet=False)
        draw_paras(c, built, tx, y + ch - 11 * mm, 10.2)
        built, ph = paras([ok], tw - 6 * mm, 10.2, bullet=False)
        by = y + 4 * mm
        c.setFillColor(PALE_G)
        c.setStrokeColor(GREEN)
        c.setLineWidth(1.2)
        c.roundRect(tx, by, tw, ph + 9 * mm, 2 * mm, stroke=1, fill=1)
        icon(c, "pass", tx + 4 * mm, by + ph + 5 * mm, 2.4 * mm)
        c.setFillColor(GREEN)
        c.setFont(FK, 9)
        c.drawString(tx + 8 * mm, by + ph + 3.8 * mm, "PASS")
        draw_paras(c, built, tx + 3 * mm, by + ph + 1.5 * mm, 10.2)


def meter_sketch(c, x, y, w, h):
    """12 V -> multimeter (A, in series) -> fan; a second meter (V) across the fan."""
    cx = x + w / 2
    c.setStrokeColor(INK)
    c.setLineWidth(1.4)
    top, bot = y + h * 0.78, y + h * 0.22
    # 12 V source
    c.setFillColor(colors.HexColor("#c62828"))
    c.roundRect(x + 2 * mm, bot + (top - bot) / 2 - 6 * mm, 11 * mm, 12 * mm, 1.5 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 8)
    c.drawCentredString(x + 7.5 * mm, bot + (top - bot) / 2 - 1.2 * mm, "12 V")
    # wires
    c.line(x + 7.5 * mm, bot + (top - bot) / 2 + 6 * mm, x + 7.5 * mm, top)
    c.line(x + 7.5 * mm, top, x + w - 8 * mm, top)
    c.line(x + w - 8 * mm, top, x + w - 8 * mm, bot)
    c.line(x + w - 8 * mm, bot, x + 7.5 * mm, bot)
    c.line(x + 7.5 * mm, bot, x + 7.5 * mm, bot + (top - bot) / 2 - 6 * mm)
    # ammeter in series (top wire), voltmeter across the fan
    for mx, my, lab in ((cx, top, "A"), (x + w - 20 * mm, bot + (top - bot) / 2, "V")):
        c.setFillColor(colors.HexColor("#ffd23f"))
        c.circle(mx, my, 5.2 * mm, stroke=1, fill=1)
        c.setFillColor(INK)
        c.setFont(FK, 12)
        c.drawCentredString(mx, my - 2.2 * mm, lab)
    c.line(x + w - 20 * mm, bot + (top - bot) / 2 + 5.2 * mm, x + w - 20 * mm, top - 0.01)
    c.line(x + w - 20 * mm, bot + (top - bot) / 2 - 5.2 * mm, x + w - 20 * mm, bot + 0.01)
    # fan
    fx, fy = x + w - 8 * mm, bot + (top - bot) / 2
    c.setFillColor(colors.HexColor("#2b2f36"))
    c.rect(fx - 5 * mm, fy - 6 * mm, 10 * mm, 12 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 7)
    c.drawCentredString(fx, fy - 1 * mm, "FAN")
    c.setFillColor(GREY)
    c.setFont(F, 8)
    c.drawCentredString(cx, y + 2 * mm, "meter A in series, meter V across the fan")


def build():
    d = TDoc(OUT, "ENR206 Wind Tunnel R3.2 - 3 Test and Calibration Manual", short="3 Test and Calibration Manual")
    d.c.setAuthor("ENR206 team")
    d.c.setSubject("Firmware, logger, bench tests T1-T6 (= B1-B6), calibration and test runs")
    pages = {"F1": 4, "F2": 5, "F3": 6, "T6.1": 7, "R0": 8, "LEAK": 9, "T4": 10, "T6": 11, "T1": 12, "T2": 13, "T3": 14, "T5": 15, "IC": 16,
             "R1": 17, "R2": 18, "R3": 19, "DONE": 20}
    cover(d)
    order_page(d, pages)
    dayplan_page(d)

    # ------------------------------------------------------------------ F1 flash
    c = d.page("FLASH THE FIRMWARE", "once, and after every firmware change", band=NAVY, big="F1", bookmark="F1  Flash the firmware")
    firmware_picture(c, 10 * mm, BOT + 4 * mm, 150 * mm, TOP - BOT - 8 * mm)
    right_column(c, [("setup", ["Electronics wired (2 Electronics Manual). Laptop with Arduino IDE 2. <b>SW1 OFF.</b>"]),
                     ("do", ["Boards Manager: install <b>esp32 by Espressif</b> (tested 3.3.12). Board: <b>ESP32 Dev Module</b>.",
                             "Library Manager: <b>LiquidCrystal I2C</b> 1.1.2 (Frank de Brabander), <b>Adafruit BMP280 Library</b> 3.0.0, "
                             "<b>Adafruit INA219</b> 1.2.3, <b>Adafruit MPU6050</b> 2.2.9. They pull in Unified Sensor + BusIO; the HX711 needs none.",
                             "Plug the ESP32 in with a data micro-USB cable.",
                             "Open 05_Firmware_and_Logger/ENR206_WindTunnel/ENR206_WindTunnel.ino and <b>Upload</b>.",
                             "No IDE? <font name=\"Mono\" size=\"8\">pip install esptool</font>, then <font name=\"Mono\" size=\"8\">python -m esptool --chip esp32 "
                             "--port COM5 write_flash 0x0 compiled_binaries/ENR206_WindTunnel.ino.merged.bin</font> (your COM port)."]),
                     ("pass", ["Serial Monitor, 115200 baud: '# ENR206 wind tunnel firmware - classic ESP32 DevKit V1', then one line per module "
                               "(e.g. '# BMP280 : ok (0x76)', '# BMP280b: ok (0x77, balance box)')."]),
                     ("note", ["compiled_binaries/ = build 1 (3 Nov 2026, arduino-cli 1.5.1, core 3.3.12): 354,743 B flash (27 %), 25,248 B RAM (7 %), "
                               "no warnings. compile_firmware.py repeats it.",
                               "Optional SG90 servo (SERVO_ENABLED 1) needs the ESP32Servo 3.1.3 library: not compiled yet."])],
                 176 * mm, PW - 186 * mm)

    # ------------------------------------------------------------------ F2 logger
    test_page(d, "F2", "LIVE LOGGER AND SERIAL COMMANDS", "laptop: live plot + raw CSV of every run", img=WOKWI_PLOT, band=NAVY, lw=118 * mm,
              caption="Example plot: logger replay of the Wokwi drag-step simulation (mock sensors).",
              blocks=[("do", ["<font name=\"Mono\" size=\"8.5\">pip install pyserial matplotlib numpy</font>",
                              "<font name=\"Mono\" size=\"8.5\">python 05_Firmware_and_Logger/Logger/wind_tunnel_logger.py --list</font> shows the COM ports.",
                              "<font name=\"Mono\" size=\"8.5\">... wind_tunnel_logger.py --port COM5 --plot</font>; add <font name=\"Mono\" size=\"8.5\">"
                              "--speed-cal Logger/speed_cal.csv</font> once run D has made it.",
                              "Each run is saved as <b>data/raw_YYYYmmdd_HHMMSS.csv</b> (10 rows per second).",
                              "Replay a capture: <font name=\"Mono\" size=\"8.5\">--replay FILE --plot-out plot.png</font>."]),
                      ("note", ["<b>Plot panels:</b> duty; fan power (INA219); airspeed v_dp from the BMP280 pair (else your rpm -> m/s file, else rpm); "
                                "vibration (MPU6050); force in HX711 counts until <b>cal</b> is set, then N, with a 2.5 s rolling mean.",
                                "<b>Commands</b> (logger or Serial Monitor, 115200 baud): <b>help</b>; <b>tare</b> (fan stopped); <b>cal &lt;counts per N&gt;</b> "
                                "(<b>cal</b> prints it, <b>cal 0</b> clears); <b>duty 0-100</b>; <b>auto</b> (back to the knob, turn it to zero first); "
                                "<b>i2cscan</b>; <b>header</b>; <b>pzero</b> (fan stopped, rpm 0).",
                                "Logger/speed_cal_example.csv is an EXAMPLE from the model, not a measurement."]),
                      ("pass", ["<font name=\"Mono\" size=\"8.5\">python Logger/test_logger.py</font> ends with OK (58 tests, run 3 Nov 2026)."])])

    # ------------------------------------------------------------------ F3 first start
    rows = [["Check", "Expect"],
            ["Fan stopped 10 s after start-up: read dp_Pa, v_dp_mps", "dp near 0 Pa, v_dp 0; no 0x2000 / 0x4000 flag"],
            ["Knob fully anticlockwise / clockwise (GPIO34)", "about 0 V / 3.3 V; fan off until the knob was at zero once"],
            ["Fan speed with the knob; INA219 current at full speed", "rises smoothly; at most 0.33 A (fan rating)"],
            ["Knob at 5-10 %", "fan turns slowly and steadily"],
            ["Tach: rpm = 60 x f / PPR (PPR 2 assumed)", "close to a phone strobe / video (exact check: page IC)"],
            ["Ambient NTC on GPIO35, room temperature", "about 1.65 V at 25 °C; then T5"],
            ["HX711: press the sting lightly", "the reading changes"],
            ["SW1 OFF, USB in: serial / LCD status", "12 V reported off (NO_12V, INA219 < 10 V); fan off; no error loop"]]

    c = d.page("FIRST START: FIRMWARE CHECKS", "everything wired, firmware flashed, logger open", band=NAVY, big="F3",
               bookmark="F3  First start: firmware checks")
    switch_on_picture(c, 10 * mm, TOP - 72 * mm, 160 * mm, 72 * mm)
    head(c, "Then check, and write down what you see", 10 * mm, TOP - 80 * mm, NAVY, 12)
    table(c, rows, [80 * mm, 80 * mm], 10 * mm, TOP - 84 * mm, fs=9.2)
    right_column(c, [("do", ["Switch on in the order shown (every time from now on).",
                             "Type <b>i2cscan</b>: all five addresses must answer.",
                             "Go down the table; write what you see.",
                             "A device missing from the scan: re-check its 4 leads (2 Electronics Manual)."]),
                     ("warn", ["USB unplugged or ESP32 reset with SW1 ON = fan at FULL speed. SW1 is the stop."]),
                     ("note", ["<b>Before the ESP32 is wired</b> (12 V side only) the fan runs at full speed: check it spins and blows out of the back.",
                               "<b>status_flags</b> (hex, CSV): 0x0001 INTERLOCK, 0x0008 HX_MISSING, 0x0010 NO_CAL, 0x0400 TACH_FAULT, 0x0800 NO_12V, "
                               "0x1000 TARE_PENDING, 0x2000 BMP2_MISSING, 0x4000 DP_NOZERO (stop the fan ~10 s, or pzero).",
                               "Fan stop below 6 % duty; duty slews at most 20 % per second."])],
                 176 * mm, PW - 186 * mm)

    # ------------------------------------------------------------------ T6.1 pair on the bench
    c = d.page("BMP280 PAIR ON THE BENCH  (T6 step 1)", "BEFORE the pod P10 is glued - Assembly C2 waits for this", band=TEAL, big="T6.1",
               bookmark="T6.1  BMP280 pair on the bench")
    pic_x, pic_w = 10 * mm, 150 * mm
    hw = MIMG / "hw_bmp280.png"
    for k, (t, s) in enumerate([("U5  (0x76)", "goes into the pod P10"), ("U10  (0x77)", "goes into the balance box")]):
        bx = pic_x + 6 * mm + k * 72 * mm
        image_fit(c, hw, bx, 95 * mm, 66 * mm, 60 * mm)
        c.setFillColor(NAVY)
        c.setFont(FK, 14)
        c.drawCentredString(bx + 33 * mm, 86 * mm, t)
        c.setFont(F, 9.5)
        c.setFillColor(GREY)
        c.drawCentredString(bx + 33 * mm, 80.5 * mm, s)
    c.setFillColor(PALE_B)
    c.roundRect(pic_x + 6 * mm, 30 * mm, 138 * mm, 40 * mm, 3 * mm, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.setFont(FK, 12)
    c.drawString(pic_x + 12 * mm, 61 * mm, "side by side, same air, fan OFF, 5 min")
    c.setFont(F, 9.5)
    c.setFillColor(INK)
    for i, t in enumerate(["Both read the same room pressure, so dp = p(U5) - p(U10)", "should sit still at zero: what moves is the noise of the pair.",
                           "Columns: p_Pa (U5), p_test_Pa (U10), dp_Pa, v_dp_mps."]):
        c.drawString(pic_x + 12 * mm, 53 * mm - i * 6 * mm, t)
    right_column(c, [("setup", ["Both BMP280s prepared and wired (2 Electronics Manual), lying side by side on the desk, out of draughts. Fan off."]),
                     ("do", ["Start the logger (F2).",
                             "Wait ~10 s: the firmware learns the dp zero (flag 0x4000 DP_NOZERO clears; or type <b>pzero</b>).",
                             "Log 5 min.",
                             "Check that p_Pa and p_test_Pa both read (no 0x2000 BMP2_MISSING)."]),
                     ("pass", ["SD of dp_Pa over 1 s blocks <b>&lt;= 0.6 Pa</b>.", "Drift of dp over the 5 min <b>&lt;= 0.5 Pa</b>."]),
                     ("warn", ["Glue the pod only after this passes: U5 cannot be reached once sealed."]),
                     ("note", ["U5's 4 thin wires go through the pod's Ø4 mm hole BEFORE they are soldered (Assembly C2): thread them, solder, "
                               "then do this test. The pod is just not glued yet.",
                               "The model ASSUMES 0.3 Pa rms per reading (0.42 Pa on dp); this test measures it."])],
                 176 * mm, PW - 186 * mm)

    # ------------------------------------------------------------------ R0 before every run
    test_page(d, "R0", "BEFORE EVERY RUN", "the numbers match the red rings", img=TIMG / "t_prerun.png", band=NAVY, lw=165 * mm,
              blocks=[("do", ["Lid on, 4 screws; tape the 2 long lid seams and the two 0.5 mm end gaps.",
                              "P12 plug in the Ø12 mm lid port, flush inside; heated-probe port taped.",
                              "M29 cover on; every balance-box seam taped.",
                              "S2 / S3 Ø6 mm hex-key holes taped; M28 cable hole sealed with Blu-Tack (+Y side).",
                              "Paper strip slides at both stops (inside the box). Re-set: 2.5 mm hex key through the S2 / S3 hole, then tape it shut again.",
                              "Pod P10 bead intact (+Y side); -Y tap taped.",
                              "Switch on: SW1 OFF -> USB -> knob to zero -> SW1 ON. Warm up 15 min before T1, T2 and any drag run."])],
              below=[("warn", ["No finger guard: fingers out of the exhaust.",
                               "If the ESP32 resets with SW1 ON, the fan runs at FULL speed until SW1 is off."])])

    # ------------------------------------------------------------------ LEAK
    test_page(d, "LEAK", "TISSUE LEAK TEST", "suction tunnel: a leak pulls air IN - a tissue shows it", img=TIMG / "t_leak.png", lw=165 * mm,
              blocks=[("setup", ["Assembly done (C8), R0 done: lid on and taped, box closed, P12 in."]),
                      ("do", ["<b>duty 100</b> (or knob to full).",
                              "Hold a strip of tissue close to each ring: 1 inlet flange, 2 J1, 3 J2, 4 J3, 5 J4, 6 lid seams and end gaps, "
                              "7 probe ports, 8 balance-box seams, cable hole, S2 / S3 holes, 9 pod P10 rim (+Y).",
                              "Tissue pulled in = leak: re-tape, Blu-Tack or hot-glue it, test again.",
                              "Fan off."])],
              below=[("pass", ["The tissue does not move anywhere."]),
                     ("warn", ["A leak at the pod or the box gives a wrong airspeed (they are the airspeed sensor)."])])

    # ------------------------------------------------------------------ T4
    test_page(d, "T4", "AIR ACCEPTANCE TEST", "do it first, as soon as the air path, the box and the fan are assembled", img=TIMG / "t_tunnel.png", lw=150 * mm,
              blocks=[("setup", ["Straws, both screens, fan on M25 (4x M4 x 35 mm, no guard). Joints bolted dry (M3 x 12 mm), seams taped. Lid on, end gaps taped; "
                                 "box closed; P12 in; pod airtight. ESP32 running with both BMP280s. No anemometer needed."]),
                      ("do", ["30 s fan off.", "<b>duty 100</b> for 30 s.", "30 s fan off (one off / on / off bracket).",
                              "Read <b>v_dp_mps</b> (live plot, or reduce_bracketed.py column v_dp_mps) and the rpm."]),
                      ("pass", ["<b>v_dp &gt;= 5.25 m/s</b> (dp ~24 Pa). Model 6.27 m/s (5.32-6.56 m/s over the loss cases; 3-D CFD 6.19 m/s).",
                                "5.0-5.5 m/s = marginal, not a fail: the pair itself is ±4.5 % (1 sigma, mostly DP_K)."])],
              below=[("fail", ["Leaks first (LEAK page), rpm ~3000.", "Then remove the inlet screen (keep the J1 turbulence screen).",
                               "Still short: run at the speed reached - the balance still resolves the cube above ~2.6 m/s."]),
                     ("note", ["Borrowed anemometer? Put it through the Ø12 mm lid port at the model station (model removed) and compare: that also "
                               "calibrates DP_K (T6)."])])

    # ------------------------------------------------------------------ T6 installed
    prow = [["duty", "10 %", "30 %", "50 %", "60 %", "80 %", "100 %"],
            ["v (m/s)", "1.43", "2.49", "3.56", "4.10", "5.18", "6.27"],
            ["dp (Pa)", "1.32", "3.95", "8.01", "10.58", "16.81", "24.49"]]

    def t6_under(c, x, y_top, w):
        wd = [w * 0.19] + [w * 0.81 / 6] * 6
        if c is None:
            return table_h(prow, wd, 8.6) + 6 * mm
        head(c, "Model, nominal loss case (airspeed_pair.md)", x, y_top - 1 * mm, GREY, 9)
        return table(c, prow, wd, x, y_top - 4 * mm, fs=8.6)
    test_page(d, "T6", "BMP280 PAIR INSTALLED: LEAK + STEPS", "T6 steps 2 and 3 - the pair is the airspeed sensor", img=TIMG / "t_pair.png", lw=150 * mm,
              under=t6_under,
              blocks=[("setup", ["Pod glued (X 32-66 mm; its cavity X 35-63 mm covers the tap at X 57 mm). U10 on the +Y box wall above the cable hole. "
                                 "Box closed and taped, lid on."]),
                      ("do", ["<b>duty 100</b>: dp ~24 Pa (model).",
                              "Press a finger over the P12 plug, then on a seam: watch dp.",
                              "Fan off: watch dp after the rotor stops.",
                              "Brackets at 30 / 60 / 100 % duty: v_dp and rpm for each."]),
                      ("pass", ["Finger test: dp changes by <b>&lt;= 0.5 Pa</b>.", "Fan off: dp back to <b>0 ± 0.3 Pa</b> within 10 s of the rotor stopping.",
                                "v_dp rises with rpm; <b>v_dp / rpm constant within 5 %</b> above 30 % duty."]),
                      ("warn", ["A leak into the box or the pod shows as a lower, drifting dp."]),
                      ("note", ["Reference borrowed (anemometer, Pitot + manometer)? DP_K = dp / (0.5 rho v_ref²); set DP_K in the firmware and in the logger "
                                "(wind_tunnel_logger.DP_K). Now 1.05 (model 1.023-1.130: the high-loss case would read 3.8 % high, the low 1.3 % low)."])])

    # ------------------------------------------------------------------ T1
    t1 = [["hx_raw, 10 Hz rows", "Model", "PASS", "If it fails"],
          ["SD of samples, fan off", "25 counts", "<= 40 counts", "check the HX711 5 V (LM2596 ripple); twist the cell leads; HX711 away from 12 V wires"],
          ["SD, fan on 100 % (slow trend removed)", "26 counts", "<= 60 counts (cube at 4 m/s: SNR >= 5 per sample)",
           "60-300: use the 2.5 s rolling mean; > 300: foam under P03 / P13, check the fan screws and rubber washers"],
          ["zero wander, fan off 10 min: rms of the ten 1 min means about their line", "6 counts (95 % < 11.4)", "<= 15 counts",
           "longer warm-up; shield the box from draughts; shorter off / on / off steps"],
          ["zero shift on -> off: mean of the 2 min off after a 2 min run minus the 2 min before", "15 ± 18 counts (95 % < 45)", "<= 50 counts",
           "box leak (air jet at the sting hole): reseal seams, cable hole, saddle holes"],
          ["noise in the T3 sweep, every step from 4 m/s (~58 % duty)", "25-26 counts", "<= 60 counts",
           "resonance (sting / model ~200-300 Hz, blade pass): foam under P03 / P13; is the sting glued?"],
          ["paper strip at both stops, before + after", "slides", "slides freely", "re-set the stops (Assembly C6)"]]

    def t1_under(c, x, y_top, w):
        wd = [w * 0.25, w * 0.15, w * 0.2, w * 0.4]
        if c is None:
            return table_h(t1, wd, 8.2)
        return table(c, t1, wd, x, y_top, fs=8.2, head=GREEN)
    c = d.page("HX711 + LOAD CELL NOISE, FAN OFF AND ON", "counts only - no calibration needed yet", band=TEAL, big="T1",
               bookmark="T1  HX711 + load cell noise")
    th = t1_under(None, 10 * mm, 0, 190 * mm)
    image_fit(c, TIMG / "t_balance.png", 10 * mm, BOT + th + 4 * mm, 190 * mm, TOP - BOT - th - 4 * mm, align="l")
    t1_under(c, 10 * mm, BOT + th, 190 * mm)
    right_column(c, [("setup", ["Balance closed, lid on, end gaps taped, cable hole sealed, cube on the sting. Warm-up 15 min."]),
                     ("do", ["Paper test at both stops.", "Fan off: log 10 min (logger --plot).", "<b>duty 100</b> 2 min, off 2 min.",
                             "Same at <b>duty 50</b>.", "Paper test again."]),
                     ("pass", ["Every row of the table: PASS column."]),
                     ("fail", ["Fan-on noise still &gt; 300 counts after the fixes: only the 13.7 mm cube or flat plate, 60 s segments or an LCD "
                               "moving average are allowed. The air path is not changed."])],
                 206 * mm, PW - 216 * mm)

    # ------------------------------------------------------------------ T2
    t2 = [["Quantity", "Model", "PASS"],
          ["slope k (counts per N)", "219 000 x label mV/V (1.0 mV/V until read)", "within ±15 % of the label value"],
          ["residual of every point from the line", "1 s mean SD 8 counts = 0.004 g", "<= 45 counts (0.02 g)"],
          ["(up - down) / 2: pulley friction", "0.06 x load + 0.03 g", "<= 0.06 g + 12 % of the load"],
          ["smallest step 0.1 g (215 counts)", "SNR 27 on 1 s means", "resolved, SNR >= 8"],
          ["k repeatability over 3 cycles", "-", "<= 1 %"]]

    def t2_under(c, x, y_top, w):
        wd = [w * 0.34, w * 0.36, w * 0.30]
        if c is None:
            return table_h(t2, wd, 8.4)
        return table(c, t2, wd, x, y_top, fs=8.4, head=GREEN)
    test_page(d, "T2", "FORCE CALIBRATION IN PLACE", "lid OFF, fan OFF - known masses pull the model downstream over a pulley", img=TIMG / "t_cal.png",
              lw=150 * mm, under=t2_under,
              blocks=[("setup", ["P14 bracket, P15 pulley, 20 mm of Ø2 mm rod (axle), sewing thread, light hook, masses 0.1-5 g "
                                 "(or wire / washers weighed on a 0.01 g scale)."]),
                      ("do", ["Press the axle into P14; slide P15 on: it must spin freely.",
                              "Lay P14 across the wall tops at X ~355 mm, lips inside: pulley groove top = model height (Z 120 mm).",
                              "Thread from the model centre straight downstream (+X) over the pulley; hang the hook. <b>tare</b>.",
                              "0.1, 0.2, 0.5, 1, 2, 5 g, then back down to 0; 10 s per point after 3 s settling; 3 cycles.",
                              "Average each up / down pair (cancels friction). Fit counts = k F + c, F = m g. Type <b>cal &lt;k&gt;</b>: "
                              "force is then in N (6 decimals)."]),
                      ("pass", ["Every row of the table below the picture."]),
                      ("warn", ["The thread must leave the model level, along +X.", "Hook + mass under ~20 mm tall: the axle is only 25 mm above the floor."])])

    # ------------------------------------------------------------------ T3
    t3 = [["Logged column", "Model", "PASS"],
          ["rpm at 6 % / 100 %", "625 / 3000 (±10 %)", "560-690 / 2700-3300; rises every step; up and down within 2 %"],
          ["rpm change per step", "253 rpm per 10 %", ">= 3 x the 1 s rpm scatter"],
          ["fan_mA", "8 stopped, 19 at 10 %, 300 at 100 %", "rises every step; <= 330 mA at 100 %; step >= 0.3 mA"],
          ["fan_mW", "3.45 W at 100 %", "step >= 6 mW"],
          ["fan_V at 100 %", "11.5 V (after the 1N5822)", ">= 10.6 V, never NO_12V"],
          ["acc_rms_g: 0 % / 100 %", "7.4 mg / 31 mg", "<= 12 mg / <= 100 mg (else fan screws, blade damage)"],
          ["rpm at duty 0", "0 (P12 Pro stops below ~5 %)", "reads 0; note the spin-down time from 100 %"]]

    def t3_under(c, x, y_top, w):
        wd = [w * 0.24, w * 0.31, w * 0.45]
        if c is None:
            return table_h(t3, wd, 8.2)
        return table(c, t3, wd, x, y_top, fs=8.2, head=GREEN)
    test_page(d, "T3", "PWM SWEEP 6-100 %", "rpm, fan current, vibration at every duty step", img=TIMG / "t3_model.png", lw=150 * mm, under=t3_under,
              blocks=[("do", ["Logger running.", "<b>duty 6</b>, then 10, 20 ... 100, then back down; 30 s per step.",
                              "Average the last 27 s of each step (reduce_bracketed.py is for the drag runs).",
                              "After 100 %: time the spin-down to 0 rpm. Every fan-off segment starts after it "
                              "(reduce_bracketed.py --off-rpm0-s, default 2 s)."]),
                      ("pass", ["Every row of the table below the chart."]),
                      ("note", ["The MPU6050 stays at its noise floor below ~1500 rpm (40 % duty): small steps there are not a fault.",
                                "It is sampled at 100 Hz: at 3000 rpm the fan's 50 Hz sits at Nyquist, so single 1 s values scatter. Compare 30 s averages."])])

    # ------------------------------------------------------------------ T5
    test_page(d, "T5", "AMBIENT NTC: 2-POINT CALIBRATION", "the NTC gives the air temperature for the density", img=TIMG / "t_ntc.png", lw=150 * mm,
              blocks=[("setup", ["Bead in its P06 collar position next to a reference thermometer (±0.2 °C or better), out of direct sun."]),
                      ("do", ["Point 1: room air, <b>duty 50</b>; read 2 min after it settles.",
                              "Point 2: ~40 °C (hair dryer at a distance, or bead + reference in a sealed plastic bag in warm water); 2 min after it settles.",
                              "Fit the firmware's beta equation to both points: NTC_R25 (offset), NTC_BETA (slope) in the sketch. Re-flash (F1).",
                              "Check at a third temperature."]),
                      ("pass", ["Third point within <b>0.3 °C</b>.", "Fan off -> on: reading changes by <b>&lt;= 0.15 °C</b> (self-heating; model -0.075 °C)."])],
              below=[("note", ["Uncalibrated it can be off by ±4.9 °C (worst case; 95 % within ±3.0 °C): that is why it is calibrated.",
                               "It does not follow the duty: it is the density sensor, not a speed sensor. The heated probe stays HOLD."])])

    ic_page(d)

    # ------------------------------------------------------------------ R1 test matrix
    m = [["Run", "Model", "Duty steps", "Repeats", "Purpose"],
         ["A", "none: sting alone (34 mm in the flow)", "30, 40, 50, 60, 70, 80, 90, 100 %", "3", "sting tare vs speed"],
         ["B", "cube 12 mm (P04)", "same", "3", "drag vs speed"],
         ["C", "sphere Ø13.54 mm (P05)", "same", "3", "same frontal area, other shape"],
         ["D", "sting alone; BMP280 pair", "same", "3", "v_dp vs rpm; Logger/speed_cal.csv from the v_dp means"]]
    c = d.page("TEST MATRIX: RUNS A-D", "every point is an off / on / off bracket", band=RUNB, big="R1", bookmark="R1  Test matrix")
    lw = 150 * mm
    th = table_h(m, [12 * mm, 44 * mm, 36 * mm, 15 * mm, 43 * mm], 8.4)
    table(c, m, [12 * mm, 44 * mm, 36 * mm, 15 * mm, 43 * mm], 10 * mm, BOT + th, fs=8.4, head=RUNB)
    pw_ = lw / 3
    for k, (nm, t) in enumerate((("t_run_sting", "A / D: sting alone"), ("t_run_cube", "B: cube 12 mm"), ("t_run_sphere", "C: sphere Ø13.54 mm"))):
        x = 10 * mm + k * pw_
        image_fit(c, TIMG / (nm + ".png"), x + 2 * mm, TOP - 62 * mm, pw_ - 4 * mm, 60 * mm)
        c.setFillColor(RUNB)
        c.setFont(FK, 10)
        c.drawCentredString(x + pw_ / 2, TOP - 67 * mm, t)
    bracket_picture(c, 10 * mm, BOT + th + 5 * mm, lw, TOP - 72 * mm - (BOT + th + 5 * mm))
    right_column(c, [("do", ["R0 checklist; warm up 15 min; tape the lid end gaps.",
                             "Log at 10 Hz. Each duty: 30 s off, 30 s on, 30 s off. The next step's 'off before' can be the previous 'off after'.",
                             "Each run at 30-100 % in 10 % steps, 3 repeats.",
                             "Swap models with the fan off and the lid off (cube or sphere slides onto the sting).",
                             "After each run: reduce_bracketed.py (R2)."]),
                     ("note", ["Below 30 % (~2.5 m/s) the cube is under ~120 counts: log it, report no Cd there.",
                               "Sphere ~0.43 x the cube's drag: use 60 s segments below ~2.5 m/s.",
                               "Expected: cube 307 counts (1.40 mN) at 4 m/s, 755 counts at 6.27 m/s; 5 m/s at about 77 % duty.",
                               "Run D builds the fallback rpm -> m/s file (if U10 ever fails)."])],
                 166 * mm, PW - 176 * mm)

    # ------------------------------------------------------------------ R2 data reduction
    c = d.page("FROM THE LOG TO Cd", "one row per step, zero-corrected, then the model's drag coefficient", band=RUNB, big="R2",
               bookmark="R2  From the log to Cd")
    bracket_picture(c, 10 * mm, 98 * mm, 150 * mm, TOP - 98 * mm)
    c.setFillColor(PALE_B)
    c.roundRect(10 * mm, BOT, 150 * mm, 80 * mm, 3 * mm, stroke=0, fill=1)
    head(c, "The formulas", 15 * mm, BOT + 72 * mm, NAVY, 11.5)
    fx = 15 * mm
    lines = [("F_model = F(model + sting) - (29 / 34) x F(sting alone)", "same duty; 29 mm of sting in the flow with a model on, 34 mm alone"),
             ("rho = p / (287.05 x T_K)", "p = p_Pa (U5); T = calibrated NTC (T5, ±0.3 °C)"),
             ("V = v_dp_mps of the same step", "speed_cal.csv only as a fallback"),
             ("Cd = 2 F_model / (rho V² A)", "A = 144 mm² = 1.44e-4 m² for both models (measure the prints)")]
    for i, (f_, s_) in enumerate(lines):
        yy = BOT + 60 * mm - i * 14 * mm
        c.setFillColor(INK)
        c.setFont(FM, 10.5)
        c.drawString(fx, yy, f_)
        c.setFillColor(GREY)
        c.setFont(F, 8.8)
        c.drawString(fx, yy - 5 * mm, s_)
    right_column(c, [("do", ["<font name=\"Mono\" size=\"8.5\">python Logger/reduce_bracketed.py data/raw_*.csv --speed-cal Logger/speed_cal.csv</font>: "
                             "one row per step = on mean minus the zero interpolated between the two off segments; SD, SE (from 3 s block means), "
                             "duty, rpm, fan mW, rho, V.",
                             "Report the larger of that SE and the scatter of the 3 repeats.",
                             "Subtract the sting (formula 1); give that term a 5 % uncertainty (interference).",
                             "Recompute rho with the NTC temperature: the firmware's rho column uses the BMP280 T.",
                             "Correct the blockage: uncorrected Cd reads ~2.4 % high (cube + sting block 4.12 % of the section)."]),
                     ("note", ["Off rows count only after rpm has been 0 for 2 s (fan coasting); the first 3 s of every segment are dropped.",
                               "U5 in the pod reads ~7 Pa under the room at 100 %: negligible for rho."])],
                 166 * mm, PW - 176 * mm)

    # ------------------------------------------------------------------ R3 uncertainty
    u = [["Term (1 sigma)", "Model value", "From"],
         ["u_F / F, force precision", "2.0 % at 4 m/s, 0.9 % at 6 m/s (cube); 4.6 % / 2.1 % (sphere)", "HX711 noise + drift, bracketed"],
         ["sting tare", "5 % of the subtracted sting drag (~2.2 % of cube drag)", "interference, assumed"],
         ["u_V / V (counts twice)", "~4.5 % from the BMP280 pair (DP_K ±4 %, floor tap 1.5 %, noise < 1 %)", "T6; 1.5 % with a borrowed Pitot / hot-wire"],
         ["blockage", "correct ~2.4 %, keep 1.2 %", "cube + sting 4.12 % of the section"],
         ["u_rho / rho", "0.2 %", "BMP280 ±1 hPa, ±1 °C"],
         ["u_A / A", "1.0 %", "12 ± 0.1 mm print"],
         ["u_k / k", "0.7 %", "T2 calibration"]]
    e = [["duty", "rpm", "V (m/s)", "dp (Pa)", "cube (counts)", "cube (mN)", "sphere (mN)", "sting (mN)"]]
    for s in CHAIN["steps"][1:]:
        e.append(["%d %%" % s["duty_pct"], "%d" % round(s["rpm"]), "%.2f" % s["V_mps"]["nominal"], "%.2f" % s["airspeed_pair"]["dp_Pa"],
                  "%d" % round(s["cube 12"]["counts"]), "%.3f" % (s["cube 12"]["F_N"] * 1e3), "%.3f" % (s["sphere 13.54"]["F_N"] * 1e3),
                  "%.3f" % (s["sting alone"]["F_N"] * 1e3)])
    c = d.page("UNCERTAINTY AND WHAT TO REPORT", "u_Cd / Cd = sqrt( (u_F/F)² + (u_rho/rho)² + (2 u_V/V)² + (u_A/A)² + (u_k/k)² )", band=RUNB, big="R3",
               bookmark="R3  Uncertainty and what to report")
    h1 = table(c, u, [42 * mm, 72 * mm, 48 * mm], 10 * mm, TOP, fs=8.8, head=RUNB)
    head(c, "Expected per duty step (model, nominal loss case)", 10 * mm, TOP - h1 - 7 * mm, GREY, 9.5)
    table(c, e, [17 * mm, 17 * mm, 19 * mm, 19 * mm, 22 * mm, 22 * mm, 23 * mm, 23 * mm], 10 * mm, TOP - h1 - 10 * mm, fs=8.8, head=GREY)
    right_column(c, [("pass", ["<b>Cube Cd: about ±19 % (k = 2) at 4-6.3 m/s</b> with the pair as the speed reference (±25 % from about 2.25 m/s). "
                               "Mostly DP_K.",
                               "<b>Sphere:</b> about ±21-23 %; its drag is about the same as the sting's, so more repeats help.",
                               "<b>Cube vs sphere at the SAME duty</b> (Cd ratio) does not depend on DP_K: ~±5-10 % (force terms only)."]),
                     ("do", ["Report Cd only where its uncertainty is stated; use your measured T1-T4 numbers, not the model ones.",
                             "Plot Cd vs V with the band; add the cube / sphere ratio per duty.",
                             "With a borrowed Pitot / hot-wire (DP_K fitted, T6) the cube reaches ±10 % from about 3.4 m/s."]),
                     ("note", ["T2 loads at the model height (Z 120 mm); the sting tare acts lower (~Z 100 mm). Any cell torsion effect is inside the "
                               "5 % sting-tare allowance."])],
                 180 * mm, PW - 190 * mm)

    # ------------------------------------------------------------------ done
    c = d.page("TESTS DONE", "store the parts, keep the data, write it up", band=GREEN, bookmark="Tests done")
    image_fit(c, TIMG / "t_tunnel.png", 10 * mm, BOT, 160 * mm, TOP - BOT)
    right_column(c, [("do", ["Fan off, SW1 OFF, then unplug the USB.",
                             "Store the sphere P05, pulley bracket P14 and pulley P15 on the base (positions: Assembly Manual page B2).",
                             "Keep data/raw_*.csv and the *_steps.csv from reduce_bracketed.py with the date and the run letter.",
                             "Photos: hold a sheet of black card behind one side wall for contrast (nothing is painted)."]),
                     ("note", ["Full method and numbers: 99_Source_Files/Calibration_and_Data/Calibration_and_Uncertainty.md, airspeed_pair.md, measurement_chain.md.",
                               "Firmware and logger: 05_Firmware_and_Logger/README.md.",
                               "The firmware logic ran on a simulated ESP32 (06_Simulations/3_Wokwi_firmware, R3.1); the R3.2 airspeed-pair mocks are "
                               "written but not run yet."])],
                 176 * mm, PW - 186 * mm)
    d.save()
    print("->", OUT, d.n, "pages")
    return d


if __name__ == "__main__":
    if "--render" in sys.argv:
        render_pictures()
        charts()
    elif "--charts" in sys.argv:
        charts()
    build()
