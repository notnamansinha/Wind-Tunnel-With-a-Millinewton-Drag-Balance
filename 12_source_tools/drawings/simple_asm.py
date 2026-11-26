"""Simple assembly sheets for R3.2 (data-driven from tunnel_spec.json + paper_design.json).

R3.2: no Fusion renders are used any more. Every assembly picture is a hidden-line projection of the spec
instances (spec_hlr.py), so the sheets show the R3.2 design: no wire fan guard, the sealed P10 pod on the +Y
settling wall at X 32-66 mm over the Ø2 mm tap in M08, and the second BMP280 (U10) inside the balance box.
R3.2 items are drawn in purple. Every dimension label carries "mm"."""
import json
import math
from pathlib import Path

import numpy as np

import spec_hlr
from sheetlib import Sheet, fmt, mm, INK, GREY, HOLDC

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
PD = json.loads((ROOT / "design" / "paper_design.json").read_text(encoding="utf-8"))
SM = SPEC["summary"]
ST, SZ = SM["stations"], SM["sizes"]
CELL = SM["cell"]
BLUE = "#1d4f91"
R32 = "#7b1fa2"            # R3.2 changes (pod, tap, U10)
_LAS = json.loads((ROOT / "Laser_Cutting" / "laser_summary.json").read_text(encoding="utf-8"))
STATUS = "R3.2 - follows the KTH thesis method"
INSTS = spec_hlr.assembly(SPEC)


def inst(prefix):
    return next(i for i in INSTS if i.name.startswith(prefix))


POD, U5, U10 = inst("P10"), inst("R14 BMP280 module"), inst("R14 BMP280 #2")
M08P = inst("M08 Settling side +Y")
TAP = next(h for h in SPEC["parts"]["M08"]["holes"] if "tap" in h.get("note", "").lower())
TAP_W = M08P.to_world(np.array([[TAP["c"][0], TAP["c"][1], 0.0]]))[0]       # tap centre on the +Y wall (inside face)
NEW32 = {id(POD), id(U5), id(U10)}


def is_new(i):
    return id(i) in NEW32


# ====================================================================== hidden-line view placed on paper
class HView:
    """Spec hidden-line projection placed on paper at a scale (paper mm per model mm) or fitted into a box.
    API like the old Fusion Render: place(sh, x, y), P(world point) -> paper point, w, h, scale."""

    def __init__(self, right, up, insts=None, scale=None, fit=None, step=None, hidden_for=None, only=None, occluders=None, window=None):
        self.right = np.asarray(right, float) / np.linalg.norm(right)
        self.up = np.asarray(up, float) / np.linalg.norm(up)
        insts = INSTS if insts is None else insts
        self.res, (lo, hi) = spec_hlr.project(insts, self.right, self.up, step=step, occluders=occluders, hidden_for=hidden_for, only=only)
        if window is not None:
            lo, hi = np.array(window[:2], float), np.array(window[2:], float)
        self.window = window
        self.lo, self.hi = lo, hi
        span = np.maximum(hi - lo, 1e-6)
        self.k = scale if scale is not None else min(fit[0] / span[0], fit[1] / span[1])
        self.scale = self.k
        self.w, self.h = span[0] * self.k, span[1] * self.k

    def at(self, x, y):
        self.x, self.y = x, y
        return self

    def q(self, p2):
        return (self.x + (p2[0] - self.lo[0]) * self.k, self.y + (p2[1] - self.lo[1]) * self.k)

    def P(self, p):
        p = np.asarray(p, float)
        return self.q((p @ self.right, p @ self.up))

    def place(self, sh, x, y, lw=0.3, hid_lw=0.13, hid_color="#9a9a9a"):
        self.at(x, y)
        clip = (x, y, x + self.w, y + self.h) if self.window is not None else None
        for ins, V, H in self.res:
            new = is_new(ins)
            sh.lines([[self.q(p) for p in pl] for pl in H], lw=hid_lw if not new else 0.2, color=R32 if new else hid_color, dashed=True, z=2, clip=clip)
            sh.lines([[self.q(p) for p in pl] for pl in V], lw=lw if not new else lw + 0.1, color=R32 if new else INK, z=3, clip=clip)
        return self


def base_sheet(title, dwg, sheet, scale="as shown"):
    sh = Sheet()
    sh.frame()
    sh.title_block({"title": title, "id": dwg, "material": "see parts list", "qty": "1 tunnel", "status": STATUS, "scale": scale, "sheet": sheet})
    return sh


def legend_r32(sh, x, y):
    sh.line((x, y + 0.8), (x + 8, y + 0.8), lw=0.45, color=R32)
    sh.text(x + 10, y, "purple = R3.2: sealed P10 pod over the Ø2 mm tap in M08, BMP280 #2 (U10) in the balance box", h=2.2, color=R32)


