"""World meshes of every part instance, built straight from design/tunnel_spec.json (R3.2) - same CSG as the
Fusion builder / make_spec_stls.py, so the manual pictures match the laser files and the print files.

    S = Scene()
    S.obj("M19 Saddle S1")          -> raster.Obj in world mm (copy; set .ghost / .tint / move it as you like)
    S.by_part("M12")                -> list of instance names
    hardware: screw(), nut(), washer(), insert() meshes along any axis
"""
import json
import math
from pathlib import Path

import manifold3d as m3d
import numpy as np

from raster import Obj

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
PARTS, INSTS = SPEC["parts"], SPEC["instances"]
SEG = 40

# ---------------------------------------------------------------------------------------------- colours
MDF = (0.80, 0.63, 0.40)
ACRYLIC = (0.55, 0.80, 0.95)
PRINT = (0.96, 0.52, 0.13)          # printed PLA parts: bright orange so they stand out from the MDF
STEEL = (0.70, 0.73, 0.77)
ALU = (0.80, 0.83, 0.87)
FANC = (0.22, 0.23, 0.26)
BLADE = (0.30, 0.31, 0.35)
PAPER = (0.97, 0.94, 0.86)
NET = (0.35, 0.38, 0.42)
RUBBER = (0.16, 0.16, 0.17)
PCB = (0.18, 0.55, 0.36)
BLUEPCB = (0.17, 0.36, 0.66)
PURPLE = (0.48, 0.30, 0.68)
WHITE = (0.95, 0.95, 0.95)
BLACK = (0.15, 0.15, 0.17)
YELLOW = (0.95, 0.80, 0.25)
BRASS = (0.83, 0.68, 0.30)

ACR_IDS = {"M13", "M14", "M15"}
APPEAR_COL = {"Plastic - Matte (Black)": BLACK, "Plastic - Matte (Green)": PCB, "Steel - Satin": STEEL, "Rubber - Soft": RUBBER,
              "Paper (White)": PAPER, "Plastic - Matte (Gray)": NET, "Plastic - Matte (White)": WHITE, "Plastic - Matte (Yellow)": YELLOW}


def color_of(pid):
    p = PARTS[pid]
    if pid in ACR_IDS:
        return ACRYLIC, 0.30
    if pid.startswith("M") and p["kind"] == "sheet":
        return MDF, 1.0
    if pid.startswith("P"):
        return PRINT, 1.0
    if pid == "R20":
        return NET, 0.42
    if pid == "R03":
        return ALU, 1.0
    if pid in ("R14",):
        return PURPLE, 1.0
    if pid == "R15":
        return BLUEPCB, 1.0
    if pid in ("R05",):
        return (0.12, 0.12, 0.14), 1.0
    if pid in ("R13", "R12", "R16"):
        return BLUEPCB, 1.0
    return APPEAR_COL.get(p.get("appearance"), (0.6, 0.6, 0.6)), 1.0


# ---------------------------------------------------------------------------------------------- mesh helpers
def _mesh(man):
    m = man.to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts, np.int64)


def _circle(c, d, n=None):
    r = d / 2
    n = n or max(12, min(64, int(math.pi * d / 1.6)))
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def _ccw(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]


def sheet_mesh(part, layers=("CUT",)):
    outer = _ccw([tuple(p) for p in part["outline"]])
    holes = []
    for h in part["holes"]:
        if h.get("layer", "CUT") not in layers:
            continue
        pts = _circle(h["c"], h["d"]) if h["type"] == "circle" else [tuple(p) for p in h["pts"]]
        holes.append(_ccw(pts)[::-1])
    cs = m3d.CrossSection([outer] + holes, m3d.FillRule.EvenOdd)
    return _mesh(cs.extrude(part["thickness"]))


