"""Hidden-line views computed straight from design/tunnel_spec.json (R3.2).

No Fusion meshes and no trimesh: every part is rebuilt from its spec features as an exact CSG of analytic
primitives (axis-aligned boxes, Z / X cylinders, spheres, and extruded sheet outlines with holes).

  * Candidate edges: sheet outlines / holes (both faces), sharp sheet corners, box face-plane grid lines,
    cylinder / sphere circles at every face plane, plane-cylinder lines, and the view's silhouettes.
  * A candidate is kept where the solid really has a crease there (8 probes round the edge) or, for a
    silhouette, where it lies on the solid boundary.
  * Visibility: exact ray / primitive intersections toward the viewer, CSG membership tested between them,
    against every instance (so assembly views hide parts behind other parts).

view(part, right, up)        -> (visible, hidden, (lo, hi))  same API as hlr.view (2-D polylines, view mm)
assembly(spec, ...)          -> world instances for the assembly sheets
project(insts, right, up)    -> per-instance visible / hidden polylines
"""
import math

import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

EPS = 0.01            # probe radius (mm)
SHARP_DEG = 20.0      # sheet-corner threshold (same as hlr.py)
ANG = np.radians(22.5 + 45.0 * np.arange(8))


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


# ====================================================================== primitives (local part frame)
class Box:
    def __init__(self, p0, d):
        a, b = np.asarray(p0, float), np.asarray(p0, float) + np.asarray(d, float)
        self.lo, self.hi = np.minimum(a, b), np.maximum(a, b)

    def inside(self, P, closed=False):
        if closed:
            return np.all((P >= self.lo - 1e-9) & (P <= self.hi + 1e-9), axis=1)
        return np.all((P > self.lo + 1e-9) & (P < self.hi - 1e-9), axis=1)

    def breaks(self, P, w):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (np.stack([self.lo, self.hi])[None, :, :] - P[:, None, :]) / w[None, None, :]
        t = t.reshape(len(P), 6)
        t[~np.isfinite(t)] = np.nan
        return t

    def bbox(self):
        return self.lo, self.hi


def _quad(a, b, c):
    """Both roots of a t^2 + b t + c = 0 (arrays), nan where none."""
    with np.errstate(divide="ignore", invalid="ignore"):
        disc = b * b - 4 * a * c
        sq = np.sqrt(np.where(disc >= 0, disc, np.nan))
        t1 = (-b - sq) / (2 * a)
        t2 = (-b + sq) / (2 * a)
    bad = (np.abs(a) < 1e-14)
    t1 = np.where(bad, np.nan, t1)
    t2 = np.where(bad, np.nan, t2)
    return t1, t2


class Cyl:
    """Cylinder along axis 'z' (c = (x, y), z0, h) or 'x' (c = (y, z), through all, +-span)."""

    def __init__(self, axis, c, d, z0=None, h=None, span=400.0):
        self.ax = 2 if axis == "z" else 0
        self.o = (0, 1) if self.ax == 2 else (1, 2)          # the two radial axes
        self.c = np.asarray(c, float)
        self.r = d / 2.0
        if self.ax == 2:
            self.a0, self.a1 = z0, z0 + h
        else:
            self.a0, self.a1 = -span, span

    def inside(self, P, closed=False):
        d2 = (P[:, self.o[0]] - self.c[0]) ** 2 + (P[:, self.o[1]] - self.c[1]) ** 2
        a = P[:, self.ax]
        if closed:
            return (d2 <= self.r ** 2 + 1e-9) & (a >= self.a0 - 1e-9) & (a <= self.a1 + 1e-9)
        return (d2 < self.r ** 2 - 1e-9) & (a > self.a0 + 1e-9) & (a < self.a1 - 1e-9)

    def breaks(self, P, w):
        i, j = self.o
        dx, dy = P[:, i] - self.c[0], P[:, j] - self.c[1]
        a = np.full(len(P), w[i] ** 2 + w[j] ** 2)
        t1, t2 = _quad(a, 2 * (dx * w[i] + dy * w[j]), dx * dx + dy * dy - self.r ** 2)
        with np.errstate(divide="ignore", invalid="ignore"):
            e0 = (self.a0 - P[:, self.ax]) / w[self.ax]
            e1 = (self.a1 - P[:, self.ax]) / w[self.ax]
        t = np.stack([t1, t2, e0, e1], axis=1)
        t[~np.isfinite(t)] = np.nan
        return t

    def bbox(self):
        lo, hi = np.zeros(3), np.zeros(3)
        for k, (oi, cc) in enumerate(zip(self.o, self.c)):
            lo[oi], hi[oi] = cc - self.r, cc + self.r
        lo[self.ax], hi[self.ax] = self.a0, self.a1
        return lo, hi