# ====================================================================== sheets
def cover(pdf, index, sheet):
    sh = base_sheet("Cover - how to use these drawings", "ENR206-R32-000", sheet)
    sh.text(20, 268, "ENR206 Desktop Suction Wind Tunnel - R3.2", h=7.5, weight="bold")
    sh.text(20, 259, "Simple build drawings. Sizes follow the KTH thesis method with our 120 mm fan.", h=3.6)
    lines = ["1. Start with sheet 2 (whole tunnel) and sheet 3 (exploded) to see how it goes together.",
             "2. Each part has its own sheet: front, top and side views + a 3D view + 'how to make it'.",
             "3. Flat parts: laser-cut from the DXF named on the sheet (the shop gets ENR206_R3.2_LASER_READY_TO_CUT.zip).",
             "4. Printed parts: STL / 3MF in 03_3D_Printing/Released. Status: MAKE = cut / print it, BUY / OWNED = get it, HOLD = wait.",
             "5. Red text = HOLD: waits for the owned part to be measured. Do not make it yet.",
             "6. ALL DIMENSIONS IN MILLIMETRES (mm). Air flows left -> right in every side view."]
    y = 244
    for l in lines:
        sh.text(22, y, l, h=3.0)
        y -= 6
    sh.text(20, 200, "KEY SIZES (from the thesis equations)", h=3.2, weight="bold")
    rows = [["Test section", "%g x %g mm inside, %g mm long" % (SZ["A"], SZ["A"], SZ["L_TS"]), "eq. 20-21 (Ø117 mm fan bore, delta %.2f)" % PD["fan_section"]["delta_on_bore"]],
            ["Settling chamber", "%g x %g mm, %g mm long" % (SZ["H"], SZ["H"], SZ["L_SET"]), "eq. 1, 31"],
            ["Contraction", "%g -> %g mm over %.1f mm (12 deg)" % (SZ["H"], SZ["A"], SZ["L_CON"]), "eq. 1-3, CR 4"],
            ["Straw honeycomb", "%d straws x %d mm fill the duct, porosity %.3f" % (PD["honeycomb"]["cells_square_packing"], SZ["L_HC"], PD["honeycomb"]["beta_porosity"]), "eq. 4, 14-16"],
            ["Diffuser", "%g -> %.1f mm over %.1f mm (5 deg)" % (SZ["A"], SZ["B"], SZ["L_DIF"]), "eq. 18-19, AR 2"],
            ["Fan", "P12 Pro 120 mm: %.2f m/s full speed (best est.)" % PD["fan_check"]["operating_point_100pct"]["v_test_mps"], "fan check, 3 loss cases"]]
    sh.table(20, 194, ["PART OF TUNNEL", "SIZE", "WHERE IT COMES FROM"], rows, [42, 88, 62], h=2.4, row_h=5.0)
    sh.text(20, 152, "WHAT CHANGED IN R3.2 (drawn on these sheets)", h=3.2, weight="bold", color=R32)
    ch = ["Airspeed without an anemometer: two BMP280 (2-pack). U5 (0x76) in the sealed P10 pod, U10 (0x77) in the balance box.",
          "M08 settling-chamber sides: Ø2 mm static-pressure tap at X %s mm, Z %s mm + engraved \"FLOW ->\" (both copies; tape the -Y one)."
          % (fmt(TAP_W[0]), fmt(TAP_W[2])),
          "P10 is now a sealed pod 34 x 12 x 28 mm glued airtight on the +Y settling wall at X %s-%s mm (its cavity covers the tap)."
          % (fmt(POD.wlo[0]), fmt(POD.whi[0])),
          "U10 sits on the +Y balance-box wall (X %s-%s mm, Z %s-%s mm) and sees the test-section static pressure through the Ø8 mm sting hole."
          % (fmt(U10.wlo[0]), fmt(U10.whi[0]), fmt(U10.wlo[2]), fmt(U10.whi[2])),
          "No wire fan guard (R02 removed): fan on 4 x M4 x 35 mm. No foam gasket: every flange bolted dry, 32 x M3 x 12 mm, seams taped."]
    y = 145
    for l in ch:
        sh.text(22, y, "- " + l, h=2.45, color=R32 if "P10" in l or "U10" in l or "tap" in l else INK)
        y -= 5.0
    sh.text(262, 270, "SHEET INDEX", h=3.2, weight="bold")
    y = 264
    step = min(4.15, (y - 62.0) / max(len(index) - 1, 1))      # all sheets above the units note
    for no, title in index:
        sh.text(262, y, "%3s" % no, h=2.2)
        sh.text(272, y, title[:56], h=2.2, color=R32 if title.startswith(("M08", "P10")) or "U5" in title or "P10 pod" in title else INK)
        y -= step
    sh.save(pdf)


def _hidden_interesting(i):
    return i.group == "Force balance" or i.pid in ("P10", "R14", "P04", "R19")


