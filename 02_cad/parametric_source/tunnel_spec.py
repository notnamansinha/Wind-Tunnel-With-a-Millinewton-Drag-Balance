"""ENR206 desktop suction wind tunnel R3.1 - single source of geometry (mm).

All air-path sizes come from paper_design.json (KTH thesis method, see paper_design.py).
Every Fusion body, drawing, DXF and BOM line is generated from this file.
Global frame: +X downstream (inlet face X=0), Y across, Z up, base underside Z=0,
tunnel centreline Y=0, Z=120. Run `python tunnel_spec.py` to write tunnel_spec.json.

R3.1 (31 Oct 2026): parts frozen to the 31-Oct order. The air path is unchanged. The force balance is
redesigned for the owned 1 kg bar cell (80 x 12.7 x 12.7) lying along Y on its side; see CELL below.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PD = json.loads((HERE / "paper_design.json").read_text(encoding="utf-8"))

T = 3.0            # sheet thickness: 3 mm clear acrylic (or 3 mm MDF for the MDF set)
ZC = 120.0         # tunnel centreline height
LAND = 15.0        # flange land outside the duct walls
M3, M4 = 3.4, 4.3  # clearance holes

A = float(PD["test_section"]["side_mm"])          # 70   test section side
H = float(PD["settling"]["side_mm"])              # 140  settling / contraction inlet side
B = float(PD["diffuser"]["h_out_mm"])             # 98.99 diffuser exit side
L_SET = float(PD["settling"]["L_mm"])             # 70
L_CON = float(PD["contraction"]["L_mm"])          # 164.66
L_TS = float(PD["test_section"]["length_mm"])     # 140
L_DIF = float(PD["diffuser"]["L_mm"])             # 165.71
L_HC = float(PD["honeycomb"]["L_cut_mm"])         # 38 straw length
FAN_BORE = 117.0                                  # Arctic's recommended cut-out = fan air opening

# stations (joint planes); each module = flange + walls (paper length) + flange
X_SET_IN = 0.0
X_SET_W0, X_SET_W1 = X_SET_IN + T, X_SET_IN + T + L_SET
J1 = X_SET_W1 + T                     # settling | contraction (turbulence screen here)
X_CON_W0, X_CON_W1 = J1 + T, J1 + T + L_CON
J2 = X_CON_W1 + T                     # contraction | test section
X_TS_W0, X_TS_W1 = J2 + T, J2 + T + L_TS
J3 = X_TS_W1 + T                      # test section | diffuser
X_DIF_W0, X_DIF_W1 = J3 + T, J3 + T + L_DIF
J4 = X_DIF_W1 + T                     # diffuser | fan plate
X_FAN0 = J4 + T                       # fan inlet face
X_FAN1 = X_FAN0 + 25.0
X_MODEL = X_TS_W0 + L_TS / 2          # model station (test-section centre)

PARAMS = {
    "t_sheet": (T, "mm", "Sheet thickness: 3 mm clear acrylic (MDF set: 3 mm MDF)"),
    "axis_height": (ZC, "mm", "Tunnel centreline height above base underside"),
    "test_side": (A, "mm", "Test section internal side (thesis eq. 20-21 on the Ø117 fan bore)"),
    "inlet_side": (H, "mm", "Settling chamber side h_tot (eq. 1, CR 4)"),
    "exit_side": (round(B, 2), "mm", "Diffuser exit side (eq. 19, AR 2)"),
    "settling_len": (L_SET, "mm", "Settling chamber wall length (eq. 31)"),
    "contraction_len": (round(L_CON, 2), "mm", "Contraction wall length (eq. 3, 12 deg)"),
    "test_len": (L_TS, "mm", "Test section wall length (2 x side, thesis 4.1)"),
    "diffuser_len": (round(L_DIF, 2), "mm", "Diffuser wall length (eq. 18, 5 deg)"),
    "straw_len": (L_HC, "mm", "Straw cell length (eq. 4, L/D 7)"),
    "flange_land": (LAND, "mm", "Flange width outside the duct walls"),
    "fan_hole_pitch": (105.0, "mm", "120 mm fan mounting-hole pitch"),
}


def h_contraction(x):  # internal half side, H/2 at X_CON_W0, A/2 at X_CON_W1
    return H / 2 - (H / 2 - A / 2) * (x - X_CON_W0) / L_CON


def h_diffuser(x):
    return A / 2 + (B / 2 - A / 2) * (x - X_DIF_W0) / L_DIF


# ---------------------------------------------------------------- helpers
def rect(x0, y0, w, h):
    return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]


def circle(cx, cy, d, layer="CUT", note=""):
    return {"type": "circle", "c": [cx, cy], "d": d, "layer": layer, "note": note}


def poly(pts, layer="CUT", note=""):
    return {"type": "poly", "pts": [list(p) for p in pts], "layer": layer, "note": note}


def text(s, x, y, h=4.0, layer="ENGRAVE"):
    return {"text": s, "pos": [x, y], "h": h, "layer": layer}


PARTS = {}
INSTANCES = []
APPEAR = {"acrylic": "Acrylic (Clear)", "pla": "Plastic - Matte (Blue)", "pla_hold": "Plastic - Translucent Matte (Red)",
          "black": "Plastic - Matte (Black)", "pcb": "Plastic - Matte (Green)", "steel": "Steel - Satin", "rubber": "Rubber - Soft",
          "paper": "Paper (White)", "grey": "Plastic - Matte (Gray)", "white": "Plastic - Matte (White)", "yellow": "Plastic - Matte (Yellow)"}


def sheet(pid, name, outline, holes=(), engrave=(), status="REVIEW", notes="", group="", mdf="MDF", simple=()):
    """mdf: material of this part in the MDF build ('MDF' or 'ACRYLIC' for windows)."""
    PARTS[pid] = {"id": pid, "name": name, "kind": "sheet", "material": "3 mm clear cast acrylic", "mdf_build": mdf,
                  "thickness": T, "process": "LASER (CO2)", "outline": [list(p) for p in outline], "holes": list(holes),
                  "engrave": list(engrave), "status": status, "notes": notes, "appearance": APPEAR["acrylic"], "group": group,
                  "simple_dims": list(simple)}


def solid(pid, name, features, material, process, appearance, status="REVIEW", notes="", group="", print_notes=None):
    PARTS[pid] = {"id": pid, "name": name, "kind": "solid", "material": material, "process": process, "features": features,
                  "status": status, "notes": notes, "appearance": APPEAR[appearance], "group": group, "print": print_notes}


def place(pid, inst, group, origin, u=(1, 0, 0), v=(0, 1, 0)):
    INSTANCES.append({"part": pid, "name": inst, "group": group, "origin": list(origin), "u": list(u), "v": list(v)})


def box(x0, y0, z0, dx, dy, dz, mode="join"):
    return {"op": "box", "p0": [x0, y0, z0], "d": [dx, dy, dz], "mode": mode}


def cyl(cx, cy, z0, d, h, mode="join"):
    return {"op": "cyl", "c": [cx, cy], "z0": z0, "d": d, "h": h, "mode": mode}


def sph(cx, cy, cz, d, mode="join"):
    return {"op": "sphere", "c": [cx, cy, cz], "d": d, "mode": mode}


def cylx(cy, cz, d, note=""):
    """hole along X (part frame), cut through the whole part - the Fusion builder cuts it symmetric, through all."""
    return {"op": "cyl", "axis": "x", "c": [cy, cz], "d": d, "mode": "cut", "note": note}


def first(features):
    features[0]["mode"] = "new"
    return features


def dim(p1, p2, kind, off, label=None):
    """simple dimension in the part's flat frame: kind h / v, offset (mm, model units)."""
    return {"p1": list(p1), "p2": list(p2), "kind": kind, "off": off, "label": label}


YZ = dict(u=(0, 1, 0), v=(0, 0, 1))
XZ_OUT = dict(u=(1, 0, 0), v=(0, 0, -1))

# ---------------------------------------------------------------- flanges (YZ plates, thickness +X)
def opening_with_corner_reliefs(s, c, r, n_arc=20):
    """square opening (half side s) merged with 4 circles (centre +/-c, radius r) that overlap its corners."""
    dy = math.sqrt(r * r - (c - s) ** 2)
    a0 = math.atan2((c - dy) - c, s - c)          # where the circle leaves the right edge (below the corner)
    a1 = math.atan2(s - c, (c - dy) - c)          # where it meets the top edge
    pts = []
    for k in range(4):                            # corners at 45, 135, 225, 315 deg; rotate the first one
        ca, sa = math.cos(k * math.pi / 2), math.sin(k * math.pi / 2)
        rot = lambda x, y: (x * ca - y * sa, x * sa + y * ca)
        pts.append(rot(s, c - dy))
        span = (a1 - a0) % (2 * math.pi)          # the long way round, outside the square
        for i in range(1, n_arc):
            t = a0 + span * i / n_arc
            pts.append(rot(c + r * math.cos(t), c + r * math.sin(t)))
        pts.append(rot(c - dy, s))
    return pts


def flange(pid, name, opening, n_holes, group, insts, min_hp=0.0, fan_reliefs=False):
    hp = max(opening / 2 + T + LAND / 2, min_hp)
    outer = max(opening + 2 * (T + LAND), 2 * hp + LAND)
    pts = [(-hp, -hp), (hp, -hp), (hp, hp), (-hp, hp)]
    if n_holes == 8:
        pts += [(0, -hp), (0, hp), (-hp, 0), (hp, 0)]
    if fan_reliefs:      # Ø9 pockets for the M4 button heads of the fan screws (fan mounted on M25 first)
        holes = [poly(opening_with_corner_reliefs(opening / 2, 52.5, 4.5), note="air opening %.2f sq + 4 x Ø9 fan-screw reliefs" % opening)]
    else:
        holes = [poly(rect(-opening / 2, -opening / 2, opening, opening), note="air opening %.2f sq" % opening)]
    holes += [circle(x, y, M3, note="M3 clearance") for x, y in pts]
    sheet(pid, name, rect(-outer / 2, -outer / 2, outer, outer), holes, [text(pid, -outer / 2 + 3, -outer / 2 + 3, 3.5, "LABEL_DO_NOT_CUT")],
          notes="Glued to the end edges of the duct walls; bolted dry to the mating flange (no gasket: tape the outside seam), bolts per flange below.",
          group=group, simple=[dim((-hp, -hp), (hp, -hp), "h", -8, "hole spacing %.2f" % (2 * hp)),
                               dim((-opening / 2, opening / 2), (opening / 2, opening / 2), "h", 6, "opening %.2f" % opening)])
    for x0, nm, grp in insts:
        place(pid, "%s %s" % (pid, nm), grp, (x0, 0, ZC), **YZ)
    return outer, hp