def feat_manifold(features):
    acc = None
    for f in features:
        if f["op"] == "box":
            d = np.asarray(f["d"], float)
            p0 = np.asarray(f["p0"], float)
            lo = np.minimum(p0, p0 + d)
            s = m3d.Manifold.cube(np.abs(d).tolist()).translate(lo.tolist())
        elif f["op"] == "sphere":
            s = m3d.Manifold.sphere(f["d"] / 2, SEG).translate(f["c"])
        elif f["op"] == "cyl" and f.get("axis") == "x":
            L = 1000.0
            s = m3d.Manifold.cylinder(L, f["d"] / 2, f["d"] / 2, SEG).rotate([0, 90, 0]).translate([-L / 2, f["c"][0], f["c"][1]])
        elif f["op"] == "cyl":
            h = f["h"]
            z0 = f["z0"] if h > 0 else f["z0"] + h
            s = m3d.Manifold.cylinder(abs(h), f["d"] / 2, f["d"] / 2, SEG).translate([f["c"][0], f["c"][1], z0])
        elif f["op"] == "straws":
            return None
        else:
            raise ValueError(f)
        acc = s if (acc is None or f["mode"] == "new") else (acc + s if f["mode"] == "join" else acc - s)
    return acc


def straw_mesh(f, seg=10):
    tube = m3d.Manifold.cylinder(f["h"], f["od"] / 2, f["od"] / 2, seg) - m3d.Manifold.cylinder(f["h"] + 2, f["id"] / 2, f["id"] / 2, seg).translate([0, 0, -1])
    v, t = _mesh(tube)
    Vs, Ts = [], []
    n, p, x0 = f["n"], f["pitch"], f["x0"]
    k = 0
    for i in range(n):
        for j in range(n):
            Vs.append(v + [x0 + i * p, x0 + j * p, 0])
            Ts.append(t + k * len(v))
            k += 1
    return np.concatenate(Vs), np.concatenate(Ts)


def fan_mesh():
    """Arctic P12 Pro envelope from the spec + 7 blades (looks only)."""
    base = feat_manifold(PARTS["R01"]["features"])
    blades = None
    for k in range(7):
        b = m3d.Manifold.cube([34.0, 1.6, 20.0], center=True).rotate([0, 0, 0]).rotate([32, 0, 0]).translate([39.0, 0, 12.5])
        b = b.rotate([0, 0, 360.0 * k / 7 + 10])
        blades = b if blades is None else blades + b
    blades = blades ^ m3d.Manifold.cylinder(25, 57.5, 57.5, 64)
    return _mesh(base + blades)


_CACHE = {}


def part_mesh(pid):
    if pid in _CACHE:
        return _CACHE[pid]
    p = PARTS[pid]
    if pid == "R01":
        out = fan_mesh()
    elif p["kind"] == "sheet":
        out = sheet_mesh(p)
    elif p["features"][0]["op"] == "straws":
        out = straw_mesh(p["features"][0])
    else:
        out = _mesh(feat_manifold(p["features"]))
    _CACHE[pid] = out
    return out


def to_world(V, origin, u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    R = np.column_stack([u, v, np.cross(u, v)])
    return V @ R.T + np.asarray(origin, float)


class Scene:
    def __init__(self):
        self.inst = {i["name"]: i for i in INSTS}
        self.order = [i["name"] for i in INSTS]

    def by_part(self, pid):
        return [n for n in self.order if self.inst[n]["part"] == pid]

    def by_group(self, grp):
        return [n for n in self.order if self.inst[n]["group"] == grp]

    def obj(self, name, **kw):
        it = self.inst[name]
        V, F = part_mesh(it["part"])
        col, al = color_of(it["part"])
        o = Obj(to_world(V, it["origin"], it["u"], it["v"]), F, col, al, name=name)
        for k, val in kw.items():
            setattr(o, k, val)
        return o

    def objs(self, names, **kw):
        return [self.obj(n, **kw) for n in names]

    def local_to_world(self, name, P):
        it = self.inst[name]
        return to_world(np.atleast_2d(np.asarray(P, float)), it["origin"], it["u"], it["v"])

    def holes_world(self, name, d=3.4, tol=0.05):
        """world centres (on the part's z = 0 face and z = t face) of its circular holes of diameter d."""
        it = self.inst[name]
        p = PARTS[it["part"]]
        out = []
        for h in p["holes"]:
            if h["type"] == "circle" and abs(h["d"] - d) < tol and h.get("layer", "CUT") == "CUT":
                a = self.local_to_world(name, [h["c"][0], h["c"][1], 0.0])[0]
                b = self.local_to_world(name, [h["c"][0], h["c"][1], p["thickness"]])[0]
                out.append((a, b))
        return out

    def normal(self, name):
        it = self.inst[name]
        return np.cross(it["u"], it["v"])

    def bbox(self, names):
        V = np.concatenate([self.obj(n).V for n in names])
        return V.min(0), V.max(0)


# ---------------------------------------------------------------------------------------------- hardware
def _frame(axis):
    a = np.asarray(axis, float)
    a /= np.linalg.norm(a)
    t = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(a, t)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1)
    return np.column_stack([e1, e2, a])