def overall(pdf, sheet):
    s = 1 / 3
    sh = base_sheet("Whole tunnel - side and top views", "ENR206-R32-GA", sheet, scale="1:3")
    fr = HView((1, 0, 0), (0, 0, 1), scale=s, step=0.9, hidden_for=_hidden_interesting)
    fr.place(sh, 57, 172)
    tp = HView((1, 0, 0), (0, 1, 0), scale=s, step=0.9, hidden_for=lambda i: i.pid in ("P10", "R14", "R03", "R04"))
    tp.at(57, 62)
    dx = fr.P((0, 0, 0))[0] - tp.P((0, 0, 0))[0]
    tp.place(sh, 57 + dx, 62)
    ztop = SZ["ZC"] + SZ["H"] / 2 + 3 + 15
    T = SZ["T"]
    marks = [("settling", ST["set_in"] + T, ST["J1"] - T), ("contraction", ST["con_w0"], ST["con_w1"]), ("test section", ST["ts_w0"], ST["ts_w1"]),
             ("diffuser", ST["dif_w0"], ST["dif_w1"]), ("fan", ST["fan_in"], ST["fan_out"])]
    for i, (nm, a, b) in enumerate(marks):
        sh.dim(fr.P((a, 0, ztop)), fr.P((b, 0, ztop)), 8, label="%s %s mm" % (nm, fmt(round(b - a, 1))) if b - a > 60 else "%.0f mm" % (b - a), kind="h", h=2.4, color=BLUE)
    sh.text(fr.P((ST["set_in"], 0, ztop))[0], fr.P((0, 0, ztop))[1] + 13, "blue = duct wall lengths from the thesis equations; + one 3 mm flange at each end of every section",
            h=2.2, color=BLUE)
    sh.dim(fr.P((SM["base"]["x"][0], 0, -6)), fr.P((SM["base"]["x"][1], 0, -6)), -10, value=SM["base"]["x"][1] - SM["base"]["x"][0], kind="h", h=3.0)
    zmax = SM["overall_mm"]["z"][1]
    sh.dim(fr.P((SM["base"]["x"][0], 0, -6)), fr.P((SM["base"]["x"][0], 0, zmax)), 12, label="%g mm overall" % (zmax + 6), kind="v", h=3.0)
    sh.dim(fr.P((SM["base"]["x"][0], 0, 0)), fr.P((SM["base"]["x"][0], 0, SZ["ZC"])), 5, label="centre %g mm" % SZ["ZC"], kind="v", h=2.5)
    sh.dim(fr.P((ST["ts_w0"], 0, SZ["ZC"] - SZ["A"] / 2)), fr.P((ST["ts_w0"], 0, SZ["ZC"] + SZ["A"] / 2)), -6, label="%g mm inside" % SZ["A"], kind="v", h=2.4, color=BLUE)
    sh.dim(fr.P((ST["con_w0"], 0, SZ["ZC"] - SZ["H"] / 2)), fr.P((ST["con_w0"], 0, SZ["ZC"] + SZ["H"] / 2)), -6, label="%g mm inside" % SZ["H"], kind="v", h=2.4, color=BLUE)
    sh.dim(fr.P((ST["dif_w1"], 0, SZ["ZC"] - SZ["B"] / 2)), fr.P((ST["dif_w1"], 0, SZ["ZC"] + SZ["B"] / 2)), 6, label="%.1f mm inside" % SZ["B"], kind="v", h=2.4, color=BLUE)
    a = fr.P((ST["model"], 0, SZ["ZC"]))
    sh.leader(a, (fr.x + fr.w + 6, a[1] - 12), "model (cube 12 mm) on the sting, X %.1f mm" % ST["model"], h=2.5, ha="left")
    a = fr.P((TAP_W[0], -73, TAP_W[2]))
    sh.leader(a, (44, a[1] + 28), "Ø2 mm tap in M08\nX %s mm, Z %s mm\n(-Y copy: taped\nover outside)" % (fmt(TAP_W[0]), fmt(TAP_W[2])),
              h=2.0, color=R32, ha="right")
    a = fr.P(((U10.wlo[0] + U10.whi[0]) / 2, 0, U10.whi[2]))
    sh.leader(a, (fr.x + fr.w + 6, a[1] - 4), "U10 BMP280 #2 (0x77) in the sealed balance box (dashed)", h=2.3, color=R32, ha="left")
    sh.text(fr.x, fr.y + fr.h + 20, "SIDE VIEW (from -Y)   air flows left -> right", h=3.0, weight="bold")
    sh.dim(tp.P((SM["base"]["x"][0], SM["base"]["y"][0], 0)), tp.P((SM["base"]["x"][0], SM["base"]["y"][1], 0)), 10, value=SM["base"]["y"][1] - SM["base"]["y"][0], kind="v", h=3.0)
    # R3.2: the pod position on the +Y settling wall
    yp = POD.whi[1]
    sh.dim(tp.P((0, yp, 0)), tp.P((POD.wlo[0], yp, 0)), 6, value=POD.wlo[0], kind="h", h=2.2, color=R32)
    sh.dim(tp.P((POD.wlo[0], yp, 0)), tp.P((POD.whi[0], yp, 0)), 6, value=POD.whi[0] - POD.wlo[0], kind="h", h=2.2, color=R32)
    a = tp.P(((POD.wlo[0] + POD.whi[0]) / 2, POD.wlo[1], 0))
    sh.leader(tp.P(((POD.wlo[0] + POD.whi[0]) / 2, (POD.wlo[1] + POD.whi[1]) / 2, 0)), (44, a[1] - 14),
              "P10 sealed pod\n(U5 inside), +Y wall,\nX %s-%s mm, over the\nØ2 mm tap at X %s mm" % (fmt(POD.wlo[0]), fmt(POD.whi[0]), fmt(TAP_W[0])),
              h=2.0, color=R32, ha="right")
    sh.text(tp.x, tp.y - 12, "TOP VIEW (from +Z)   electronics on the +Y side, control panel at the edge", h=3.0, weight="bold")
    legend_r32(sh, 15, 22)
    sh.text(15, 16, "Hidden-line views computed from tunnel_spec.json (R3.2). Hidden edges dashed only for the balance, model, straws and sensors.", h=2.2, color="#555555")
    sh.save(pdf)


EXPLODE = {"Settling chamber": (-150, 0, 0), "Contraction": (-75, 0, 0), "Test section": (0, 0, 0), "Diffuser": (75, 0, 0),
           "Fan stack": (150, 0, 0), "Base and supports": (0, 0, -150), "Electronics": (0, 0, -150), "Force balance": (0, -170, -60)}
LIFT = {"M15": (0, 0, 70), "P06": (0, 0, 95), "P12": (0, 0, 95), "R17": (0, 0, 110), "R18": (0, 0, 110), "P10": (0, 0, 120), "R01": (60, 0, 0)}