FLH_OUT, FLH_HP = flange("M05", "Flange %g (settling / contraction)" % H, H, 8, "Settling chamber",
                         [(X_SET_IN, "settling inlet", "Settling chamber"), (X_SET_W1, "settling outlet", "Settling chamber"),
                          (J1, "contraction inlet", "Contraction")])
FLA_OUT, FLA_HP = flange("M12", "Flange %g (test section joints)" % A, A, 4, "Test section",
                         [(X_CON_W1, "contraction outlet", "Contraction"), (J2, "test inlet", "Test section"),
                          (X_TS_W1, "test outlet", "Test section"), (J3, "diffuser inlet", "Diffuser")])
# M18 / M25 bolts sit outside the 120 mm fan frame: nuts ~2.8 mm clear of the frame, 5.8 mm web to the Ø117 opening
FLB_OUT, FLB_HP = flange("M18", "Flange %.2f (diffuser exit)" % B, B, 8, "Diffuser", [(X_DIF_W1, "diffuser exit", "Diffuser")], min_hp=66.0,
                         fan_reliefs=True)
# R3.2 (budget): NO gasket tape. Flanges are bolted dry, face to face, and the outside seam of every joint is wrapped with masking /
# electrical tape (owned). The pressures are tiny (< 25 Pa). M3 x 12 at every flange joint.
GASKET = 0.0
PARTS["M05"]["notes"] = ("Glued to the end edges of the duct walls. Inlet (with M06 + mesh) and joint J1 (two M05 + turbulence mesh): 8 x M3 x 12 + washer "
                         "+ nut each (16 bolts), the mesh pulled taut and clamped dry between the faces; tape the outside seam.")
PARTS["M12"]["notes"] = ("Glued to the end edges of the duct walls; joints J2 and J3 bolted dry with 4 x M3 x 12 + washer + nut each; tape the outside "
                         "seam. The two UPPER bolts of J2 and J3 go head toward the lid (inside the lid's corner notches).")
PARTS["M18"]["notes"] = ("Glued to the diffuser exit; bolted dry to the fan plate M25 with 8 x M3 x 12; tape the outside seam. The 4 corner reliefs "
                         "(Ø9) take the button heads of the fan screws: fit the fan to M25 first, then bolt M25 on; press Blu-Tack into the reliefs.")

RET_OPEN = H
ret_holes = [poly(rect(-RET_OPEN / 2, -RET_OPEN / 2, RET_OPEN, RET_OPEN), note="opening %g sq, flush with the duct" % H)]
ret_holes += [circle(x, y, M3) for x, y in [(-FLH_HP, -FLH_HP), (FLH_HP, -FLH_HP), (FLH_HP, FLH_HP), (-FLH_HP, FLH_HP),
                                              (0, -FLH_HP), (0, FLH_HP), (-FLH_HP, 0), (FLH_HP, 0)]]
sheet("M06", "Inlet retainer frame", rect(-FLH_OUT / 2, -FLH_OUT / 2, FLH_OUT, FLH_OUT), ret_holes,
      [text("M06 INLET", -FLH_OUT / 2 + 3, -FLH_OUT / 2 + 3, 3.5, "LABEL_DO_NOT_CUT")],
      notes="Clamps the inlet fibreglass mesh against flange M05 (8 x M3 x 12, dry joint, seam taped outside); opening flush with the duct, the mesh stops the "
            "straws falling out forward.", group="Settling chamber",
      simple=[dim((-FLH_HP, -FLH_HP), (FLH_HP, -FLH_HP), "h", -8, "hole spacing %.1f" % (2 * FLH_HP)),
              dim((-RET_OPEN / 2, RET_OPEN / 2), (RET_OPEN / 2, RET_OPEN / 2), "h", 6, "opening %g" % RET_OPEN)])
place("M06", "M06 Inlet retainer", "Settling chamber", (X_SET_IN - T, 0, ZC), **YZ)

# fan mounting plate (replaces the printed transition): bolts to M18, carries the fan
FAN_OPEN = FAN_BORE
fan_holes = [circle(0, 0, FAN_OPEN, note="fan air opening Ø%g (Arctic cut-out)" % FAN_OPEN)]
fan_holes += [circle(x, y, M4, note="fan screw M4") for x in (-52.5, 52.5) for y in (-52.5, 52.5)]
fan_holes += [circle(x, y, M3, note="to M18, M3") for x, y in [(-FLB_HP, -FLB_HP), (FLB_HP, -FLB_HP), (FLB_HP, FLB_HP), (-FLB_HP, FLB_HP),
                                                                (0, -FLB_HP), (0, FLB_HP), (-FLB_HP, 0), (FLB_HP, 0)]]
sheet("M25", "Fan mounting plate", rect(-FLB_OUT / 2, -FLB_OUT / 2, FLB_OUT, FLB_OUT), fan_holes,
      [text("M25 FAN PLATE", -FLB_OUT / 2 + 3, -FLB_OUT / 2 + 3, 3.5, "LABEL_DO_NOT_CUT")],
      notes="Fan section of the thesis (4.6): the Ø%g fan bore is larger than the %.0f mm diffuser exit, so the fan sits on its own plate." % (FAN_BORE, B),
      group="Fan stack", simple=[dim((-52.5, -52.5), (52.5, -52.5), "h", -14, "fan holes 105"),
                                 dim((-FLB_HP, FLB_HP), (FLB_HP, FLB_HP), "h", 8, "M3 holes %.2f" % (2 * FLB_HP))])
place("M25", "M25 Fan plate", "Fan stack", (J4, 0, ZC), **YZ)

# ---------------------------------------------------------------- settling chamber
sheet("M07", "Settling chamber top / bottom", rect(0, 0, L_SET, H + 2 * T),
      engrave=[text("M07", 3, 3, 3.5, "LABEL_DO_NOT_CUT"), text("FLOW ->", 12, (H + 2 * T) / 2 - 2, 5)],
      notes="Covers the side walls (butt joint).", group="Settling chamber")
# Static-pressure tap for the airspeed pair (R3.2): downstream of the straws and corner stops (X 41), upstream of the J1 screen.
X_TAP, Z_TAP = 57.0, ZC
sheet("M08", "Settling chamber side", rect(0, 0, L_SET, H),
      [circle(X_TAP - X_SET_W0, Z_TAP - (ZC - H / 2), 2.0, note="Ø2 static-pressure tap (the P10 pod sits over it on +Y; on the -Y copy tape it over outside)")],
      engrave=[text("M08", 3, 3, 3.5, "LABEL_DO_NOT_CUT"), text("FLOW ->", 6, 20, 5)], group="Settling chamber",
      notes="Ø2 static tap at X %g, Z %g for the BMP280 airspeed pair. Keep its inner edge sharp and burr-free (do not sand it); on the "
            "+Y wall the sealed P10 pod covers it, on the -Y wall cover it with tape from outside." % (X_TAP, Z_TAP))
CS = 12.0   # corner stop leg
sheet("M09", "Straw corner stop", [(0, 0), (CS, 0), (0, CS)],
      notes="4 small triangles glued in the duct corners right behind the straws; the straw pack seats on them under suction (no wall steps).",
      group="Settling chamber", simple=[dim((0, 0), (CS, 0), "h", -5, "%g" % CS), dim((0, 0), (0, CS), "v", -5, "%g" % CS)])
place("M07", "M07 Settling top", "Settling chamber", (X_SET_W0, -(H / 2 + T), ZC + H / 2))
place("M07", "M07 Settling bottom", "Settling chamber", (X_SET_W0, H / 2 + T, ZC - H / 2), v=(0, -1, 0))
place("M08", "M08 Settling side +Y", "Settling chamber", (X_SET_W0, H / 2 + T, ZC - H / 2), u=(1, 0, 0), v=(0, 0, 1))
place("M08", "M08 Settling side -Y", "Settling chamber", (X_SET_W0, -(H / 2 + T), ZC + H / 2), u=(1, 0, 0), v=(0, 0, -1))
X_STOP = L_HC                      # straws X 0..38, stops X 38..41
for sy in (-1, 1):
    for sz in (-1, 1):
        place("M09", "M09 Corner stop %s%s" % ("+" if sy > 0 else "-", "T" if sz > 0 else "B"), "Settling chamber",
              (X_STOP + (0.0 if sy * sz > 0 else T), sy * H / 2, ZC + sz * H / 2), u=(0, -sy, 0), v=(0, 0, -sz))

# straw honeycomb: straws fill the whole settling-chamber section (thesis Appendix B basis), no frame in the duct
N_SIDE = int(PD["honeycomb"]["cells_per_side"])
PITCH = 6.0
solid("R19", "Straw pack %d cells 6 x %g" % (N_SIDE ** 2, L_HC),
      [{"op": "straws", "n": N_SIDE, "pitch": PITCH, "od": 6.0, "id": 5.4, "h": L_HC, "x0": -N_SIDE * PITCH / 2 + PITCH / 2, "mode": "new"}],
      "Paper straws 6 x 200 mm cut into 38 mm cells", "Hand assembly", "paper", status="REFERENCE",
      notes="%d straws in a %.0f mm square bundle (one wrap of masking tape), porosity %.3f on the whole section with a 0.3 mm wall; 6 mm straws "
            "are kept up to a %.1f mm wall (porosity %.3f)." % (N_SIDE ** 2, N_SIDE * PITCH, PD["honeycomb"]["beta_porosity"],
                                                                PD["honeycomb"]["accept_wall_max_mm"], PD["honeycomb"]["beta_at_accept_wall"]),
      group="Settling chamber")
place("R19", "R19 Straw pack", "Settling chamber", (0.0, 0.0, ZC), **YZ)