class Sphere:
    def __init__(self, c, d):
        self.c = np.asarray(c, float)
        self.r = d / 2.0

    def inside(self, P, closed=False):
        d2 = np.sum((P - self.c) ** 2, axis=1)
        return d2 <= self.r ** 2 + 1e-9 if closed else d2 < self.r ** 2 - 1e-9

    def breaks(self, P, w):
        D = P - self.c
        t1, t2 = _quad(np.full(len(P), float(w @ w)), 2 * (D @ w), np.sum(D * D, axis=1) - self.r ** 2)
        return np.stack([t1, t2], axis=1)

    def bbox(self):
        return self.c - self.r, self.c + self.r


class Prism:
    """Sheet: shapely polygon (outline minus holes) extruded 0..t along local Z."""

    def __init__(self, poly, t):
        self.poly = poly
        shapely.prepare(self.poly)
        self.t = t
        segs = []
        for ring in [poly.exterior] + list(poly.interiors):
            c = np.asarray(ring.coords)[:, :2]
            segs.append(np.stack([c[:-1], c[1:]], axis=1))
        self.segs = np.concatenate(segs)                # (E, 2, 2)

    def inside(self, P, closed=False):
        z = P[:, 2]
        if closed:
            return (z >= -1e-9) & (z <= self.t + 1e-9) & shapely.intersects_xy(self.poly, P[:, 0], P[:, 1])
        ok = (z > 1e-9) & (z < self.t - 1e-9)
        out = np.zeros(len(P), bool)
        if ok.any():
            out[ok] = shapely.contains_xy(self.poly, P[ok, 0], P[ok, 1])
        return out

    def breaks(self, P, w):
        with np.errstate(divide="ignore", invalid="ignore"):
            tz = np.stack([(0 - P[:, 2]) / w[2], (self.t - P[:, 2]) / w[2]], axis=1)
        tz[~np.isfinite(tz)] = np.nan
        wxy = w[:2]
        if np.hypot(*wxy) < 1e-12:
            return tz
        A, B = self.segs[:, 0], self.segs[:, 1]
        E = B - A
        den = wxy[0] * E[:, 1] - wxy[1] * E[:, 0]                   # cross(w, e)
        acc = []
        for k in range(0, len(P), 4000):
            Q = P[k:k + 4000, None, :2]
            AP = A[None] - Q                                             # (n, E, 2)
            with np.errstate(divide="ignore", invalid="ignore"):
                s = (AP[..., 0] * E[None, :, 1] - AP[..., 1] * E[None, :, 0]) / den[None]
                u = (AP[..., 0] * wxy[1] - AP[..., 1] * wxy[0]) / den[None]
            acc.append(np.where((u >= -1e-9) & (u <= 1 + 1e-9) & np.isfinite(s), s, np.nan))
        return np.concatenate([tz, np.concatenate(acc, axis=0)], axis=1)

    def bbox(self):
        x0, y0, x1, y1 = self.poly.bounds
        return np.array([x0, y0, 0.0]), np.array([x1, y1, self.t])


# ====================================================================== solids
class Solid:
    """CSG list [(primitive, mode)], mode new / join / cut, applied in order."""

    def __init__(self, feats):
        self.feats = feats
        los, his = zip(*[p.bbox() for p, m in feats if m != "cut"])
        self.lo, self.hi = np.min(los, axis=0), np.max(his, axis=0)

    def inside(self, P):
        res = np.zeros(len(P), bool)
        for p, m in self.feats:
            if m == "cut":
                res &= ~p.inside(P, closed=True)
            else:
                res |= p.inside(P)
        return res

    def breaks(self, P, w):
        return np.concatenate([p.breaks(P, w) for p, m in self.feats], axis=1)