def _place(man, at, axis):
    V, F = _mesh(man)
    R = _frame(axis)
    return V @ R.T + np.asarray(at, float), F


def screw(at, axis, d=3.0, L=12.0, head="pan", color=STEEL, **kw):
    """screw with the underside of the head at `at`, shank pointing along `axis`."""
    hd = {"pan": (2.0 * d, 0.7 * d), "socket": (1.7 * d, d), "button": (1.9 * d, 0.55 * d)}[head]
    sh = m3d.Manifold.cylinder(L, d / 2, d / 2, 16)
    hm = m3d.Manifold.cylinder(hd[1], hd[0] / 2 * (0.78 if head != "socket" else 1.0), hd[0] / 2, 24).translate([0, 0, -hd[1]])
    if head == "socket":
        hm = hm - m3d.Manifold.cylinder(hd[1], 0.5 * d, 0.5 * d, 6).translate([0, 0, -hd[1] - 0.4])
    else:
        hm = hm - m3d.Manifold.cube([0.35 * d, 1.4 * d, hd[1]], center=True).translate([0, 0, -hd[1] - 0.2]) \
            - m3d.Manifold.cube([1.4 * d, 0.35 * d, hd[1]], center=True).translate([0, 0, -hd[1] - 0.2])
    V, F = _place(sh + hm, at, axis)
    return Obj(V, F, color, **kw)


def nut(at, axis, d=3.0, color=STEEL, **kw):
    af = {3.0: 5.5, 4.0: 7.0}.get(d, 1.8 * d)
    th = 0.8 * d
    r = af / math.sqrt(3)
    hexs = m3d.CrossSection([[(r * math.cos(math.pi / 3 * k), r * math.sin(math.pi / 3 * k)) for k in range(6)]])
    m = hexs.extrude(th) - m3d.Manifold.cylinder(th + 2, d / 2, d / 2, 16).translate([0, 0, -1])
    V, F = _place(m, at, axis)
    return Obj(V, F, color, **kw)


def washer(at, axis, d=3.0, color=STEEL, **kw):
    od = {3.0: 7.0, 4.0: 9.0}.get(d, 2.3 * d)
    m = m3d.Manifold.cylinder(0.6, od / 2, od / 2, 24) - m3d.Manifold.cylinder(2, d / 2 + 0.1, d / 2 + 0.1, 16).translate([0, 0, -0.5])
    V, F = _place(m, at, axis)
    return Obj(V, F, color, **kw)


def insert(at, axis, color=BRASS, **kw):
    m = m3d.Manifold.cylinder(6.0, 2.3, 2.3, 18) - m3d.Manifold.cylinder(8, 1.4, 1.4, 12).translate([0, 0, -1])
    for z in (1.2, 3.0, 4.8):
        m = m + (m3d.Manifold.cylinder(0.8, 2.6, 2.6, 18) - m3d.Manifold.cylinder(2, 1.4, 1.4, 12).translate([0, 0, -0.5])).translate([0, 0, z])
    V, F = _place(m, at, axis)
    return Obj(V, F, color, **kw)


def box_obj(p0, d, color, **kw):
    m = m3d.Manifold.cube(list(d)).translate(list(p0))
    V, F = _mesh(m)
    return Obj(V, F, color, **kw)


def cyl_obj(at, axis, d, h, color, seg=32, **kw):
    V, F = _place(m3d.Manifold.cylinder(h, d / 2, d / 2, seg), at, axis)
    return Obj(V, F, color, **kw)


def rod_obj(a, b, d, color=STEEL, seg=12, **kw):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return cyl_obj(a, b - a, d, float(np.linalg.norm(b - a)), color, seg, **kw)


def manifold_obj(man, color, **kw):
    V, F = _mesh(man)
    return Obj(V, F, color, **kw)