# ---------------------------------------------------------------- tapered panels
def tapered(pid_tb, pid_sd, x0, x1, hfun, group, label):
    L = x1 - x0
    h0, h1 = hfun(x0), hfun(x1)
    slope = (h1 - h0) / L
    c = 1 / math.sqrt(1 + slope ** 2)
    s = slope * c
    Ls = L / c
    w0, w1 = 2 * h0 + 2 * T, 2 * h1 + 2 * T
    ang = math.degrees(math.atan(abs(slope)))
    sheet(pid_tb, "%s top / bottom" % label, [(0, -w0 / 2), (Ls, -w1 / 2), (Ls, w1 / 2), (0, w0 / 2)],
          engrave=[text(pid_tb, 3, -8, 3.5, "LABEL_DO_NOT_CUT"), text("FLOW ->", Ls / 2 - 15, 0, 5)],
          notes="Flat (slant) length %.2f for an axial length %.2f (wall angle %.2f deg). Sand only the narrow end (at the 70 mm flange) to the wall angle; "
                "fill the small wedge at the wide end with cement. Covers the side panels." % (Ls, L, ang),
          group=group, simple=[dim((0, -w0 / 2), (0, w0 / 2), "v", -8, "%.2f" % w0), dim((Ls, -w1 / 2), (Ls, w1 / 2), "v", 8, "%.2f" % w1)])
    sheet(pid_sd, "%s side" % label, [(0, -h0), (Ls, -h1), (Ls, h1), (0, h0)],
          engrave=[text(pid_sd, 3, -8, 3.5, "LABEL_DO_NOT_CUT")],
          notes="Fits between the top and bottom panels; flat length %.2f. Sand only the narrow end to the wall angle." % Ls, group=group,
          simple=[dim((0, -h0), (0, h0), "v", -8, "%.2f" % (2 * h0)), dim((Ls, -h1), (Ls, h1), "v", 8, "%.2f" % (2 * h1))])
    place(pid_tb, "%s top" % pid_tb, group, (x0, 0, ZC + h0), u=(c, 0, s), v=(0, 1, 0))
    place(pid_tb, "%s bottom" % pid_tb, group, (x0, 0, ZC - h0), u=(c, 0, -s), v=(0, -1, 0))
    place(pid_sd, "%s side +Y" % pid_sd, group, (x0, h0, ZC), u=(c, s, 0), v=(0, 0, -1))
    place(pid_sd, "%s side -Y" % pid_sd, group, (x0, -h0, ZC), u=(c, -s, 0), v=(0, 0, 1))
    return {"axial": L, "slant": Ls, "w0": w0, "w1": w1, "half_angle_deg": ang}


CON = tapered("M10", "M11", X_CON_W0, X_CON_W1, h_contraction, "Contraction", "Contraction")
DIF = tapered("M16", "M17", X_DIF_W0, X_DIF_W1, h_diffuser, "Diffuser", "Diffuser")

# ---------------------------------------------------------------- test section
LID_L = L_TS - 1.0                    # 0.5 mm clearance to each end flange
LX0 = X_TS_W0 + 0.5
LID_W = A + 2 * T + 2 * 14.0          # 109
X_NTC_A, Y_NTC_A = X_TS_W0 + 25.0, -18.0
X_NTC_H, Y_NTC_H = X_TS_W0 + 40.0, 18.0
BLK_X = (X_TS_W0 + 2.0, X_TS_W1 - 18.0)    # lid screw blocks (16 long)
SCREW_X = [x + 8.0 for x in BLK_X]
Y_BLK0 = A / 2 + T                    # 40.5
sheet("M13", "Test section floor", rect(0, 0, L_TS, A + 2 * T),
      [circle(L_TS / 2, (A + 2 * T) / 2, 8.0, note="sting hole (model station)")],
      [text("M13 FLOOR", 3, 3, 3.5, "LABEL_DO_NOT_CUT"), text("FLOW ->", 12, (A + 2 * T) / 2 - 2, 5)],
      mdf="ACRYLIC (floor window)",
      notes="Clear acrylic in both builds (all four test-section sides clear, user decision 4 Nov 2026). Sting passes the Ø8 hole without touching.",
      group="Test section",
      simple=[dim((0, (A + 2 * T) / 2), (L_TS / 2, (A + 2 * T) / 2), "h", 10, "%g to hole centre" % (L_TS / 2))])
sheet("M14", "Test section side wall", rect(0, 0, L_TS, A), engrave=[text("M14", 3, 3, 3.5, "LABEL_DO_NOT_CUT")], group="Test section",
      mdf="ACRYLIC (both side walls)", notes="Both side walls clear acrylic in both builds (all four test-section sides clear, user decision 4 Nov 2026).")
lid_holes = [circle(X_NTC_A - LX0, LID_W / 2 + Y_NTC_A, 6.0, note="ambient NTC port"),
             circle(X_NTC_H - LX0, LID_W / 2 + Y_NTC_H, 6.0, note="heated probe port (HOLD use)"),
             circle(X_MODEL - LX0, LID_W / 2, 12.0, note="anemometer port at the model station; P12 plug")]
lid_holes += [circle(x - LX0, v, M3, note="M3 x 8 lid screw") for x in SCREW_X for v in (7.0, LID_W - 7.0)]
# corner notches clear the nuts of the upper M12 flange bolts (|Y| >= 40.5) so the lid lifts straight up
NX, NY = 3.5, LID_W / 2 - (A / 2 + T + 2.5)          # 3.5 x 11.5
lid_outline = [(NX, 0), (LID_L - NX, 0), (LID_L - NX, NY), (LID_L, NY), (LID_L, LID_W - NY), (LID_L - NX, LID_W - NY), (LID_L - NX, LID_W),
               (NX, LID_W), (NX, LID_W - NY), (0, LID_W - NY), (0, NY), (NX, NY)]
sheet("M15", "Test section removable lid (window)", lid_outline, lid_holes,
      [text("M15 LID", 6, 13, 3.5, "LABEL_DO_NOT_CUT"), text("LID  FLOW ->", 60, LID_W / 2 + 8, 4.5)], mdf="ACRYLIC (window)",
      notes="Top window (thesis 5.4). Lifts straight off between the flanges (the corner notches clear the upper J2 / J3 bolt heads); 4 x M3 x 8 "
            "into heat-set inserts in the P07 blocks. It sits acrylic-on-acrylic on the wall tops (no foam under it: the 70 mm section height and the "
            "CFD stay exact); before each run tape the two long seams on the outside and the two 0.5 mm lid end gaps.",
      group="Test section",
      simple=[dim((0, NY), (0, LID_W - NY), "v", -8, "%g between notches" % (LID_W - 2 * NY)),
              dim((0, LID_W), (NX, LID_W), "h", 6, "4 corner notches %g x %g" % (NX, NY))])
place("M13", "M13 Test floor", "Test section", (X_TS_W0, -(A / 2 + T), ZC - A / 2 - T))
place("M14", "M14 Test side +Y (window)", "Test section", (X_TS_W0, A / 2 + T, ZC - A / 2), u=(1, 0, 0), v=(0, 0, 1))
place("M14", "M14 Test side -Y", "Test section", (X_TS_W0, -(A / 2 + T), ZC + A / 2), u=(1, 0, 0), v=(0, 0, -1))
place("M15", "M15 Test lid", "Test section", (LX0, -LID_W / 2, ZC + A / 2))


# ---------------------------------------------------------------- saddles
def saddle(pid, name, xs, zb, n, Bw, ztop, tab, inst_names, holes=(), extra=""):
    pts = [(-Bw, T), (-Bw, ztop), (-n, ztop), (-n, zb), (n, zb), (n, ztop), (Bw, ztop), (Bw, T),
           (tab + 6, T), (tab + 6, 0), (tab - 6, 0), (tab - 6, T), (-tab + 6, T), (-tab + 6, 0), (-tab - 6, 0), (-tab - 6, T)]
    sheet(pid, name, pts, list(holes), engrave=[text(pid, -Bw + 4, T + 3, 3.5, "LABEL_DO_NOT_CUT")],
          notes="Tabs (12 x 3) locate in base slots 12.2 x 3.2. The duct sits straight in the cradle (0.5 mm side clearance, no liner); "
                "tack it with a few dots of hot glue." + extra, group="Base and supports",
          simple=[dim((-n, zb), (n, zb), "h", 6, "cradle %.1f" % (2 * n)), dim((n, 0), (n, zb), "v", 6, "cradle floor %.1f" % zb),
                  dim((tab - 6, 0), (tab + 6, 0), "h", -6, "tab 12 x 3")])
    for x, nm in zip(xs, inst_names):
        place(pid, nm, "Base and supports", (x - T / 2, 0, 0), **YZ)
    return {"x": xs, "tab": tab}


X_S1 = X_SET_IN + (T + L_SET) / 2 + T / 2
Z_STOP_ABS = (ZC - A / 2 - T) - 6.0 - 6.0 - 12.7 - 4.0       # = Z_STOP below (stop-screw axis); checked by an assert there
X_S2, X_S3 = X_TS_W0 + 35.0, X_TS_W1 - 35.0
X_S4 = (X_DIF_W0 + X_DIF_W1) / 2
X_S5 = (X_FAN0 + X_FAN1) / 2
SAD = {
    "S1": saddle("M19", "Saddle - settling chamber", [X_S1], ZC - H / 2 - T, H / 2 + T + 0.5, H / 2 + T + 13.5, ZC - H / 2 - T + 30, 60.0, ["M19 Saddle S1"]),
    "S23": saddle("M20", "Saddle - test section", [X_S2, X_S3], ZC - A / 2 - T, A / 2 + T + 0.5, A / 2 + T + 14.0, ZC - A / 2 - T + 22, 30.0,
                  ["M20 Saddle S2", "M20 Saddle S3"], holes=[circle(0.0, Z_STOP_ABS, 6.0, note="hex-key access to the overload stop")],
                  extra=" S2 / S3 are also the ends of the sealed balance box: the Ø6 hole lines up with the P13 stop screw (2.5 mm hex key "
                        "from outside); keep it taped shut while running."),
    "S4": saddle("M21", "Saddle - diffuser", [X_S4], ZC - h_diffuser(X_S4) - T, h_diffuser(X_S4) + T + 0.5, h_diffuser(X_S4) + T + 14.0,
                 ZC - h_diffuser(X_S4) - T + 24, 38.0, ["M21 Saddle S4"]),
    "S5": saddle("M22", "Saddle - fan", [X_S5], ZC - 60.0, 60.5, 72.0, ZC - 35.0, 45.0, ["M22 Saddle S5"]),
}