class SheetSolid(Solid):
    def __init__(self, part, seg=24):
        self.part = part
        self.t = part["thickness"]
        outline = Polygon(part["outline"])
        self.circles, self.rings = [], [np.asarray(part["outline"], float)]
        hp = []
        for h in part["holes"]:
            if h["type"] == "circle":
                self.circles.append((np.asarray(h["c"], float), h["d"] / 2.0))
                hp.append(Point(h["c"]).buffer(h["d"] / 2.0, quad_segs=seg // 4))
            else:
                self.rings.append(np.asarray(h["pts"], float))
                hp.append(Polygon(h["pts"]))
        poly = outline.difference(unary_union(hp)) if hp else outline
        if poly.geom_type != "Polygon":
            poly = max(poly.geoms, key=lambda g: g.area)
        Solid.__init__(self, [(Prism(poly, self.t), "new")])

    def candidates(self, w, step):
        """[(pts (n,3), kind, data)] - every sheet edge is real ('sure'); only visibility is tested."""
        out = []
        t = self.t
        for ring in self.rings:
            r = ring if np.allclose(ring[0], ring[-1]) else np.vstack([ring, ring[:1]])
            dense = _densify(r, step)
            for z in (0.0, t):
                out.append((np.column_stack([dense, np.full(len(dense), z)]), "sure", None))
            # vertical edges at sharp corners and at the view silhouette corners
            q = r[:-1]
            n = len(q)
            for k in range(n):
                a, b, c = q[k - 1], q[k], q[(k + 1) % n]
                e0, e1 = _unit(b - a), _unit(c - b)
                if np.linalg.norm(b - a) < 1e-9 or np.linalg.norm(c - b) < 1e-9:
                    continue
                turn = math.degrees(math.acos(max(-1.0, min(1.0, float(e0 @ e1)))))
                n0, n1 = np.array([e0[1], -e0[0]]), np.array([e1[1], -e1[0]])
                sil = np.sign(n0 @ w[:2]) != np.sign(n1 @ w[:2]) and abs(w[2]) < 0.999
                if turn > SHARP_DEG or sil:
                    out.append((_seg3((b[0], b[1], 0.0), (b[0], b[1], t), step), "sure", None))
        nz = _unit(np.cross([0, 0, 1.0], w)) if abs(w[2]) < 0.999 else None
        for c, rr in self.circles:
            m = max(48, int(2 * math.pi * rr / step))
            a = np.linspace(0, 2 * math.pi, m + 1)
            for z in (0.0, t):
                out.append((np.column_stack([c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), np.full(m + 1, z)]), "sure", None))
            if nz is not None:
                for sgn in (1, -1):
                    p = np.array([c[0], c[1], 0.0]) + sgn * rr * nz
                    out.append((_seg3(p, p + [0, 0, t], step), "sure", None))
        return out


class FeatSolid(Solid):
    def __init__(self, part):
        self.part = part
        feats = []
        for f in part["features"]:
            op, mode = f["op"], f["mode"]
            if op == "box":
                feats.append((Box(f["p0"], f["d"]), mode))
            elif op == "cyl" and f.get("axis") == "x":
                feats.append((Cyl("x", f["c"], f["d"]), "cut"))
            elif op == "cyl":
                feats.append((Cyl("z", f["c"], f["d"], f["z0"], f["h"]), mode))
            elif op == "sphere":
                feats.append((Sphere(f["c"], f["d"]), mode))
            elif op == "straws":            # straw pack drawn as its envelope block
                lo = f["x0"] - f["od"] / 2
                L = (f["n"] - 1) * f["pitch"] + f["od"]
                feats.append((Box((lo, lo, 0), (L, L, f["h"])), mode))
            else:
                raise ValueError("feature %s not supported" % op)
        Solid.__init__(self, feats)
        lo, hi = self.lo, self.hi
        S = [set(), set(), set()]
        for p, m in feats:
            if isinstance(p, Box):
                for k in range(3):
                    S[k].update((round(p.lo[k], 6), round(p.hi[k], 6)))
            elif isinstance(p, Cyl) and p.ax == 2:
                S[2].update((round(p.a0, 6), round(p.a1, 6)))
        for k in range(3):
            S[k].update((round(lo[k], 6), round(hi[k], 6)))
        # sphere / coaxial Z-cylinder intersection heights
        extra_z = set()
        for p, m in feats:
            if isinstance(p, Sphere):
                for q, _ in feats:
                    if isinstance(q, Cyl) and q.ax == 2 and np.hypot(*(q.c - p.c[:2])) < 1e-6 and q.r < p.r:
                        dz = math.sqrt(p.r ** 2 - q.r ** 2)
                        extra_z.update((round(p.c[2] - dz, 6), round(p.c[2] + dz, 6)))
        self.S = [sorted(s) for s in S]
        self.extra_z = sorted(extra_z)

    def candidates(self, w, step):
        out = []
        lo, hi = self.lo, self.hi
        S = self.S
        I3 = np.eye(3)
        # --- grid lines along each axis at every pair of face-plane coordinates
        for a in range(3):
            b, c = [k for k in range(3) if k != a]
            for vb in S[b]:
                if vb < lo[b] - 1e-6 or vb > hi[b] + 1e-6:
                    continue
                for vc in S[c]:
                    if vc < lo[c] - 1e-6 or vc > hi[c] + 1e-6:
                        continue
                    p0 = np.zeros(3)
                    p0[b], p0[c] = vb, vc
                    p1 = p0.copy()
                    p0[a], p1[a] = lo[a], hi[a]
                    pts = _seg3(p0, p1, step)
                    out.append((pts, "crease", (np.tile(I3[b], (len(pts), 1)), np.tile(I3[c], (len(pts), 1)))))
        zs_all = sorted(set(S[2]) | set(self.extra_z))
        for p, m in self.feats:
            if isinstance(p, Cyl):
                ax, (i, j) = p.ax, p.o
                levels = [z for z in zs_all if p.a0 - 1e-6 <= z <= p.a1 + 1e-6] if ax == 2 else [x for x in S[0]]
                mm = max(48, int(2 * math.pi * p.r / step))
                ang = np.linspace(0, 2 * math.pi, mm + 1)
                rad = np.zeros((mm + 1, 3))
                rad[:, i], rad[:, j] = np.cos(ang), np.sin(ang)
                for lv in levels:
                    pts = np.zeros((mm + 1, 3))
                    pts[:, i] = p.c[0] + p.r * np.cos(ang)
                    pts[:, j] = p.c[1] + p.r * np.sin(ang)
                    pts[:, ax] = lv
                    out.append((pts, "crease", (rad, np.tile(I3[ax], (mm + 1, 1)))))
                a_lo, a_hi = (max(p.a0, lo[ax]), min(p.a1, hi[ax]))
                # lines where box face planes cut the cylinder wall
                for k_plane, k_other in ((i, j), (j, i)):
                    cp = p.c[0] if k_plane == i else p.c[1]
                    co = p.c[1] if k_plane == i else p.c[0]
                    for v in S[k_plane]:
                        dd = p.r ** 2 - (v - cp) ** 2
                        if dd <= 1e-9:
                            continue
                        for sg in (1, -1):
                            p0 = np.zeros(3)
                            p0[k_plane], p0[k_other] = v, co + sg * math.sqrt(dd)
                            p1 = p0.copy()
                            p0[ax], p1[ax] = a_lo, a_hi
                            pts = _seg3(p0, p1, step)
                            e = [k for k in range(3) if k != ax]
                            out.append((pts, "crease", (np.tile(I3[e[0]], (len(pts), 1)), np.tile(I3[e[1]], (len(pts), 1)))))
                # silhouettes for this view
                axv = I3[ax]
                if abs(w @ axv) < 0.999:
                    nrm = _unit(np.cross(axv, w))
                    for sg in (1, -1):
                        base = np.zeros(3)
                        base[i], base[j] = p.c[0], p.c[1]
                        base = base + sg * p.r * nrm
                        p0, p1 = base.copy(), base.copy()
                        p0[ax], p1[ax] = a_lo, a_hi
                        pts = _seg3(p0, p1, step)
                        out.append((pts, "sil", np.tile(sg * nrm, (len(pts), 1))))
            elif isinstance(p, Sphere):
                mm = max(64, int(2 * math.pi * p.r / step))
                ang = np.linspace(0, 2 * math.pi, mm + 1)
                for z in zs_all:
                    dz = z - p.c[2]
                    if abs(dz) >= p.r - 1e-6:
                        continue
                    rr = math.sqrt(p.r ** 2 - dz ** 2)
                    rad = np.column_stack([np.cos(ang), np.sin(ang), np.zeros(mm + 1)])
                    pts = p.c + np.column_stack([rr * np.cos(ang), rr * np.sin(ang), np.full(mm + 1, dz)])
                    out.append((pts, "crease", (rad, np.tile(I3[2], (mm + 1, 1)))))
                e1 = _unit(np.cross(w, [0, 0, 1.0]) if abs(w[2]) < 0.999 else np.cross(w, [1.0, 0, 0]))
                e2 = np.cross(w, e1)
                ring = np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2
                out.append((p.c + p.r * ring, "sil", ring))
        return out


def _seg3(p0, p1, step):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    n = max(2, int(math.ceil(np.linalg.norm(p1 - p0) / step)) + 1)
    t = np.linspace(0, 1, n)[:, None]
    return p0 * (1 - t) + p1 * t


def _densify(poly2, step):
    out = []
    for a, b in zip(poly2[:-1], poly2[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        t = np.linspace(0, 1, n + 1)[:-1, None]
        out.append(a * (1 - t) + b * t)
    out.append(poly2[-1:])
    return np.concatenate(out)


_CACHE = {}


def solid_of(part):
    key = part["id"]
    if key not in _CACHE:
        _CACHE[key] = SheetSolid(part) if part["kind"] == "sheet" else FeatSolid(part)
    return _CACHE[key]


# ====================================================================== instances + classification + visibility
class Inst:
    def __init__(self, part, origin=(0, 0, 0), u=(1, 0, 0), v=(0, 1, 0), name="", group="", offset=(0, 0, 0)):
        self.part = part
        self.pid = part["id"]
        self.name, self.group = name, group
        self.solid = solid_of(part)
        u, v = np.asarray(u, float), np.asarray(v, float)
        self.R = np.column_stack([u, v, np.cross(u, v)])        # local -> world rotation
        self.o = np.asarray(origin, float) + np.asarray(offset, float)
        c = np.array([[x, y, z] for x in (self.solid.lo[0], self.solid.hi[0]) for y in (self.solid.lo[1], self.solid.hi[1])
                      for z in (self.solid.lo[2], self.solid.hi[2])])
        wc = self.to_world(c)
        self.wlo, self.whi = wc.min(0) - 1e-6, wc.max(0) + 1e-6

    def to_world(self, P):
        return P @ self.R.T + self.o

    def to_local(self, P):
        return (P - self.o) @ self.R

    def centre(self):
        return (self.wlo + self.whi) / 2


def _classify(solid, pts, kind, data):
    if kind == "sure":
        return np.ones(len(pts), bool)
    if kind == "sil":
        n = data
        return solid.inside(pts + EPS * n) != solid.inside(pts - EPS * n)
    e1, e2 = data
    probes = pts[:, None, :] + EPS * (np.cos(ANG)[None, :, None] * e1[:, None, :] + np.sin(ANG)[None, :, None] * e2[:, None, :])
    ins = solid.inside(probes.reshape(-1, 3)).reshape(len(pts), 8)
    cnt = ins.sum(1)
    trans = (ins != np.roll(ins, 1, axis=1)).sum(1)
    flat = (cnt == 4) & (trans == 2)
    return (cnt > 0) & (cnt < 8) & ~flat


def _occluded(Pw, w, insts):
    """True where the ray from Pw toward the viewer (direction w) passes through material of any instance."""
    hidden = np.zeros(len(Pw), bool)
    for ins in insts:
        with np.errstate(divide="ignore", invalid="ignore"):
            t0 = (ins.wlo - Pw) / w
            t1 = (ins.whi - Pw) / w
        tmin = np.where(np.isnan(t0), -np.inf, np.minimum(t0, t1))
        tmax = np.where(np.isnan(t0), np.inf, np.maximum(t0, t1))
        # axes with w == 0: the point must lie inside the slab
        zero = np.abs(w) < 1e-12
        okz = np.all(~zero | ((Pw >= ins.wlo) & (Pw <= ins.whi)), axis=1)
        tn, tf = tmin[:, ~zero].max(1) if (~zero).any() else np.zeros(len(Pw)), tmax[:, ~zero].min(1) if (~zero).any() else np.full(len(Pw), np.inf)
        cand = np.where(okz & (tf > 1e-6) & (tn <= tf) & ~hidden)[0]
        if not len(cand):
            continue
        wl = w @ ins.R
        for k in range(0, len(cand), 6000):
            idx = cand[k:k + 6000]
            Pl = ins.to_local(Pw[idx])
            b = ins.solid.breaks(Pl, wl)
            b = np.where(b > 1e-7, b, np.nan)
            b = np.concatenate([np.zeros((len(idx), 1)), b], axis=1)
            b.sort(axis=1)                                   # nan last
            mid = (b[:, :-1] + b[:, 1:]) / 2
            ok = np.isfinite(mid) & ((b[:, 1:] - b[:, :-1]) > 1e-6)
            r, c = np.nonzero(ok)
            if not len(r):
                continue
            q = Pl[r] + mid[r, c][:, None] * wl[None, :]
            inside = ins.solid.inside(q)
            occ = np.zeros(len(idx), bool)
            np.logical_or.at(occ, r, inside)
            hidden[idx[occ]] = True
    return hidden


def _runs(P2, edge, hid):
    """Split a sampled curve into visible / hidden polylines."""
    vis_l, hid_l = [], []
    n = len(P2)
    i = 0
    while i < n:
        if not edge[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and edge[j + 1] and hid[j + 1] == hid[i]:
            j += 1
        if j == i:                  # single grazing sample (hole wall meeting a face seen edge-on): not a line
            i += 1
            continue
        pts = [P2[i]] if i == 0 or not edge[i - 1] else [(P2[i - 1] + P2[i]) / 2, P2[i]]
        pts += list(P2[i + 1:j + 1])
        if j + 1 < n and edge[j + 1]:
            pts.append((P2[j] + P2[j + 1]) / 2)
        if len(pts) >= 2:
            arr = np.asarray(pts)
            if np.ptp(arr[:, 0]) + np.ptp(arr[:, 1]) > 1e-3:
                (hid_l if hid[i] else vis_l).append(_simplify(arr))
        i = j + 1
    return vis_l, hid_l


def _simplify(arr, tol=1e-4):
    """Drop interior points that are collinear with their neighbours (keeps the PDF small)."""
    if len(arr) <= 2:
        return arr
    keep = [0]
    for k in range(1, len(arr) - 1):
        a, b, c = arr[keep[-1]], arr[k], arr[k + 1]
        ab, bc = b - a, c - b
        lab, lbc = np.hypot(*ab), np.hypot(*bc)
        if lab < 1e-9 or lbc < 1e-9:            # duplicate point
            continue
        if abs(ab[0] * bc[1] - ab[1] * bc[0]) > tol * lab * lbc or ab @ bc < 0:   # turn or reversal
            keep.append(k)
    keep.append(len(arr) - 1)
    return arr[keep]


def project(insts, right, up, step=None, occluders=None, hidden_for=None, only=None):
    """Hidden-line projection of instances. Returns ([(inst, visible, hidden)], (lo, hi)).

    occluders: instances that can hide edges (default: insts).  hidden_for(inst) -> bool: compute hidden lines for it.
    only: subset of insts whose edges are drawn (default: all)."""
    right, up = _unit(right), _unit(up)
    w = np.cross(right, up)                 # toward the viewer
    occluders = insts if occluders is None else occluders
    draw = insts if only is None else only
    if step is None:
        lo = np.min([i.wlo for i in draw], axis=0)
        hi = np.max([i.whi for i in draw], axis=0)
        step = max(float(np.max(hi - lo)) / 900.0, 0.02)
    res, allp = [], []
    for ins in draw:
        wl = w @ ins.R
        curves = ins.solid.candidates(wl, step)
        if not curves:
            res.append((ins, [], []))
            continue
        lens = [len(c[0]) for c in curves]
        edge = np.concatenate([_classify(ins.solid, c[0], c[1], c[2]) for c in curves])
        Pl = np.concatenate([c[0] for c in curves])
        Pw = ins.to_world(Pl)
        hid = np.zeros(len(Pw), bool)
        sel = np.where(edge)[0]
        if len(sel):
            hid[sel] = _occluded(Pw[sel], w, occluders)
        P2 = np.column_stack([Pw @ right, Pw @ up])
        V, H = [], []
        k = 0
        for n in lens:
            v, h = _runs(P2[k:k + n], edge[k:k + n], hid[k:k + n])
            V += v
            if hidden_for is None or hidden_for(ins):
                H += h
            k += n
        res.append((ins, V, H))
        for pl in V + H:
            allp.append(pl)
    if allp:
        A = np.concatenate(allp)
        bounds = (A.min(0), A.max(0))
    else:
        bounds = (np.zeros(2), np.ones(2))
    return res, bounds


def view(part, right, up, step=None):
    """Single part in its own frame: (visible polylines, hidden polylines, (lo, hi)) - the hlr.view API."""
    ins = Inst(part)
    if step is None:
        span = float(np.max(ins.whi - ins.wlo))
        step = max(span / 700.0, 0.02)
    res, b = project([ins], right, up, step=step)
    _, V, H = res[0]
    return V, H, b


# ====================================================================== assembly
def assembly(spec, explode=None, skip=()):
    """World instances of the whole tunnel. explode: {group: (dx, dy, dz)} offsets."""
    out = []
    for it in spec["instances"]:
        if it["part"] in skip or it["part"] not in spec["parts"]:
            continue
        off = (explode or {}).get(it["group"], (0, 0, 0))
        out.append(Inst(spec["parts"][it["part"]], it["origin"], it["u"], it["v"], it["name"], it["group"], off))
    return out