def exploded(pdf, sheet):
    sh = base_sheet("Exploded assembly with item balloons", "ENR206-R32-EX", sheet, scale="not to scale")
    insts = []
    for it in SPEC["instances"]:
        if it["part"] not in SPEC["parts"]:
            continue
        off = np.array(EXPLODE.get(it["group"], (0, 0, 0)), float)
        if it["part"] in LIFT:
            off = off + LIFT[it["part"]]
        if it["part"] == "R14" and it["group"] == "Settling chamber":     # U5 rides with its pod
            off = off + LIFT["P10"]
        insts.append(spec_hlr.Inst(SPEC["parts"][it["part"]], it["origin"], it["u"], it["v"], it["name"], it["group"], off))
    NEW32.update(id(i) for i in insts if i.pid == "P10" or i.pid == "R14")
    t = np.array([1.0, -1.0, 0.85])
    t /= np.linalg.norm(t)
    right = np.cross([0, 0, 1.0], t)
    right /= np.linalg.norm(right)
    up = np.cross(t, right)
    r = HView(right, up, insts=insts, fit=(300, 222), step=1.4, hidden_for=lambda i: False)
    r.place(sh, 15, 60)
    want = [k for k in sorted({i.pid for i in insts}) if (k[0] in "MP" or k in ("R01", "R03", "R14", "R19", "R20", "R22"))]
    pts = {}
    for k in want:
        ii = [i for i in insts if i.pid == k]
        ins = max(ii, key=lambda i: i.centre() @ up) if k in ("M15",) else ii[0]
        pts[k] = r.P(ins.centre())
    cx, cy = r.x + r.w / 2, r.y + r.h / 2
    order = sorted(want, key=lambda k: math.atan2(pts[k][1] - cy, pts[k][0] - cx))
    n = len(order)
    for i, k in enumerate(order):
        ang = -math.pi + (i + 0.5) * 2 * math.pi / n
        bx = cx + math.cos(ang) * (r.w / 2 + 6)
        by = cy + math.sin(ang) * (r.h / 2 + 4)
        bx = min(max(bx, 18), 316)
        by = min(max(by, 62), 284)
        sh.balloon(pts[k], (bx, by), k, r=3.6, color=R32 if k in ("P10", "R14") else INK)
    rows = [[k, SPEC["parts"][k]["name"][:40], SPEC["qty"].get(k, "")] for k in sorted(want)]
    sh.table(325, 282, ["ITEM", "NAME", "QTY"], rows, [12, 62, 9], h=1.8, row_h=3.55, max_rows=60,
             color_rows={j: R32 for j, row in enumerate(rows) if row[0] in ("P10", "R14")})
    sh.text(15, 51, "Sections separated along the flow axis; lid, probes and the P10 pod lifted; balance dropped toward you, base dropped.", h=2.2)
    sh.text(15, 46.5, "Joints: dry flanges, 32 x M3 x 12 mm bolts, outside seams taped (no gasket). No fan guard (R02 removed in R3.2).", h=2.2)
    sh.text(15, 42, "R14 = BMP280, 2 fitted: U5 in the P10 pod (balloon) and U10 inside the balance box (+Y wall, hidden here - sheets 4 and 5).",
            h=2.2, color=R32)
    sh.save(pdf)


def sensors(pdf, sheet):
    sh = base_sheet("Where the sensors go", "ENR206-R32-SN", sheet, scale="not to scale")
    t = np.array([0.42, 1.0, 0.8])
    t /= np.linalg.norm(t)
    right = np.cross([0, 0, 1.0], t)
    right /= np.linalg.norm(right)
    up = np.cross(t, right)
    sens = ("R03", "R04", "R14", "R15", "R13", "R17", "R18", "P04", "R05")
    r = HView(right, up, fit=(268, 150), step=1.2, hidden_for=lambda i: i.pid in sens)
    r.place(sh, 15, 122)
    pr = SM["probes"]

    def c(prefix):
        return inst(prefix).centre()

    S = [("R03", "Load cell 1 kg (owned)", c("R03"), "under the floor, along Y on its side, fixed end on P03", "drag force"),
         ("P04", "Model (cube 12 mm)", c("P04"), "on the sting, middle of the test section", "-"),
         ("R17", "Ambient NTC", c("R17"), "through the lid, bead 22 mm below it", "air temperature"),
         ("R18", "Heated NTC (HOLD)", c("R18"), "through the lid, bead 22 mm below it", "speed index"),
         ("P12", "Lid port Ø12 mm (plugged)", c("P12"), "lid, above the model - no anemometer in R3.2", "spare port"),
         ("U5", "BMP280 #1 (R14, 0x76)", U5.centre(), "in the sealed P10 pod, +Y settling wall, X %s-%s mm" % (fmt(POD.wlo[0]), fmt(POD.whi[0])),
          "settling static p + T -> density"),
         ("U10", "BMP280 #2 (R14, 0x77)", U10.centre(), "sealed balance box, +Y wall, X %s-%s mm, Z %s-%s mm" % (fmt(U10.wlo[0]), fmt(U10.whi[0]),
                                                                                                                fmt(U10.wlo[2]), fmt(U10.whi[2])),
          "test-section static p (via Ø8 mm sting hole)"),
         ("dp", "Airspeed pair U5 - U10", (U5.centre() + U10.centre()) / 2, "firmware: dp = p_U5 - p_U10 = 1.05 x 0.5 rho v^2", "airspeed v_dp (m/s)"),
         ("R15", "MPU6050", c("R15"), "on the fan saddle", "vibration"),
         ("R13", "INA219", c("R13"), "base, power area", "fan power"),
         ("R01", "Fan + tach", c("R01"), "end of the tunnel (no guard)", "rpm"),
         ("R04", "HX711", c("R04"), "inside the balance box, on the +Y wall", "load-cell amplifier"),
         ("R05", "ESP32 DevKit V1", c("R05"), "breadboard, +Y side", "controller, USB to laptop")]
    OFF = {"R03": (-22, -24), "P04": (16, 26), "R17": (-14, 30), "R18": (14, 34), "P12": (-28, 18), "U5": (22, 24), "U10": (-44, 22),
           "R15": (-18, 12), "R13": (-16, -18), "R01": (-18, 18), "R04": (26, 14), "R05": (20, -22)}
    for i, (pid, name, p, mount, meas) in enumerate(S):
        if pid == "dp":
            continue
        a = r.P(p)
        dx, dy = OFF.get(pid, (14, 16))
        col = HOLDC if "HOLD" in name else (R32 if pid in ("U5", "U10") else INK)
        sh.balloon(a, (a[0] + dx, a[1] + dy), pid, r=3.8, color=col)
    rows = [[pid, name, "%s, %s, %s" % tuple(fmt(v) for v in p) if pid != "dp" else "-", mount, meas] for pid, name, p, mount, meas in S]
    cr = {i: HOLDC for i, row in enumerate(rows) if "HOLD" in row[1]}
    cr.update({i: R32 for i, row in enumerate(rows) if row[0] in ("U5", "U10", "dp")})
    sh.table(15, 116, ["ID", "WHAT", "X, Y, Z (mm)", "WHERE", "MEASURES"], rows, [12, 42, 34, 96, 60], h=2.1, row_h=4.1, color_rows=cr)
    sh.text(15, 283, "Seen from the +Y (electronics) side, from above: air flows RIGHT -> LEFT in this view. Sensors inside parts are dashed.", h=2.6, weight="bold")
    legend_r32(sh, 15, 54)
    sh.text(15, 49, "X, Y, Z = centre of the part (mm): X from the inlet face downstream, Y toward the electronics side, Z up from the base underside.", h=2.2)
    sh.save(pdf)