# ---------------------------------------------------------------- load cell (owned 1 kg bar cell) and balance layout
# The cell lies along Y on its side: its tapped holes point along X, so drag (+X) bends it in its sensing direction.
# Free end under the sting at (X_MODEL, Y 0); fixed end on P03 toward -Y. MEASURE the four values marked "measure" with
# calipers, type them in, set "measured": True and regenerate: P03 / P08 stay out of the print release until then.
CELL = {
    "capacity_kg": 1.0, "capacity_label": None,           # measure: capacity printed on the label (None = not read yet)
    "rated_mV_per_V": None,                               # from the label; None -> 1.0 mV/V is used by measurement_chain.py
    "L": 80.0, "W": 12.7, "H": 12.7,                      # bar size (given)
    "wires": "red E+, black E-, green A+ (S+), white A- (S-)",
    "e_free": 5.0, "s_free": 15.0, "thread_free": "M4",   # measure: free end - end to nearest hole, hole spacing, thread
    "e_fixed": 5.0, "s_fixed": 15.0, "thread_fixed": "M4",  # measure: fixed end - same three values
    "measured": False,                                    # True once the values above are measured, not assumed
    "universal": True,                                    # 4 Nov 2026 (user): cell sizes unknown -> P03 / P08 get Ø5.5 SLOTS (any hole
                                                          # 4.5-20.5 mm from the cell end, M3 / M4 / M5 + washer), cell end flush with
                                                          # the outer end of each cradle; looser U (0.4 / side), shim / tape / glue to suit
    # also check (no geometry depends on them): potting / gauge cover stays inside the middle zone (P03 / P08 cheeks grip only the outer
    # e + s + e mm of each end); the cable leaves at the FIXED end (P03); the label arrow points +X (drag direction).
}
CLEAR = {"M3": 3.4, "M4": 4.5, "M5": 5.5, "M6": 6.6}     # clearance hole per thread (fits the measured thread)
CW, CH, CL = CELL["W"], CELL["H"], CELL["L"]
Y_FREE = CELL["e_free"] + CELL["s_free"] / 2              # free end of the bar (the free-end hole pair is centred under the sting, Y 0)
Y_FIX = Y_FREE - CL + CELL["e_fixed"] + CELL["s_fixed"] / 2   # centre of the fixed-end hole pair
FLOOR_UNDER = ZC - A / 2 - T                              # 82: underside of the test-section floor
P08_TOP_GAP = 6.0                                         # clamp top to floor underside
P08_BRIDGE = 6.0                                          # clamp bridge above the cell (Ø2 sting socket 5 deep in it)
Z_CELL = FLOOR_UNDER - P08_TOP_GAP - P08_BRIDGE - CH / 2  # 63.65: cell axis height
Z_CELL_BOT = Z_CELL - CH / 2                              # 57.3
SK = 8.0                                                  # P08 cheeks reach 8 mm below the cell: the overload stops act there
Z_STOP = Z_CELL_BOT - SK / 2                              # stop-screw axis
assert abs(Z_STOP - Z_STOP_ABS) < 1e-9, "saddle access hole off the stop axis"
STOP_GAP = 0.1                                            # overload stop gap, set with 80 gsm paper (~0.1 mm)
CLR = 0.4 if CELL["universal"] else 0.15                  # printed cheek clearance to the cell faces (universal: looser, shim / tape)
XI = CW / 2 + CLR                                         # 6.75 universal (6.5 measured): cheek inner face
XO = CW / 2 + 0.15 + 5.0                                  # 11.5: cheek outer face (stop face) - FIXED: P13 posts and the M20 holes rely on it
SLOT_D, SLOT_C = 5.5, 8.0                                 # universal cheek slot: width (M5 clearance) and its end-arc centres ±8 from the cradle centre
POST_IN = XO + 3.0                                        # P13 post inner face; the M3 stop screw tip sticks out 2.9 mm
P03_Y0 = -55.0                                            # P03 flange centre (fixed: its 4 base holes are cut in M02 now)
assert abs(Y_FIX - P03_Y0) <= 7.0, "measured cell moves P03's column off its flange - move P03_Y0 and the M02 holes"
BOX_Y_IN = -82.0                                          # inner face of the moved -Y balance-box wall
STING_Z0 = Z_CELL + CH / 2 + P08_BRIDGE - 5.0             # sting bottom (in the P08 socket)
STING_Z1 = ZC - 6.0 + 5.0                                 # sting top (5 mm into the cube)
P03_HOLES = [(X_MODEL + sx * 16.5, P03_Y0 + sy * 10.0) for sx in (-1, 1) for sy in (-1, 1)]
P13_HOLES = [(X_MODEL, sy * 10.0) for sy in (-1, 1)]

# ---------------------------------------------------------------- base, Z 0..3
BX0, BX1, BY0, BY1 = -20.0, 670.0, -110.0, 130.0
BW = BY1 - BY0
JOINTS = (200.0, 520.0)            # clear of the saddle slots, the breadboard and the balance box
SEG = [("M01", "Base segment A", BX0, JOINTS[0]), ("M02", "Base segment B", JOINTS[0], JOINTS[1]), ("M03", "Base segment C", JOINTS[1], BX1)]
SLOTS = [(X_S1, 60.0), (X_S2, 30.0), (X_S3, 30.0), (X_S4, 38.0), (X_S5, 45.0)]
SPLICE = [(j - 25.0, j + 25.0) for j in JOINTS]
SPLICE_HOLES = [(x, y) for xa, xb in SPLICE for x in (xa + 12.5, xb - 12.5) for y in (-70.0, 70.0)]
FEET = [(x, y) for x in (X_S1, X_S2, X_MODEL, X_S3, X_S4, X_S5) for y in (100.0, -100.0)]
for pid, nm, xa, xb in SEG:
    holes = []
    for xs, t in SLOTS:
        if xa < xs < xb:
            for yy in (t, -t):
                holes.append(poly(rect(xs - 1.6 - xa, yy - 6.1 - BY0, 3.2, 12.2), note="saddle tab slot"))
    for xh, yh in SPLICE_HOLES:
        if xa < xh < xb:
            holes.append(circle(xh - xa, yh - BY0, M3, note="splice bolt M3 x 10"))
    if pid == "M02":
        for hx, hy in P03_HOLES:
            holes.append(circle(hx - xa, hy - BY0, M3, note="P03 cell pedestal bolt M3 x 12"))
        for hx, hy in P13_HOLES:
            holes.append(circle(hx - xa, hy - BY0, M3, note="P13 overload-stop frame bolt M3 x 12"))
    eng = [text(pid + " " + nm.upper(), 5, 5, 4, "LABEL_DO_NOT_CUT"), text("FLOW ->", (xb - xa) / 2 - 15, BW - 15, 6)]
    for fx, fy in FEET:
        if xa < fx < xb:
            eng.append({"text": "+", "pos": [fx - xa - 1.5, fy - BY0 - 2], "h": 4, "layer": "ENGRAVE", "note": "rubber foot centre"})
    sheet(pid, nm, rect(0, 0, xb - xa, BW), holes, eng, notes="Base in three pieces so every part fits A3 stock / a 400 x 300 bed; joined by two M04 splices; rubber feet on the engraved + marks "
                "(MDF: mark them through to the underside).",
          group="Base and supports")
    place(pid, pid + " " + nm, "Base and supports", (xa, BY0, 0.0))
sheet("M04", "Base splice plate", rect(0, 0, 50.0, 180.0), [circle(u, v, M3) for u in (12.5, 37.5) for v in (20.0, 160.0)],
      [text("M04", 3, 3, 3.5, "LABEL_DO_NOT_CUT")], notes="Glued and bolted on top of each base joint.", group="Base and supports",
      simple=[dim((12.5, 20.0), (37.5, 20.0), "h", -8, "25"), dim((37.5, 20.0), (37.5, 160.0), "v", 8, "140")])
for xa, xb in SPLICE:
    place("M04", "M04 Splice X%d" % ((xa + xb) / 2), "Base and supports", (xa, -90.0, T))

# ---------------------------------------------------------------- sealed balance box (closes the sting hole leak)
# ends = saddles S2 / S3 (solid below the duct, |Y| <= 52) + 2 x M30 end plates beyond them, top = test-section floor + M29 cover,
# bottom = base, sides = M28 (+Y, under the floor edge) and M28 (-Y, moved out to Y -85 so the 80 mm cell fits)
BOX_X0, BOX_X1 = X_S2 + T / 2, X_S3 - T / 2
BOX_Z0, BOX_Z1 = T, FLOOR_UNDER
BOX_L, BOX_H = BOX_X1 - BOX_X0, BOX_Z1 - BOX_Z0
CAB_U, CAB_V = BOX_L - 12.0, BOX_H / 2
SAD_HALF = A / 2 + T + 14.0                                # 52: half width of saddle M20
sheet("M28", "Balance box side", rect(0, 0, BOX_L, BOX_H), [circle(CAB_U, CAB_V, 6.0, note="cable hole - seal with Blu-Tack")],
      [text("M28", 3, 3, 3.5, "LABEL_DO_NOT_CUT")], group="Force balance",
      notes="Two side walls of the sealed balance box between saddles S2 and S3. +Y: under the floor edge, glued; its cable hole takes the 4 HX711 "
            "wires (seal with Blu-Tack). -Y: moved out to Y %.0f (R3.1, room for the 80 mm cell), glued to the base and the two M30 end plates; "
            "tape over its unused cable hole. Access to the balance is through the removable M29 cover." % (BOX_Y_IN - T),
      simple=[dim((CAB_U, CAB_V), (BOX_L, CAB_V), "h", 6, "%g" % (BOX_L - CAB_U))])
place("M28", "M28 Balance box side +Y", "Force balance", (BOX_X0, A / 2 + T, BOX_Z0), u=(1, 0, 0), v=(0, 0, 1))
place("M28", "M28 Balance box side -Y (moved)", "Force balance", (BOX_X0, BOX_Y_IN - T, BOX_Z1), u=(1, 0, 0), v=(0, 0, -1))
COV_W = -(A / 2 + T) - (BOX_Y_IN - T)                      # 47: from the moved -Y wall to the floor edge at Y -38
EP_L = -SAD_HALF - (BOX_Y_IN - T)                          # 33: M30 end plates from Y -85 to the saddle edge at Y -52
# M29 spans over the two M30 tops (Y -85..-52) and is notched between the saddles (Y -52..-38): it rests on M30 + the moved M28
M29_CL = 0.3                                               # tongue clearance to the saddles and the floor edge (removable cover)
M29_OUT = [(0, 0), (BOX_L + 2 * T, 0), (BOX_L + 2 * T, EP_L), (BOX_L + T - M29_CL, EP_L), (BOX_L + T - M29_CL, COV_W - M29_CL),
           (T + M29_CL, COV_W - M29_CL), (T + M29_CL, EP_L), (0, EP_L)]
sheet("M29", "Balance box cover (-Y extension)", M29_OUT, engrave=[text("M29", 6, 3, 3.5, "LABEL_DO_NOT_CUT")], group="Force balance",
      notes="Top of the -Y extension of the balance box, flush with the test-section floor (Z %g-%g). Rests on the tops of the moved M28 and of the two M30 end plates (its wide end spans them); the narrow end sits between the saddles and butts against the floor edge at Y -38. Not glued: hold it with thin tape over every seam, so it lifts off for access to P03, the cell and the HX711." % (BOX_Z1, BOX_Z1 + T),
      simple=[dim((0, 0), (BOX_L + 2 * T, 0), "h", -6, "%g" % (BOX_L + 2 * T)), dim((BOX_L + 2 * T, 0), (BOX_L + 2 * T, EP_L), "v", 6, "%g" % EP_L),
              dim((T, COV_W), (BOX_L + T, COV_W), "h", 6, "%g" % BOX_L)])
place("M29", "M29 Balance box cover", "Force balance", (BOX_X0 - T, BOX_Y_IN - T, BOX_Z1))
EP_H = BOX_Z1 - BOX_Z0                                     # 33 x 79: up to the floor underside, M29 rests on top
sheet("M30", "Balance box end plate", rect(0, 0, EP_L, EP_H), engrave=[text("M30", 3, 3, 3.5, "LABEL_DO_NOT_CUT")], group="Force balance",
      notes="Closes the box ends beyond the saddles (Y %g to -%g), in the saddle planes, up to Z %g; the M29 cover rests on its top edge. Glue to the "
            "base, the saddle edge and the moved M28." % (BOX_Y_IN - T, SAD_HALF, BOX_Z1),
      simple=[dim((0, 0), (EP_L, 0), "h", -6, "%g" % EP_L), dim((EP_L, 0), (EP_L, EP_H), "v", 6, "%g" % EP_H)])
for xs, nm in ((X_S2 - T / 2, "S2 side"), (X_S3 - T / 2, "S3 side")):
    place("M30", "M30 Box end plate %s" % nm, "Force balance", (xs, BOX_Y_IN - T, BOX_Z0), **YZ)

# ---------------------------------------------------------------- control panel (HOLD cut-outs), Y 127..130
PX0, PX1 = 280.0, 460.0
PL = PX1 - PX0
X_LCD, X_KNOB, X_SW = 330.0, 400.0, 440.0
sheet("M23", "Control panel", rect(0, 0, PL, 90.0),
      [poly(rect(PX1 - X_LCD - 35.5, 70 - 12, 71.0, 24.0), layer="HOLD_DO_NOT_CUT", note="LCD window (JHD162A datasheet; check on the part)"),
       *[circle(PX1 - X_LCD + dx, 70 + dy, 3.2, layer="HOLD_DO_NOT_CUT", note="LCD screw, 75 x 31 (JHD162A datasheet; check)") for dx in (-37.5, 37.5) for dy in (-15.5, 15.5)],
       circle(PX1 - X_KNOB, 47.0, 7.5, layer="HOLD_DO_NOT_CUT", note="knob bushing M7 (10 k pot; check the bushing)"),
       poly(rect(PX1 - X_SW - 9.6, 47 - 6.5, 19.2, 13.0), layer="HOLD_DO_NOT_CUT", note="KCD1-101 rocker cut-out (datasheet; check)")],
      [text("ENR206 WIND TUNNEL", 6, 80, 4), text("SPEED", PX1 - X_KNOB - 7, 30, 3.5), text("POWER", PX1 - X_SW - 8, 30, 3.5), text("M23", 3, 3, 3.5, "LABEL_DO_NOT_CUT")],
      status="HOLD", notes="Cut-outs follow the JHD162A (75 x 31 screw pattern), the 10 k pot (M7 bushing) and KCD1-101 datasheets; check them on the delivered parts with calipers, then release. The engraved face faces the operator.", group="Electronics")
place("M23", "M23 Control panel", "Electronics", (PX1, 127.0, T), u=(-1, 0, 0), v=(0, 0, 1))

# ---------------------------------------------------------------- printed parts
CELL_OK = CELL["measured"] or CELL["universal"]
CELL_ST = "REVIEW" if CELL_OK else "HOLD"
CELL_GATE = ("UNIVERSAL version (cell holes not measured): a Ø%g slot along each cheek takes the cell's screws (M3 / M4 / M5 with a washer) "
             "anywhere %.1f-%.1f mm from the cell end (use M4 + a standard Ø9 washer: a bigger washer / M5 head comes within 0.35 mm of the P13 post top); push the cell in until its end is flush with the outer end of the cradle; "
             "U gap %.1f mm (cell %.1f + %.1f a side) - shim with tape if loose, sand if tight, a drop of CA / hot glue if needed. "
             % (SLOT_D, 12.5 - SLOT_C, 12.5 + SLOT_C, 2 * XI, CW, CLR) if (CELL["universal"] and not CELL["measured"]) else
             "" if CELL["measured"] else "HOLD until the 4 cell values (end-to-hole, hole spacing, thread at each end; capacity label) are measured and "
             "typed into tunnel_spec.CELL - then regenerate and print. ")


def cheek_holes(yc, zc, half, thread, note, both=True):
    """cell screw holes: the 2 measured holes through both cheeks, or (universal) one Ø5.5 slot along Y covering any hole position.
    both=False (P08): slot in the -X (screw) cheek only, square-ended, so the +X cheek's stop face stays solid (agent check 4 Nov)."""
    if CELL["universal"] and not CELL["measured"]:
        if not both:
            return [box(-XO - 1.0, yc - SLOT_C - SLOT_D / 2, zc - SLOT_D / 2, XO - XI + 1.5, 2 * SLOT_C + SLOT_D, SLOT_D, "cut")]
        return [cylx(yc - SLOT_C, zc, SLOT_D, note + " slot end"), cylx(yc + SLOT_C, zc, SLOT_D, note + " slot end"),
                box(-XO - 1.0, yc - SLOT_C, zc - SLOT_D / 2, 2 * XO + 2.0, 2 * SLOT_C, SLOT_D, "cut")]
    return [cylx(yc + s * half, zc, CLEAR[thread], note) for s in (-1, 1)]
HLF = CELL["e_fixed"] + CELL["s_fixed"] / 2               # half length of the fixed-end block that P03 grips
DY3 = Y_FIX - P03_Y0
COL_H = Z_CELL_BOT - T                                     # P03 column: base top -> cell underside
solid("P03", "Load-cell pedestal (fixed end)",
      first([box(-21.5, -15.0, 0, 43.0, 30.0, 5.0),                                       # flange, 4 x M3 to M02
             box(-XO, DY3 - HLF, 0, 2 * XO, 2 * HLF, COL_H),                               # column, cell end block sits on it
             box(-XO, DY3 - HLF, COL_H, XO - XI, 2 * HLF, CH),                             # -X cheek
             box(XI, DY3 - HLF, COL_H, XO - XI, 2 * HLF, CH),                              # +X cheek
             *[cyl(sx * 16.5, sy * 10.0, 0, M3, 5.0, "cut") for sx in (-1, 1) for sy in (-1, 1)],
             *cheek_holes(DY3, COL_H + CH / 2, CELL["s_fixed"] / 2, CELL["thread_fixed"], "cell fixed-end screw")]),
      "PETG", "FDM print", "pla" if CELL_OK else "pla_hold", status=CELL_ST,
      notes=CELL_GATE + "Holds the fixed end of the 1 kg cell (only its end block, the flexure zone stays free). Cell end block in a U between two "
            "cheeks, 2 x %s x 12 screws through the -X cheek into the cell (%s). 4 x M3 x 12 + nut to base M02. "
            "Top of the column = cell underside, Z %.2f." % (CELL["thread_fixed"], "through either cheek slot, with washers" if CELL["universal"] and not CELL["measured"] else
                                                             "both cheeks drilled, use either side", Z_CELL_BOT), group="Force balance",
      print_notes={"orientation": "flange down", "layer": 0.2, "walls": 4, "infill": "60 %", "supports": "none",
                   "fit": ("UNIVERSAL: cell in a 13.5 mm U (tape-shim if loose); screws + washers through the Ø5.5 cheek slots"
                          if CELL["universal"] and not CELL["measured"] else "cell slides into the U with 0.15 mm a side")})
place("P03", "P03 Cell pedestal (fixed end)", "Force balance", (X_MODEL, P03_Y0, T))
solid("P13", "Overload-stop frame",
      first([box(-POST_IN - 7.0, -15.0, 0, 2 * (POST_IN + 7.0), 30.0, 4.0),
             box(-POST_IN - 7.0, -6.0, 0, 7.0, 12.0, Z_STOP - T + 5.0),
             box(POST_IN, -6.0, 0, 7.0, 12.0, Z_STOP - T + 5.0),
             *[cyl(0, sy * 10.0, 0, M3, 4.0, "cut") for sy in (-1, 1)],
             cylx(0, Z_STOP - T, 4.2, "M3 x 6 heat-set insert, pressed from outside")]),
      "PETG", "FDM print", "pla",
      notes="Fixed frame around the sting clamp P08 at the free end of the cell. Each post has an M3 heat-set insert along X and an M3 x 12 "
            "socket-head stop screw (head outside, ~2 mm of thread to spare); set each screw tip %.1f mm from the P08 cheek with a strip of 80 gsm paper and lock it with a drop "
            "of nail varnish / threadlocker. First setting before S2 / S3 go in; afterwards re-set with a 2.5 mm hex key through the Ø6 hole in "
            "saddle S2 or S3 (tape it shut again). Before every run the paper must slide freely on both sides. 2 x M3 x 12 + nut to base M02." % STOP_GAP,
      group="Force balance",
      print_notes={"orientation": "plate down", "layer": 0.2, "walls": 4, "infill": "60 %", "supports": "none",
                   "fit": "M3 heat-set inserts pressed with an iron"})
place("P13", "P13 Overload-stop frame", "Force balance", (X_MODEL, 0.0, T))
solid("P04", "Model A - cube 12 mm", first([box(-6, -6, 0, 12, 12, 12), cyl(0, 0, 0, 2.2, 5, "cut")]), "PLA", "FDM print", "pla",
      notes="Frontal area 144 mm2; socket Ø2.2 x 5 for the Ø2 sting.", group="Force balance",
      print_notes={"orientation": "socket face down", "layer": 0.12, "walls": 3, "infill": "20 %", "supports": "none", "fit": "slip fit on the Ø2 rod"})