def details(pdf, sheet):
    sh = base_sheet("Close-ups: balance, lid, inlet, fan, pressure pod", "ENR206-R32-DT", sheet)
    M = ST["model"]
    # ---------------- A: force balance, side view from -Y, near walls removed (cut-away), 1:1
    keepA = [i for i in INSTS if (i.group == "Force balance" and "stored" not in i.name and not i.name.startswith(("M28 Balance box side -Y", "M29", "M30")))
             or i.pid in ("M13", "M02") or i.name.startswith(("M20", "M14 Test side +Y", "M15"))]
    b = HView((1, 0, 0), (0, 0, 1), scale=1.0, only=keepA, occluders=keepA, step=0.35, hidden_for=lambda i: i.pid in ("R03", "R04", "R14", "P08"),
              window=(276, -4, 366, 160))
    b.place(sh, 20, 104)
    sh.text(b.x, b.y - 8, "A - FORCE BALANCE + U10 (side from -Y, 1:1, -Y box wall removed)", h=2.7, weight="bold")
    z0, z1 = CELL["sting"]
    sh.dim(b.P((M - 1, 0, z0)), b.P((M - 1, 0, z1)), -22, label="sting %g mm" % (z1 - z0), kind="v", h=2.4)
    xr = b.x + b.w + 3
    sh.leader(b.P((M + 4, 0, SZ["ZC"] - SZ["A"] / 2 - 1.5)), (xr, b.P((M, 0, 96))[1]), "Ø8 mm floor hole, sting Ø2 mm:\n3 mm gap all round", h=2.2)
    zc = CELL["z_axis"]
    sh.leader(b.P((M + 11, 0, zc + 9)), (xr, b.P((M, 0, zc + 14))[1]), "P08 sting clamp on the free end", h=2.2, color=HOLDC if not (CELL["measured"] or CELL.get("universal")) else INK)
    sh.leader(b.P((M + 17, 0, CELL["z_stop"])), (xr, b.P((M, 0, 40))[1]), "P13 stops: M3, %.1f mm gap +/-X" % CELL["stop_gap_mm"], h=2.2)
    a = b.P(((U10.wlo[0] + U10.whi[0]) / 2, U10.wlo[1], (U10.wlo[2] + U10.whi[2]) / 2))
    sh.leader(a, (xr, a[1] + 2), "U10 BMP280 #2 (0x77) on the +Y M28\nwall, X %s-%s mm, Z %s-%s mm: sees the\ntest-section static pressure through\nthe Ø8 mm sting hole (box sealed)" % (
        fmt(U10.wlo[0]), fmt(U10.whi[0]), fmt(U10.wlo[2]), fmt(U10.whi[2])), h=2.1, color=R32)
    r4 = inst("R04")
    a = b.P((r4.centre()[0], 0, r4.centre()[2]))
    sh.leader(a, (xr, b.P((M, 0, 14))[1]), "HX711 on the +Y M28 wall", h=2.2)
    sh.text(b.x, b.y - 13, "1 kg bar cell along Y on its side (seen end-on): drag bends it in X. Sealed box: S2 / S3 + M30 ends,", h=2.1)
    sh.text(b.x, b.y - 17, "floor + M29 cover, base, M28 sides (+Y; -Y moved to Y -85 mm). Fit U10 BEFORE the M29 cover.", h=2.1)
    # ---------------- B: test section, lid, probe ports (iso)
    t = np.array([1.0, -1.0, 0.9])
    t /= np.linalg.norm(t)
    rgt = np.cross([0, 0, 1.0], t)
    rgt /= np.linalg.norm(rgt)
    upv = np.cross(t, rgt)
    keepB = [i for i in INSTS if i.group == "Test section" or i.name.startswith(("M12 test", "M24", "P04"))]
    l = HView(rgt, upv, only=keepB, occluders=keepB, fit=(112, 76), step=0.5, hidden_for=lambda i: False)
    l.place(sh, 168, 198)
    sh.text(l.x, l.y - 5, "B - TEST SECTION, LID, PROBE PORTS", h=2.7, weight="bold")
    p7 = inst("P07 Lid block -Y X251")
    for k, (p3, txt) in enumerate([((p7.centre()[0], p7.wlo[1], p7.whi[2] - 2), "M3 x 8 mm into a heat-set insert (P07)"),
                                   (inst("P06 Collar ambient").centre(), "R17 ambient port Ø6 mm + P06"),
                                   (inst("P12").centre(), "lid port Ø12 mm + P12 plug (kept in)")]):
        a = l.P(p3)
        sh.leader(a, (l.x + l.w - 2, l.y + l.h - 4 - k * 6), txt, h=2.1, ha="left")
    # ---------------- C: inlet (iso)
    keepC = [i for i in INSTS if i.group == "Settling chamber" and i.pid not in ("P10", "R14")]
    n = HView(rgt, upv, only=keepC, occluders=keepC, fit=(92, 70), step=0.6, hidden_for=lambda i: i.pid in ("R19", "M09", "R20"))
    n.place(sh, 306, 206)
    sh.text(n.x, n.y - 26, "C - INLET: MESH, STRAWS, STOPS", h=2.7, weight="bold")
    hH = SZ["H"] / 2
    for k, (p3, txt) in enumerate([((-1.5, -(hH + 10), SZ["ZC"] + hH + 10), "retainer + inlet mesh"), ((19, -hH, SZ["ZC"] - hH + 8), "straws (38 mm) fill the duct"),
                                   ((SZ["L_HC"] + 1.5, -(hH - 6), SZ["ZC"] - hH + 6), "corner stops (dashed)"), ((ST["J1"], -(hH + 5), SZ["ZC"] - 40), "turbulence screen in J1")]):
        a = n.P(p3)
        sh.leader(a, (n.x + 2 + (k % 2) * 46, n.y - 6 - (k // 2) * 8), txt, h=2.1, ha="left")
    # ---------------- D: fan plate + fan, side 1:2
    keepD = [i for i in INSTS if i.group == "Fan stack" or i.pid in ("M18", "M22", "P09", "R15") or i.name.startswith(("M16", "M17"))]
    f = HView((1, 0, 0), (0, 0, 1), scale=0.5, only=keepD, occluders=keepD, step=0.5, hidden_for=lambda i: False, window=(520, -4, 610, 200))
    f.place(sh, 168, 78)
    sh.text(f.x, f.y - 6, "D - FAN PLATE + FAN (side, 1:2)", h=2.7, weight="bold")
    xf = f.x + f.w + 3
    sh.leader(f.P((ST["fan_in"] + 12, 0, SZ["ZC"] + 52.5)), (xf, f.P((0, 0, 186))[1]),
              "4 x M4 x 35 mm button head + rubber\nwasher + nyloc (heads in the M18\nreliefs). NO fan guard (R3.2).", h=2.1)
    sh.leader(f.P((ST["J4"] + 1.5, 0, SZ["ZC"] + 64)), (xf, f.P((0, 0, 150))[1]), "fan plate M25 bolted to M18\n(8 x M3 x 12 mm, dry, seam taped)", h=2.1)
    sh.leader(f.P((inst("R15").centre()[0], 0, inst("R15").centre()[2])), (xf, f.P((0, 0, 40))[1]), "MPU6050 hot-glued on P09 on saddle S5", h=2.1, color=INK)
    # ---------------- E (R3.2): the P10 pod over the Ø2 mm tap, +Y settling wall seen from +Y, 1:1
    keepE = [i for i in INSTS if i.pid in ("P10", "M06") or i.name.startswith(("M08 Settling side +Y", "R14 BMP280 module", "M05 settling", "M05 contraction"))]
    e = HView((-1, 0, 0), (0, 0, 1), scale=1.0, only=keepE, occluders=keepE, step=0.25, hidden_for=lambda i: i.pid in ("P10", "R14", "M08"),
              window=(-84, 96, 6, 146))
    e.place(sh, 302, 106)
    sh.text(e.x, e.y - 22, "E - R3.2 PRESSURE POD P10 OVER THE Ø2 mm TAP", h=2.7, weight="bold", color=R32)
    sh.text(e.x, e.y - 26.5, "+Y settling wall seen from outside, 1:1 (air flows right -> left)", h=2.1, color=R32)
    zb = 100
    sh.dim(e.P((0, 0, zb)), e.P((POD.wlo[0], 0, zb)), -4, value=POD.wlo[0], kind="h", h=2.2, color=R32)
    sh.dim(e.P((POD.wlo[0], 0, zb)), e.P((POD.whi[0], 0, zb)), -4, value=POD.whi[0] - POD.wlo[0], kind="h", h=2.2, color=R32)
    sh.dim(e.P((POD.whi[0], 0, zb)), e.P((ST["J1"] - 3, 0, zb)), -4, value=ST["J1"] - 3 - POD.whi[0], kind="h", h=2.2, color=R32)
    sh.dim(e.P((0, 0, 140)), e.P((TAP_W[0], 0, 140)), 3, label="tap %s mm" % fmt(TAP_W[0]), kind="h", h=2.2, color=R32)
    sh.dim(e.P((POD.wlo[0], 0, POD.wlo[2])), e.P((POD.wlo[0], 0, POD.whi[2])), -5, value=POD.whi[2] - POD.wlo[2], kind="v", h=2.2, color=R32)
    a = e.P((TAP_W[0], 0, TAP_W[2]))
    sh.leader(a, (e.x - 4, a[1] + 14), "Ø2 mm tap at Z %s mm\n(inside the pod cavity)" % fmt(TAP_W[2]), h=2.1, color=R32, ha="right")
    a = e.P((U5.centre()[0], 0, U5.wlo[2]))
    sh.leader(a, (e.x - 4, a[1] - 8), "U5 BMP280 #1 (0x76)\non foam tape inside", h=2.1, color=R32, ha="right")
    for j, l in enumerate(["Inlet face at the right (X 0 mm), J1 flange at the left.", "Glue a continuous bead all round: AIRTIGHT. Seal the",
                           "Ø4 mm wire hole on top. Tape over the tap on the -Y wall."]):
        sh.text(e.x, e.y - 30.5 - 4 * j, l, h=2.1)
    legend_r32(sh, 15, 22)
    sh.text(15, 16, "Views computed from tunnel_spec.json (R3.2); parts in front of each close-up are left out so the inside can be seen.", h=2.2, color="#555555")
    sh.save(pdf)


EXTRA = [["F01", "M3 x 12 screw + 2 washers + nut (all flange joints, dry: inlet 8, J1 8, J2 4, J3 4, J4 8; upper J2 / J3 bolts head toward the lid)", 32, "steel", "", "owned", "OK"],
         ["F03", "M3 x 10 screw + nut (base splices)", 8, "steel", "", "owned", "OK"],
         ["F04", "M3 x 8 screw + M3 x 6 heat-set insert (lid, acrylic on acrylic)", 4, "steel / brass", "", "owned + bought", "OK"],
         ["F05", "M4 x 35 button-head screw (ISO 7380) + nyloc nut + rubber washer (fan, no guard; M4 x 40 + 2 washers also fits)", 4, "steel", "", "owned", "OK"],
         ["F06", "M3 x 12 screw + washer + nut (balance: P03 4, P13 2, into base M02)", 6, "steel", "", "owned", "OK"],
         ["F07", "Cell screws %s x 12 (2 at each end; thread from the cell - M5 screws are NOT in the owned set)" % CELL["thread_free"], 4, "steel", "", "owned", "OK"],
         ["F08", "M3 x 12 socket-head stop screw + M3 x 6 heat-set insert (overload stops in P13; lock with a drop of nail varnish)", 2, "steel / brass", "", "owned + bought", "OK"],
         ["F09", "M3 x 12 screw + 3 nuts each as 8 mm standoffs (perfboard R24 on the base)", 4, "steel", "", "owned", "OK"],
         ["C08", "Masking / electrical tape (outside seam of every flange joint - no gasket tape; lid seams and end gaps before each run, M29 cover seams, saddle access holes, unused M28 hole)", 1, "", "", "owned", "OK"],
         ["C02", "Solvent acrylic cement (acrylic build) / wood glue (MDF build)", 1, "", "", "owned", "OK"],
         ["C03", "Paper straws 6 x 200 mm, pack of 200 (cut 5 cells of 38 mm each; %d needed)" % PD["honeycomb"]["straws_needed"], 1, "paper", "", "bought", "OK"],
         ["C04", "120 GSM fibreglass net, 18 x 16 mesh, ~0.3 mm strand, open area %.2f (>= 0.57), cut %d x %d" % (PD["screen"]["open_area"], SZ["H"] + 10, SZ["H"] + 10),
          2, "fibreglass", "", "bought", "OK"],
         ["C07", "Thread + small masses 0.1-5 g (force calibration over P15) and 80 gsm paper strip (0.1 mm stop gauge)", 1, "", "", "owned / borrow", "OK"],
         ["C05", "3 mm sheet, A3 420 x 297 (acrylic: %d; MDF build: %d MDF + %d acrylic), nests use 400 x 297" % (_LAS["Acrylic_3mm"]["sheets"] + 1,
                                                                                                                 _LAS["MDF_3mm"]["sheets"] + 1, _LAS["MDF_3mm/acrylic_windows"]["sheets"]),
          "-".join(sorted({str(_LAS["Acrylic_3mm"]["sheets"] + 1), str(_LAS["MDF_3mm"]["sheets"] + 1 + _LAS["MDF_3mm/acrylic_windows"]["sheets"])})),
          "acrylic / MDF", "", "lab", "OK"]]


def parts_list(pdf, sheet_labels):
    rows = []
    for pid, part in sorted(SPEC["parts"].items()):
        if pid.startswith("B_"):
            continue
        q = SPEC["qty"].get(pid, 0)
        if part["kind"] == "sheet":
            xs = [p[0] for p in part["outline"]]
            ys = [p[1] for p in part["outline"]]
            size = "%s x %s x %s mm" % (fmt(max(xs) - min(xs)), fmt(max(ys) - min(ys)), fmt(part["thickness"]))
            how = "laser cut"
        else:
            size, how = "", {"FDM print": "3D print"}.get(part["process"], "buy / owned" if part["status"] == "REFERENCE" or "REFERENCE" in part["process"] else part["process"])
        rows.append([pid, part["name"][:52], q, size, how, {"REVIEW": "MAKE", "REFERENCE": "BUY / OWNED"}.get(part["status"], part["status"])])
    rows += [[r[0], r[1], r[2], r[4], r[5], r[6]] for r in EXTRA]
    wrapped = []
    for row in rows:
        name = str(row[1])
        first = True
        while len(name) > 100:
            cut = name.rfind(" ", 0, 100)
            wrapped.append(([row[0], name[:cut]] + list(row[2:])) if first else ["", name[:cut], "", "", "", ""])
            name, first = "   " + name[cut + 1:], False
        wrapped.append(([row[0], name] + list(row[2:])) if first else ["", name, "", "", "", ""])
    rows = wrapped
    per = 56
    pages = [rows[i:i + per] for i in range(0, len(rows), per)]
    for i, chunk in enumerate(pages):
        sh = base_sheet("Parts list (%d/%d)" % (i + 1, len(pages)), "ENR206-R32-BOM", sheet_labels[i])
        cr = {r: HOLDC for r, row in enumerate(chunk) if row[5] == "HOLD"}
        cr.update({r: R32 for r, row in enumerate(chunk) if row[0] in ("P10", "R14", "M08")})
        sh.table(15, 284, ["ID", "NAME", "QTY", "SIZE (L x W x T, mm)", "HOW", "STATUS"], chunk, [14, 130, 12, 50, 50, 34], h=2.1, row_h=3.85, color_rows=cr)
        if i == len(pages) - 1:
            sh.text(15, 54, "M = laser-cut sheet (acrylic or MDF), P = 3D print, R = buy / owned, F = fastener, C = consumable. Electronics: see the wiring guide.", h=2.3)
            sh.text(15, 49, "R3.2: R14 BMP280 x 2 (U5 in the P10 pod, U10 in the balance box); R02 wire fan guard and the C01 foam gasket tape removed.", h=2.3, color=R32)
        sh.save(pdf)
    return len(pages)


def build_order(pdf, sheet):
    sh = base_sheet("Build order", "ENR206-R32-SEQ", sheet)
    steps = [("1  CHECK FIT", ["Measure the sheet thickness; cut the kerf coupon; a 3 mm tab must slide into the 3.2 mm slot; M3 must pass the 3.4 mm hole.",
                               "Measure the straw wall: the 6 mm straws are kept up to a %.1f mm wall (porosity %.3f there). Only if thicker -> 8 mm straws, %d mm long "
                               "(calculations PDF section 1.2): the corner stops then go at %d mm." % (PD["honeycomb"]["accept_wall_max_mm"], PD["honeycomb"]["beta_at_accept_wall"],
                                                                                                     PD["honeycomb"]["fallback_if_walls_thicker"][0]["L_cut_mm"],
                                                                                                     PD["honeycomb"]["fallback_if_walls_thicker"][0]["L_cut_mm"]),
                               "Measure the load cell (end to nearest hole, hole spacing, thread - both ends; capacity label) and enter them in tunnel_spec.CELL."]),
             ("2  BASE", ["Lay the three base plates flat; glue + bolt the two splice plates; glue saddles S1, S4, S5 in their slots (NOT S2 / S3 yet);",
                          "stick the 12 rubber feet on the engraved + marks."]),
             ("3  BOXES", ["Each section: glue its walls to one end flange, square it, add the other flange. Contraction / diffuser: sand only the narrow end of each panel.",
                           "Settling chamber: both M08 sides with the engraved FLOW -> arrow pointing downstream; the Ø2 mm tap is then at X %s mm, Z %s mm. "
                           "Keep the tap edge sharp (do not sand it)." % (fmt(TAP_W[0]), fmt(TAP_W[2])),
                           "Test section: floor + both sides + flanges glued; the lid is NOT glued; glue the 4 lid blocks; press the inserts."]),
             ("4  STRAWS + POD", ["Glue the 4 corner stops (M09) inside the settling chamber, 38 mm from the inlet face. Cut %d straws to %d mm (5 per straw)."
                                  % (PD["honeycomb"]["cells_square_packing"], SZ["L_HC"]),
                                  "Stand them in a %d x %d square, wrap once with masking tape (no glue in the gaps), push in from the inlet until it sits on the stops."
                                  % (PD["honeycomb"]["cells_per_side"], PD["honeycomb"]["cells_per_side"]),
                                  "Fit the inlet mesh + retainer at the front and the second mesh in the settling / contraction joint (thesis 5.4).",
                                  "R3.2 POD: glue P10 AIRTIGHT (continuous bead all round) on the +Y settling wall at X %s-%s mm, Z %s-%s mm, over the Ø2 mm tap at X %s mm: "
                                  "upstream end %s mm from the inlet face, downstream end %s mm short of the J1 flange (sheet 5, view E)."
                                  % (fmt(POD.wlo[0]), fmt(POD.whi[0]), fmt(POD.wlo[2]), fmt(POD.whi[2]), fmt(TAP_W[0]), fmt(POD.wlo[0]), fmt(ST["J1"] - 3 - POD.whi[0])),
                                  "U5 (BMP280 #1, SDO -> GND = 0x76) inside on foam tape; its 4 leads out through the Ø4 mm top hole, then seal it. Tape over the tap on the -Y wall."]),
             ("5  BALANCE + U10 (before S2 / S3)", ["Bolt P03 and P13 to M02. Screw the cell (on its side, along Y, cable end on P03) to P03, and P08 to its free end.",
                                                    "Press the two M3 inserts into P13; set both M3 x 12 stop screws %.1f mm from P08 with 80 gsm paper; lock with a drop of nail varnish." % CELL["stop_gap_mm"],
                                                    "Foam-tape the HX711 and U10 (BMP280 #2, CSB + SDO -> VCC = 0x77, its SDA / SCL pull-ups LIFTED first - wiring guide p12) inside the +Y M28, U10 at X %s-%s mm, Z %s-%s mm (above the cable hole)."
                                                    % (fmt(U10.wlo[0]), fmt(U10.whi[0]), fmt(U10.wlo[2]), fmt(U10.whi[2])),
                                                    "Glue S2 / S3 in their slots, then the +Y M28, the two M30 end plates and the moved -Y M28. U10 must be in the box BEFORE M29 goes on."]),
             ("6  JOIN + FAN", ["Bolt the sections DRY with M3 x 12 at every joint (32 bolts, no gasket; upper J2 / J3 heads toward the lid; J1 +Y middle bolt head upstream, 3.5 mm clear of the pod); tape each joint's outside seam.",
                                "Lay the duct in the saddles; push the sting down through the Ø8 mm floor hole into P08 (CA on its bottom 5 mm), 3 mm gap all round.",
                                "Lay M29 on the M30 / M28 tops and tape its seams; seal the cable hole (Blu-Tack); tape the saddle access holes and the lid seams.",
                                "Screw the fan to M25 FIRST (4 x M4 x 35 button heads on the upstream face; NO guard - keep fingers clear), then bolt M25 to M18 (8 x M3 x 12).",
                                "Wire only the 12 V side (jack, F1 PCB holder, D1, switch, fan header). With no ESP32 connected the fan runs at full speed: tissue leak test.",
                                "AIR TEST (no anemometer): after step 7, read v_dp from the BMP280 pair at 100 %% duty. Pass = %.2f m/s or more (model predicts %.1f m/s)."
                                % (5.25, PD["fan_check"]["operating_point_100pct"]["v_test_mps"])]),
             ("7  ELECTRONICS", ["Follow the wiring guide (BMP280 #2 U10 = W89-W95, incl. the W95 SCL link a26 -> a28). Set the buck to 5.00 V before connecting anything. ESP32 on USB only.",
                                "Before any power: I2C bus check, meter red on 3V3, black on SDA / SCL = 2.2-4.0 kOhm (under 2.2: lift U5's pull-ups too). i2cscan must show 0x76 AND 0x77."]),
             ("8  CALIBRATE + TEST", ["Force in place: lid off, P14 + P15 pulley at the model height, thread from the model, masses up then down (cancels pulley friction).",
                                      "Speed from the BMP280 pair (v_dp, zeroed with the fan stopped); every data point = fan off / on / off (30 s each). Tape the lid end gaps first."])]
    y = 278
    for head, items in steps:
        sh.text(18, y, head, h=3.0, weight="bold", color=R32 if ("POD" in head or "U10" in head) else INK)
        y -= 5.2
        for it in items:
            col = R32 if it.startswith(("R3.2 POD", "U5 (", "Foam-tape the HX711 and U10", "Glue S2 / S3")) else INK
            sh.text(26, y, "- " + it, h=2.4, color=col)
            y -= 4.4
        y -= 2.0
    sh.save(pdf)