place("P04", "P04 Model A cube (installed)", "Force balance", (X_MODEL, 0.0, ZC - 6))
R_SPH = 13.541 / 2
solid("P05", "Model B - sphere Ø13.541", first([sph(0, 0, R_SPH, 13.541), cyl(0, 0, 0, 2.2, 5, "cut")]), "PLA", "FDM print", "pla",
      notes="Same frontal area as Model A (144 mm2).", group="Force balance",
      print_notes={"orientation": "socket down, tree support", "layer": 0.12, "walls": 3, "infill": "20 %", "supports": "tree", "fit": "slip fit on the Ø2 rod"})
place("P05", "P05 Model B sphere (stored)", "Force balance", (X_S3 + 17.0, -75.0, T))
solid("P06", "Probe port collar", first([box(-10, -10, 0, 20, 20, 5), cyl(0, 0, 0, 6.4, 5, "cut")]), "PETG", "FDM print", "pla",
      notes="Glued over a lid port; seal the probe with Blu-Tack or a grommet.", group="Test section",
      print_notes={"orientation": "flat", "layer": 0.2, "walls": 3, "infill": "30 %", "supports": "none", "fit": "Ø6.4 bore - check the probe"})
place("P06", "P06 Collar ambient NTC", "Test section", (X_NTC_A, Y_NTC_A, ZC + A / 2 + T))
place("P06", "P06 Collar heated probe", "Test section", (X_NTC_H, Y_NTC_H, ZC + A / 2 + T))
solid("P12", "Anemometer port plug", first([cyl(0, 0, 0, 18, 2), cyl(0, 0, -3, 11.8, 3)]), "PETG", "FDM print", "pla",
      notes="Seals the Ø12 lid port during drag runs; flush with the lid inside.", group="Test section",
      print_notes={"orientation": "cap down", "layer": 0.16, "walls": 3, "infill": "30 %", "supports": "none", "fit": "Ø11.8 in a Ø12 hole"})
place("P12", "P12 Anemometer port plug", "Test section", (X_MODEL, 0.0, ZC + A / 2 + T))
solid("P07", "Lid screw block", first([box(0, 0, 0, 16, 14, 20), cyl(8, 7, 12, 4.2, 8, "cut")]), "PETG", "FDM print", "pla",
      notes="Glued to the outside of the side walls, flush with the top; M3 x 6 heat-set insert; lid screw M3 x 8.", group="Test section",
      print_notes={"orientation": "insert hole up", "layer": 0.2, "walls": 4, "infill": "40 %", "supports": "none", "fit": "press the insert with an iron"})
for x in BLK_X:
    place("P07", "P07 Lid block +Y X%d" % x, "Test section", (x, Y_BLK0, ZC + A / 2 - 20))
    place("P07", "P07 Lid block -Y X%d" % x, "Test section", (x, -Y_BLK0 - 14, ZC + A / 2 - 20))
HLS = CELL["e_free"] + CELL["s_free"] / 2                 # half length of the free-end block
solid("P08", "Sting clamp (cell free end)",
      first([box(-XO, -HLS, CH / 2, 2 * XO, 2 * HLS, P08_BRIDGE),                         # bridge on top of the cell, holds the sting
             box(-XO, -HLS, -CH / 2 - SK, XO - XI, 2 * HLS, CH + SK),                     # -X cheek, reaches SK below the cell (stop face)
             box(XI, -HLS, -CH / 2 - SK, XO - XI, 2 * HLS, CH + SK),                      # +X cheek
             cyl(0, 0, CH / 2 + P08_BRIDGE - 5.0, 2.05, 5.0, "cut"),                      # Ø2 sting socket, 5 deep, right above the cell axis
             *cheek_holes(0.0, 0.0, CELL["s_free"] / 2, CELL["thread_free"], "cell free-end screw", both=False)]),
      "PETG", "FDM print", "pla" if CELL_OK else "pla_hold", status=CELL_ST,
      notes=CELL_GATE + "Inverted U over the free-end block of the cell, %s, so the sting" % ("flush with the cell free end" if CELL["universal"] and not CELL["measured"] else "centred on its two holes") + " sits right above the cell axis at "
            "X %.2f, Y 0. 2 x %s x 12 through the -X cheek. The cheeks reach %g mm below the cell: the two P13 stop screws act there (%.1f mm gap, "
            "+/-X). Sting glued into the Ø2.05 socket (CA)." % (X_MODEL, CELL["thread_free"], SK, STOP_GAP), group="Force balance",
      print_notes={"orientation": "bridge down (U opening up)", "layer": 0.12, "walls": 4, "infill": "100 %", "supports": "none",
                   "fit": ("Ø2.05 socket: Ø2 sting + CA glue; UNIVERSAL: Ø5.5 slot in the -X cheek (screws from -X, M4 + standard washer), cell free end flush with the clamp end"
                          if CELL["universal"] and not CELL["measured"] else "Ø2.05 socket: Ø2 sting + CA glue")})
place("P08", "P08 Sting clamp", "Force balance", (X_MODEL, 0.0, Z_CELL))
# force calibration in place: thread from the model over a pulley at the model height (lid off), masses hang inside the test section
X_PUL = X_MODEL + 35.0
PUL_R, PUL_W = 10.0, 5.0                                   # groove radius (thread runs at Z 120), pulley width
solid("P15", "Calibration pulley Ø24", first([cyl(0, 0, 0, 24.0, 1.5), cyl(0, 0, 1.5, 2 * PUL_R, PUL_W - 3.0), cyl(0, 0, PUL_W - 1.5, 24.0, 1.5),
                                             cyl(0, 0, 0, 2.3, PUL_W, "cut")]), "PLA", "FDM print", "pla",
      notes="Spins on a 20 mm piece of the Ø2 rod held in P14. Groove Ø%g: the thread leaves it horizontally at the model height (Z %g)." % (2 * PUL_R, ZC),
      group="Force balance", print_notes={"orientation": "flat", "layer": 0.12, "walls": 3, "infill": "100 %", "supports": "none",
                                          "fit": "Ø2.3 bore spins freely on the Ø2 rod"})
AXLE_DZ = (ZC - PUL_R) - (ZC + A / 2)                      # axle below the wall tops (bridge rests on the wall tops)
ARM_X = PUL_W / 2 + 0.75
solid("P14", "Calibration pulley bracket",
      first([box(-(A / 2 + T + 8.0), -6.0, 0, 2 * (A / 2 + T + 8.0), 12.0, 4.0),       # bridge across the side-wall tops (lid off)
             box(-(A / 2) + 0.2, -6.0, -3.0, 2.0, 12.0, 3.0), box(A / 2 - 2.2, -6.0, -3.0, 2.0, 12.0, 3.0),   # lips just inside the walls
             box(-ARM_X - 3.0, -4.0, AXLE_DZ - 4.0, 3.0, 8.0, -(AXLE_DZ - 4.0)),
             box(ARM_X, -4.0, AXLE_DZ - 4.0, 3.0, 8.0, -(AXLE_DZ - 4.0)),
             cylx(0.0, AXLE_DZ, 2.0, "Ø2 axle, press fit")]),
      "PETG", "FDM print", "pla",
      notes="Calibration only, lid off: sits across the test-section side walls at X %.0f with its lips inside the walls; the pulley top is at the "
            "model height, so a thread tied to the model pulls it straight downstream (+X) and the hanging mass drops inside the test section. "
            "Stored on the base." % X_PUL, group="Force balance",
      print_notes={"orientation": "bridge down", "layer": 0.2, "walls": 3, "infill": "40 %", "supports": "none", "fit": "Ø2 press fit for the axle"})
place("P14", "P14 Calibration pulley bracket (stored)", "Force balance", (X_S3 + 70.0, -95.0, T + 4.0), u=(1, 0, 0), v=(0, -1, 0))
place("P15", "P15 Calibration pulley (stored)", "Force balance", (X_S3 + 40.0, -75.0, T))
solid("P09", "MPU6050 mount plate", first([box(0, 0, 0, 26, 22, 4)]), "PETG", "FDM print", "pla",
      notes="Glued to the fan saddle S5. No screw holes (4 Nov 2026, user): the GY-521 is hot-glued flat onto the plate, pins free.",
      group="Base and supports",
      print_notes={"orientation": "flat", "layer": 0.2, "walls": 3, "infill": "30 %", "supports": "none", "fit": "hot-glue the GY-521 on; CA / hot glue to S5"})
place("P09", "P09 MPU mount", "Base and supports", (X_S5 + T / 2, -13.0, 25.0), **YZ)
POD_L, POD_D, POD_H, POD_W = 34.0, 12.0, 28.0, 3.0       # sealed BMP280 pod over the settling-chamber tap
# R3.2 fit fix (3 Nov): centred on the tap the pod spanned X 40-74, 1 mm into the J1 flange M05 (X 73-76) and over the head of the J1
# +Y mid-side bolt (Y 80.5, Z 120, head + washer X ~69.5-73). It now sits 8 mm upstream: X 32-66, cavity X 35-63 still over the tap.
POD_X0 = X_TAP - POD_L / 2 - 8.0
POD_XC = POD_X0 + POD_L / 2                                # pod centre = its Ø4 wire hole and the U5 module centre
assert POD_X0 + POD_W + 4.0 <= X_TAP - 1.0 and X_TAP + 1.0 <= POD_X0 + POD_L - POD_W - 4.0, "pod cavity must cover the tap"
assert POD_X0 + POD_L <= X_SET_W1 - 6.0, "pod must clear the J1 flange and its +Y mid-side bolt head"
solid("P10", "BMP280 tap pod (sealed)",
      first([box(0, 0, 0, POD_L, POD_D, POD_H),
             box(POD_W, 0, POD_W, POD_L - 2 * POD_W, POD_D - POD_W, POD_H - 2 * POD_W, "cut"),    # cavity, open toward the wall
             cyl(POD_L / 2, (POD_D - POD_W) / 2, POD_H - POD_W, 4.0, POD_W, "cut")]),              # Ø4 wire hole in the top
      "PETG", "FDM print", "pla",
      notes="R3.2 airspeed pair: a closed box glued (bead of hot glue or CA all round the rim, AIRTIGHT) to the outside of the settling-chamber "
            "+Y wall over the Ø2 static tap at X %g, Z %g: pod X %g-%g (centred at mid-height), i.e. its upstream end %g mm from the inlet "
            "face and its downstream end %g mm short of the J1 flange, so it clears that flange and its +Y mid-side bolt. The GY-BMP280 "
            "U5 (0x76) sits inside on foam tape, chip away from the tap. Its 4 wires leave through the Ø4 top hole: seal it with hot glue / "
            "Blu-Tack. The pod then holds the settling-chamber static pressure (~ambient - 5 Pa: fine for air density)."
            % (X_TAP, Z_TAP, POD_X0, POD_X0 + POD_L, POD_X0, X_SET_W1 - POD_X0 - POD_L), group="Settling chamber",
      print_notes={"orientation": "open side down", "layer": 0.2, "walls": 4, "infill": "100 %", "supports": "none",
                   "fit": "airtight: 4 walls, 100 % infill, glue bead all round"})
place("P10", "P10 BMP280 tap pod", "Settling chamber", (POD_X0, H / 2 + T, Z_TAP - POD_H / 2))
solid("P11", "Control panel bracket", first([box(0, 0, 0, 15, 10, 3), box(0, 7, 0, 15, 3, 20)]), "PETG", "FDM print", "pla",
      notes="L-bracket gluing the control panel to base segment B.", group="Electronics",
      print_notes={"orientation": "L on its side", "layer": 0.2, "walls": 3, "infill": "30 %", "supports": "none", "fit": "CA glue"})
for x in (PX0 + 5.0, PX1 - 20.0):
    place("P11", "P11 Panel bracket X%d" % x, "Electronics", (x, 117.0, T))

# ---------------------------------------------------------------- stock / purchased reference parts
STING_L = STING_Z1 - STING_Z0
solid("M24", "Sting rod Ø2 x %g" % STING_L, first([cyl(0, 0, 0, 2.0, STING_L)]), "2 mm steel / brass rod (owned)", "Cut from rod stock", "steel",
      notes="Straight, deburred; 5 mm in the P08 clamp and 5 mm in the model; passes the Ø8 floor hole with 3 mm all round.", group="Force balance")
place("M24", "M24 Sting", "Force balance", (X_MODEL, 0.0, STING_Z0))
solid("R01", "Arctic P12 Pro fan (envelope)", first([box(-60, -60, 0, 120, 120, 25), cyl(0, 0, 0, FAN_BORE, 25, "cut"), cyl(0, 0, 0, 42, 25),
                                                    *[cyl(x, y, 0, M4, 25, "cut") for x in (-52.5, 52.5) for y in (-52.5, 52.5)],
                                                    box(-56, -2, 22, 112, 4, 3), box(-2, -56, 22, 4, 112, 3)]),
      "Purchased", "REFERENCE - DO NOT FABRICATE", "black", status="REFERENCE",
      notes="120 x 120 x 25; Ø117 bore; holes 105 pitch; 12 V 0.33 A; 600-3000 rpm; checked against the tunnel (fan check, 3 loss cases).", group="Fan stack")
place("R01", "R01 Fan P12 Pro", "Fan stack", (X_FAN0, 0.0, ZC), **YZ)
# R02 exhaust wire guard: DROPPED in R3.2 (budget). The fan's exhaust side is open - keep fingers away while it runs. Optional: a
# 3D-printed 105 mm-pitch grille on the same M4 screws. The 1-D loss model still includes the guard loss (conservative).
SCR = H + 10.0     # 150: clamped on the flange land, inside the bolt holes
solid("R20", "Mesh screen %g x %g" % (SCR, SCR), first([box(-SCR / 2, -SCR / 2, 0, SCR, SCR, 0.3)]),
      "120 GSM fibreglass net, 18 x 16 mesh, ~0.3 mm strand", "Hand cut", "grey", status="REFERENCE",
      notes="Inlet screen (X 0) and turbulence screen at the end of the settling chamber (thesis 3.3 / 5.4); clamped dry in the flange joints (no "
            "gasket), pulled taut. Open area %.2f (>= 0.57 required)." % PD["screen"]["open_area"], group="Settling chamber")
place("R20", "R20 Inlet screen", "Settling chamber", (-0.1, 0.0, ZC), **YZ)
place("R20", "R20 Turbulence screen", "Settling chamber", (J1 - 0.1, 0.0, ZC), **YZ)
solid("R03", "Load cell 1 kg bar 80 x 12.7 x 12.7 (owned)",
      first([box(0, 0, 0, CW, CL, CH),
             cyl(CW / 2, CL / 2 - 5.0, 0, 6.5, CH, "cut"), cyl(CW / 2, CL / 2 + 5.0, 0, 6.5, CH, "cut"),       # binocular cut-out (indicative)
             box(CW / 2 - 1.3, CL / 2 - 5.0, 0, 2.6, 10.0, CH, "cut"),
             *[cylx(y, CH / 2, 4.0, "tapped hole (indicative)") for y in (CL - CELL["e_free"], CL - CELL["e_free"] - CELL["s_free"],
                                                                           CELL["e_fixed"], CELL["e_fixed"] + CELL["s_fixed"])]]),
      "Owned", "REFERENCE - DO NOT FABRICATE", "steel", status="REFERENCE",
      notes="Owned 1 kg bar cell, %s. Lies along Y on its side: tapped holes along X, so drag (+X) bends it in its sensing direction; gravity acts "
            "across it. Free end (Y %.1f) under the sting, fixed end (Y %.1f) on P03. Hole data %s." % (CELL["wires"], Y_FREE, Y_FREE - CL,
                                                                                                         "measured" if CELL["measured"] else ("not measured - not needed: P03 / P08 are UNIVERSAL (cheek slots)" if CELL["universal"] else "ASSUMED (5 mm from each end, 15 mm apart) - measure")),
      group="Force balance")
place("R03", "R03 Load cell", "Force balance", (X_MODEL - CW / 2, Y_FREE - CL, Z_CELL_BOT))
for ntc, x, y in [("R17", X_NTC_A, Y_NTC_A), ("R18", X_NTC_H, Y_NTC_H)]:
    solid(ntc, "NTC probe %s" % ("ambient" if ntc == "R17" else "heated (HOLD)"), first([cyl(0, 0, 0, 2.0, 33.0), sph(0, 0, 0, 3.0)]),
          "HaiWang MF58 10k B3950 glass NTC, leads in a Ø2 sleeve", "REFERENCE", "yellow", status="REFERENCE" if ntc == "R17" else "HOLD",
          notes="Bead 22 mm below the lid, upstream of the model.", group="Test section")
    place(ntc, ntc + " NTC probe", "Test section", (x, y, ZC + A / 2 + T + 8 - 33.0))
solid("R22", "Rubber foot Ø15 x 6", first([cyl(0, 0, 0, 15, 6)]), "Adhesive rubber bumper", "Purchased", "rubber", status="REFERENCE", group="Base and supports")
for i, (fx, fy) in enumerate(FEET):
    place("R22", "R22 Foot %02d" % (i + 1), "Base and supports", (fx, fy, -6.0))

ELEC_NOTE = {"R06": "Owned 830-point breadboard; 165 x 55 x 9.5 envelope.", "R05": "Owned ESP32 DevKit V1, 30-pin, micro-USB; standard board envelope.",
             "R04": "Owned green HX711 module, 4-pin header VCC / SCK / DT / GND, cell pads at the other end. Foam-taped to the inside of the +Y "
                    "balance-box wall (sealed, draught-free); its 4 wires leave through the M28 cable hole (30 cm M-F jumpers).",
             "R15": "Owned GY-521 MPU6050.", "R07": "Owned JHD162A 16x2 + black 'MH' PCF8574 backpack (0x27 / 0x3F, pull-ups on the backpack); "
                                                    "standard 80 x 36 module; 25 mm rear clearance.",
             "R14": "GY-BMP280, 6 pins (VCC GND SCL SDA CSB SDO), one of the 2-pack. U5: CSB->VCC, SDO->GND (0x76), in the P10 pod "
                    "(settling-chamber static). U10: CSB->VCC, SDO->VCC (0x77), in the balance box (test-section static through the "
                    "Ø8 sting hole). Their difference gives the airspeed (R3.2).",
             "R12": "LM2596 module 43 x 21 (two bought: 5V_AUX, and the optional SG90 supply).", "R13": "CJMCU-219 module (0.1 ohm shunt).",
             "R16": "4-channel bidirectional converter, 10 k pull-ups both sides.", "R10": "Screw-terminal barrel-jack adapter, 5.5 x 2.1.",
             "R11": "PCB 5 x 20 mm fuse holder with lid, soldered on the perfboard; 1 A fuse (2 spares bought).",
             "R24": "5 x 7 cm perfboard: 12 V parts (F1, D1, C1, fan header) off the breadboard."}
ELEC_GROUP = {"R14": "Settling chamber", "R15": "Base and supports", "R04": "Force balance"}
PERF_TOP = T + 8 + 1.6                                     # 12.6: top of the perfboard
ELEC = [
    ("R06", "Breadboard 830-pt (owned)", (165, 55, 9.5), (290, 60, T), "white", "REFERENCE"),
    ("R05", "ESP32 DevKit V1 30-pin (owned)", (51.5, 28.3, 13.0), (300, 73, T + 9.5), "black", "REFERENCE"),
    ("R16", "Logic level converter BSS138 4-ch", (15, 13, 4), (360, 65, T + 9.5), "pcb", "REFERENCE"),
    ("R04", "HX711 module (owned)", (34, 4, 21), (300.0, A / 2 - 4.0, 12.0), "pcb", "REFERENCE"),
    ("R13", "INA219 module (CJMCU-219)", (25.5, 22.3, 4), (462, 100, T), "pcb", "REFERENCE"),
    ("R12", "LM2596 buck module", (43, 21, 14), (520, 98, T), "pcb", "REFERENCE"),
    ("R24", "Perfboard 70 x 50 (12 V side)", (70, 50, 1.6), (568, 76, T + 8), "pcb", "REFERENCE"),
    ("R11", "PCB fuse holder 5x20 with lid (1 A)", (27, 9.5, 14), (602.2, 115.3, PERF_TOP), "black", "REFERENCE"),   # pins B3 / B12 of the 24 x 18 hole plan
    ("R10", "DC jack screw-terminal adapter", (13, 30, 13), (657, 80, T), "black", "REFERENCE"),
    ("R14", "BMP280 module", (15, 3, 11.5), (POD_XC - 7.5, H / 2 + T + 5, Z_TAP - 5.75), "pcb", "REFERENCE"),   # U5 in the P10 pod
    ("R15", "MPU6050 GY-521 (owned)", (3, 21, 16), (X_S5 + T / 2 + 4, -10.5, 28), "pcb", "REFERENCE"),
    ("R07", "LCD 1602 + I2C backpack (owned) envelope", (80, 25, 36), (X_LCD - 40, 102, 55), "pcb", "REFERENCE"),
]
for pid, nm, d, p0, app, st in ELEC:
    solid(pid, nm, first([box(0, 0, 0, *d)]), "Purchased / owned module", "REFERENCE - DO NOT FABRICATE", app, status=st,
          notes=ELEC_NOTE.get(pid, ""), group=ELEC_GROUP.get(pid, "Electronics"))
    place(pid, pid + " " + nm.split(" (")[0], ELEC_GROUP.get(pid, "Electronics"), p0)
place("R12", "R12 LM2596 buck #2 (U9, optional SG90 supply 5.0 V)", "Electronics", (500, 44, 2 * T))   # on the M04 splice plate, clear of its bolts
# U10: second BMP280 (0x77) foam-taped to the inside of the +Y M28 wall, beside the HX711, clear of the cell and P13 (R3.2 airspeed pair)
place("R14", "R14 BMP280 #2 (U10, 0x77) in the balance box", "Force balance", (336.0, A / 2 - 3.0, 52.0))   # above the Ø6 cable hole (Z 39.5-45.5)
solid("R08", "10k knob potentiometer", first([cyl(0, 0, 0, 17, 10), cyl(0, 0, 10, 6, 23), cyl(0, 0, 18, 20, 15)]),
      "Purchased", "REFERENCE - DO NOT FABRICATE", "black", status="REFERENCE", group="Electronics")
place("R08", "R08 Speed knob", "Electronics", (X_KNOB, 117.0, 50.0), **XZ_OUT)
solid("R09", "KCD1-101 rocker switch", first([box(-9.5, -6.5, -18, 19, 13, 18), box(-10.5, -7.5, 3, 21, 15, 2)]),
      "Purchased", "REFERENCE - DO NOT FABRICATE", "black", status="REFERENCE", group="Electronics")
place("R09", "R09 Power switch", "Electronics", (X_SW, 127.0, 50.0), **XZ_OUT)

BB = [("Q1", "2N2222 TO-92", "black", (4.6, 3.6, 4.6), (382, 92, 12.5)),
      ("R1", "Resistor 1k", "yellow", (6.5, 2.5, 2.5), (390, 92, 12.5)),
      ("R2", "Resistor 10k", "yellow", (6.5, 2.5, 2.5), (390, 98, 12.5)),
      ("R3", "Resistor 10k (tach)", "yellow", (6.5, 2.5, 2.5), (400, 92, 12.5)),
      ("R6", "Resistor 10k (NTC)", "yellow", (6.5, 2.5, 2.5), (400, 98, 12.5)),
      ("C3", "100 nF (knob)", "yellow", (5, 2.5, 5), (410, 92, 12.5)),
      ("C4", "100 nF (NTC)", "yellow", (5, 2.5, 5), (410, 98, 12.5)),
      ("R9", "Resistor 10k (heater ADC, HOLD)", "yellow", (6.5, 2.5, 2.5), (420, 98, 12.5)),
      ("C5", "100 nF (heater ADC, HOLD)", "yellow", (5, 2.5, 5), (430, 98, 12.5)),
      ("C1", "100 uF 25 V Rubycon (perfboard)", "black", (6.3, 6.3, 11), (578, 86, PERF_TOP)),
      ("J2", "Fan header 1x4 (perfboard)", "black", (10.2, 2.5, 8.5), (593, 86, PERF_TOP)),
      ("R7", "Resistor 4.7k (heater, perfboard, HOLD)", "yellow", (6.5, 2.5, 2.5), (613, 86, PERF_TOP)),
      ("R8", "Resistor 47k (heater ADC, perfboard, HOLD)", "yellow", (6.5, 2.5, 2.5), (613, 96, PERF_TOP)),
      ("D1", "Schottky 1N5822 reverse-polarity (perfboard)", "black", (9.5, 5.3, 5.3), (607.1, 107.2, PERF_TOP))]   # leads F12 / F6
for ref, nm, app, d, p0 in BB:
    pid = "B_" + ref
    solid(pid, "%s %s" % (ref, nm), first([box(0, 0, 0, *d)]), "Purchased component", "REFERENCE", app, status="REFERENCE", group="Electronics")
    place(pid, "%s %s" % (ref, nm.split(" (")[0]), "Electronics", p0)

# ---------------------------------------------------------------- cable routes (polylines)
CABLES = [
    ("Load cell -> HX711", [(X_MODEL, Y_FREE - CL - 2, Z_CELL), (X_MODEL - 18, Y_FREE - CL - 6, 30), (X_MODEL - 25, -40, 8),
                            (X_MODEL - 25, 20, 8), (299, A / 2 - 6, 22)]),
    ("HX711 -> breadboard", [(336, A / 2 - 6, 26), (BOX_X0 + CAB_U - 2, A / 2 - 4, BOX_Z0 + CAB_V), (BOX_X0 + CAB_U, A / 2 + T + 6, BOX_Z0 + CAB_V),
                             (BOX_X0 + CAB_U + 12, 56, 24), (370, 66, 14)]),
    ("NTC probes -> breadboard", [(X_NTC_A, Y_NTC_A, 170), (X_NTC_A, 30, 172), (X_NTC_A + 5, 58, 150), (X_NTC_A + 12, 62, 60), (330, 70, 16)]),
    ("BMP280 -> breadboard", [(POD_XC, H / 2 + T + 4.5, Z_TAP + POD_H / 2 + 2), (POD_XC + 3, 94, 90), (POD_XC + 13, 100, 45), (90, 104, 20),
                              (160, 104, 11), (260, 100, 10), (300, 96, 15)]),
    ("BMP280 #2 (balance box) -> breadboard", [(343, A / 2 - 2, 64), (BOX_X0 + CAB_U - 2, A / 2 - 4, BOX_Z0 + CAB_V),
                                               (BOX_X0 + CAB_U, A / 2 + T + 6, BOX_Z0 + CAB_V), (BOX_X0 + CAB_U + 12, 58, 24), (372, 66, 14)]),
    ("Fan -> perfboard J2", [(X_FAN0, 60, 120), (X_FAN1 + 8, 76, 100), (598, 88, 30), (596, 88, 15)]),
    ("MPU6050 -> breadboard", [(X_S5 + 6, 12, 40), (600, 50, 12), (540, 66, 9), (480, 66, 9), (455, 66, 14)]),
    ("12 V: jack -> perfboard F1 / D1 -> switch", [(657, 95, 9), (650, 112, 12), (628, 118, 16), (600, 124, 16), (520, 124, 15), (X_SW, 118, 45)]),
    ("12 V switched -> INA219 / LM2596", [(X_SW, 112, 40), (470, 112, 9), (500, 106, 9), (520, 106, 9)]),
    ("5 V / I2C -> LCD", [(350, 100, 14), (345, 106, 40), (330, 106, 56)]),
]


def bom():
    counts = {}
    for inst in INSTANCES:
        counts[inst["part"]] = counts.get(inst["part"], 0) + 1
    return counts


def summary():
    return {"contraction": CON, "diffuser": DIF, "saddles": SAD,
            "stations": {"set_in": X_SET_IN, "J1": J1, "J2": J2, "J3": J3, "J4": J4, "fan_in": X_FAN0, "fan_out": X_FAN1,
                         "ts_w0": X_TS_W0, "ts_w1": X_TS_W1, "model": X_MODEL, "con_w0": X_CON_W0, "con_w1": X_CON_W1,
                         "dif_w0": X_DIF_W0, "dif_w1": X_DIF_W1},
            "sizes": {"A": A, "H": H, "B": B, "L_SET": L_SET, "L_CON": L_CON, "L_TS": L_TS, "L_DIF": L_DIF, "L_HC": L_HC, "ZC": ZC, "T": T},
            "probes": {"ntc_ambient": [X_NTC_A, Y_NTC_A], "ntc_heated": [X_NTC_H, Y_NTC_H]},
            "base": {"x": [BX0, BX1], "y": [BY0, BY1], "joints": list(JOINTS)},
            "balance_box": {"x": [BOX_X0, BOX_X1], "y": [BOX_Y_IN, A / 2], "z": [BOX_Z0, BOX_Z1],
                            "note": "inside faces; -Y wall moved out from Y -35 to Y %g in R3.1" % BOX_Y_IN},
            "cell": {**CELL, "x_axis": X_MODEL, "z_axis": Z_CELL, "y_free_end": Y_FREE, "y_fixed_end": Y_FREE - CL, "y_fixed_holes": Y_FIX,
                     "z_bottom": Z_CELL_BOT, "stop_gap_mm": STOP_GAP, "z_stop": Z_STOP, "sting": [STING_Z0, STING_Z1],
                     "sting_exposed_in_flow_mm": (ZC - 6.0) - (ZC - A / 2), "sting_alone_exposed_mm": STING_Z1 - (ZC - A / 2),
                     "p08_top_to_floor_mm": P08_TOP_GAP, "pulley_x": X_PUL, "p03_y0": P03_Y0},
            "sting_hole_d": 8.0,
            "fan_bore": FAN_BORE, "fan_plate_bolt_square": 2 * FLB_HP, "fan_plate_outer": FLB_OUT,
            "feet": FEET, "panel": {"x": [PX0, PX1], "lcd": X_LCD, "knob": X_KNOB, "switch": X_SW},
            "overall_mm": {"x": [BX0, BX1], "y": [BY0, 150.0], "z": [-6.0, ZC + FLH_OUT / 2]}}


def to_json(path):
    data = {"params": {k: {"value": v[0], "unit": v[1], "comment": v[2]} for k, v in PARAMS.items()},
            "parts": PARTS, "instances": INSTANCES, "qty": bom(), "cables": CABLES, "summary": summary()}
    Path(path).write_text(json.dumps(data, indent=1), encoding="utf-8")
    return data


if __name__ == "__main__":
    d = to_json(HERE / "tunnel_spec.json")
    print(len(d["parts"]), "unique parts,", len(d["instances"]), "instances")
    print(json.dumps({k: d["summary"][k] for k in ("stations", "contraction", "diffuser", "overall_mm")}, indent=1))
