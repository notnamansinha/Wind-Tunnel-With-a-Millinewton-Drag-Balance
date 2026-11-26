"""Tiny software renderer for the LEGO-style assembly manual (no OpenGL needed).

Orthographic camera, vectorised scan-line z-buffer in numpy, flat shading, crisp outlines where the smooth surface
patch changes (faces are grouped into patches by dihedral angle, so cylinders stay clean), two depth-peeled layers
for clear acrylic and the fibreglass screens, 2x supersampling.

    img, cam = render(objs, view=(-0.55, -1, 0.7), size=(1600, 1000))
    cam.p(point3d) -> (x, y) pixel position in the supersampled canvas (for annotations); cam.ss is the factor.
    finish(img) -> anti-aliased final image (size)

Obj fields: V (n,3) world mm, F (m,3) int (outward CCW), color (r,g,b 0-1), alpha (1 = opaque), ghost (fade it),
tint (0..1 warm highlight), fit (counts for the auto zoom).
"""
from dataclasses import dataclass, field

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage

BIG = np.iinfo(np.int64).max
GHOST_BG = np.array([0.94, 0.95, 0.97], np.float32)
DARK = np.array([0.09, 0.09, 0.11], np.float32)
GREY = np.array([0.66, 0.68, 0.72], np.float32)


@dataclass
class Obj:
    V: np.ndarray
    F: np.ndarray
    color: tuple = (0.8, 0.65, 0.42)
    alpha: float = 1.0
    ghost: bool = False
    line: tuple = None
    fit: bool = True
    name: str = ""
    tint: float = 0.0

    def moved(self, d):
        o = Obj(**{k: getattr(self, k) for k in self.__dataclass_fields__})
        o.V = self.V + np.asarray(d, float)
        return o

    def copy(self, **kw):
        o = Obj(**{k: getattr(self, k) for k in self.__dataclass_fields__})
        for k, v in kw.items():
            setattr(o, k, v)
        return o


@dataclass
class Cam:
    right: np.ndarray
    up: np.ndarray
    fwd: np.ndarray
    scale: float               # px (supersampled) per mm
    cx: float
    cy: float
    W: int
    H: int
    ss: int = 2
    extra: dict = field(default_factory=dict)

    def p(self, P):
        P = np.asarray(P, float)
        x = (P @ self.right - self.cx) * self.scale + self.W / 2
        y = self.H / 2 - (P @ self.up - self.cy) * self.scale
        return np.array([x, y]) if P.ndim == 1 else np.stack([x, y], -1)

    def dir2d(self, d):
        """screen direction (unit, y down) of a 3-D direction."""
        d = np.asarray(d, float)
        v = np.array([d @ self.right, -(d @ self.up)])
        n = np.linalg.norm(v)
        return v / n if n > 1e-9 else v


def make_cam(view, up_hint=(0, 0, 1)):
    c = np.asarray(view, float)
    c /= np.linalg.norm(c)
    f = -c
    r = np.cross(f, up_hint)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(f, (0, 1, 0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f


_PATCH = {}


def patches(V, F, max_deg=40.0):
    """smooth-patch label per face (faces joined across edges whose dihedral angle is below max_deg)."""
    key = (id(F), len(F), len(V))
    hit = _PATCH.get(key)
    if hit is not None and hit[0] is F:
        return hit[1]
    tm = trimesh.Trimesh(vertices=V, faces=F, process=False)
    adj = tm.face_adjacency
    ang = tm.face_adjacency_angles
    keep = adj[ang < np.radians(max_deg)]
    lab = trimesh.graph.connected_component_labels(keep, node_count=len(F)) if len(F) else np.zeros(0, int)
    _PATCH[key] = (F, lab)
    return lab


# ------------------------------------------------------------------------------------------------ rasteriser
def _raster(X, Y, Dz, tris, W, H, chunk=40000):
    """yield (pix, depth, tri) fragments for triangles (screen coords X right, Y down, depth Dz)."""
    for s in range(0, len(tris), chunk):
        t = tris[s:s + chunk]
        x = X[t]
        y = Y[t]
        z = Dz[t]
        x0, x1, x2 = x[:, 0], x[:, 1], x[:, 2]
        y0, y1, y2 = y[:, 0], y[:, 1], y[:, 2]
        z0, z1, z2 = z[:, 0], z[:, 1], z[:, 2]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        ok = np.abs(det) > 1e-9
        with np.errstate(divide="ignore", invalid="ignore"):
            A = ((z1 - z0) * (y2 - y0) - (z2 - z0) * (y1 - y0)) / det
            B = ((x1 - x0) * (z2 - z0) - (x2 - x0) * (z1 - z0)) / det
        C = z0 - A * x0 - B * y0
        j0 = np.clip(np.ceil(y.min(1) - 0.5), 0, H).astype(np.int64)
        j1 = np.clip(np.ceil(y.max(1) - 0.5), 0, H).astype(np.int64)
        nr = np.where(ok, j1 - j0, 0)
        tot = int(nr.sum())
        if tot == 0:
            continue
        ti = np.repeat(np.arange(len(t)), nr)
        start = np.repeat(np.cumsum(nr) - nr, nr)
        row = j0[ti] + (np.arange(tot) - start)
        yc = row + 0.5
        xl = np.full(tot, np.inf)
        xr = np.full(tot, -np.inf)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ya, yb, xa, xb = y[ti, a], y[ti, b], x[ti, a], x[ti, b]
            lo, hi = np.minimum(ya, yb), np.maximum(ya, yb)
            v = (yc >= lo) & (yc < hi)
            with np.errstate(divide="ignore", invalid="ignore"):
                xi = xa + (yc - ya) * (xb - xa) / (yb - ya)
            xl = np.where(v, np.minimum(xl, xi), xl)
            xr = np.where(v, np.maximum(xr, xi), xr)
        good = np.isfinite(xl) & np.isfinite(xr)
        i0 = np.where(good, np.clip(np.ceil(xl - 0.5), 0, W), 0).astype(np.int64)
        i1 = np.where(good, np.clip(np.ceil(xr - 0.5), 0, W), 0).astype(np.int64)
        n = np.maximum(i1 - i0, 0)
        tot2 = int(n.sum())
        if tot2 == 0:
            continue
        fi = np.repeat(ti, n)
        st = np.repeat(np.cumsum(n) - n, n)
        col = np.repeat(i0, n) + (np.arange(tot2) - st)
        rw = np.repeat(row, n)
        d = A[fi] * (col + 0.5) + B[fi] * (rw + 0.5) + C[fi]
        yield rw * W + col, d, fi + s


def _zpass(X, Y, Dz, tris, W, H, dmin, dscale, limit=None, after=None, eps=0.05):
    zb = np.full(W * H, BIG, np.int64)
    for pix, d, fi in _raster(X, Y, Dz, tris, W, H):
        m = None
        if limit is not None:
            m = d < limit[pix] - eps
        if after is not None:
            m2 = d > after[pix] + eps
            m = m2 if m is None else (m & m2)
        if m is not None:
            pix, d, fi = pix[m], d[m], fi[m]
        q = np.clip((d - dmin) * dscale, 0, 2 ** 40 - 1).astype(np.int64)
        np.minimum.at(zb, pix, (q << 22) | fi)
    empty = zb == BIG
    face = np.where(empty, -1, zb & ((1 << 22) - 1))
    dep = np.where(empty, np.inf, (zb >> 22) / dscale + dmin).astype(np.float32)
    return face, dep


def _edges(patch, dep, ghostpx, W, H, dtol=3.0):
    """(dark, grey) edge masks: patch label changes (-1 = empty) or depth jumps; dark when a non-ghost touches it."""
    p = patch.reshape(H, W)
    d = dep.reshape(H, W)
    g = ghostpx.reshape(H, W)
    dark = np.zeros((H, W), bool)
    grey = np.zeros((H, W), bool)
    for sa, sb in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))),
                   ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        pa, pb = p[sa], p[sb]
        m = pa != pb
        same = (~m) & (pa >= 0)
        with np.errstate(invalid="ignore"):
            m |= same & (np.abs(d[sa] - d[sb]) > dtol)
        nd = m & ~(g[sa] & g[sb])
        gr = m & ~nd
        dark[sa] |= nd
        dark[sb] |= nd
        grey[sa] |= gr
        grey[sb] |= gr
    return dark, grey


def render(objs, view=(-0.55, -1.0, 0.7), size=(1600, 1000), ss=2, margin=0.05, scale=None, center=None,
           light=(-0.35, -0.6, 0.85), line_px=1.2, fit_pts=None, up_hint=(0, 0, 1)):
    """Render objs; returns (RGBA PIL image at size*ss, Cam). Draw annotations on it, then finish()."""
    W, H = size[0] * ss, size[1] * ss
    r, u, f = make_cam(view, up_hint)
    objs = [o for o in objs if o is not None and len(o.F)]
    fitV = np.concatenate([o.V for o in objs if o.fit] or [o.V for o in objs]) if fit_pts is None else np.asarray(fit_pts, float)
    sx, sy = fitV @ r, fitV @ u
    if scale is None:
        w, h = sx.max() - sx.min(), sy.max() - sy.min()
        scale_ss = min(W * (1 - 2 * margin) / max(w, 1e-6), H * (1 - 2 * margin) / max(h, 1e-6))
    else:
        scale_ss = scale * ss
    if center is None:
        cx, cy = (sx.max() + sx.min()) / 2, (sy.max() + sy.min()) / 2
    else:
        c = np.asarray(center, float)
        cx, cy = c @ r, c @ u
    cam = Cam(r, u, f, scale_ss, cx, cy, W, H, ss)

    offs, Vs, Fs, fobj, pl = 0, [], [], [], []
    poff = 0
    for k, o in enumerate(objs):
        Vs.append(o.V)
        Fs.append(o.F + offs)
        fobj.append(np.full(len(o.F), k))
        lab = patches(o.V, o.F)
        pl.append(lab + poff)
        poff += (lab.max() + 1) if len(lab) else 0
        offs += len(o.V)
    V = np.concatenate(Vs)
    Fa = np.concatenate(Fs)
    fob = np.concatenate(fobj)
    fpatch = np.concatenate(pl)
    P = cam.p(V)
    X, Y = P[:, 0], P[:, 1]
    Dz = V @ f
    a, b, c = V[Fa[:, 0]], V[Fa[:, 1]], V[Fa[:, 2]]
    N = np.cross(b - a, c - a)
    nl = np.linalg.norm(N, axis=1)
    N = N / np.where(nl > 0, nl, 1)[:, None]
    front = (N @ f) < 0
    alpha = np.array([o.alpha for o in objs])
    ghost = np.array([o.ghost for o in objs])
    opaque_f = alpha[fob] >= 0.999
    dmin, dmax = Dz.min() - 1, Dz.max() + 1
    dscale = (2 ** 40 - 2) / (dmax - dmin)

    # per-face colour (flat shading, ghosting, highlight tint)
    L = np.asarray(light, float)
    L /= np.linalg.norm(L)
    Nv = np.where(((N @ f) > 0)[:, None], -N, N)            # transparent back faces shade like front faces
    shade = 0.52 + 0.36 * np.clip(Nv @ L, 0, 1) + 0.16 * np.clip(-(Nv @ f), 0, 1)
    cols = np.array([o.color for o in objs], float)[fob]
    frgb = np.clip(cols * shade[:, None], 0, 1)
    gf = ghost[fob]
    frgb[gf] = 0.40 * frgb[gf] + 0.60 * GHOST_BG
    tint = np.array([o.tint for o in objs])[fob]
    frgb = frgb * (1 - 0.3 * tint[:, None]) + 0.3 * tint[:, None] * np.array([1.0, 0.86, 0.25])
    frgb = frgb.astype(np.float32)

    lw = max(1, int(round(line_px * ss)))

    def outline(face, dep):
        has = face >= 0
        fc = np.maximum(face, 0)
        patch = np.where(has, fpatch[fc], -1)
        gpx = np.where(has, gf[fc], True)
        dk, gr = _edges(patch, dep, gpx, W, H)
        if lw > 1:
            dk = ndimage.binary_dilation(dk, iterations=lw - 1)
            gr = ndimage.binary_dilation(gr, iterations=lw - 1)
        return dk.ravel(), (gr & ~dk).ravel()

    # opaque pass (back faces culled)
    tri_o = np.where(opaque_f & front)[0]
    if len(tri_o):
        face, dep = _zpass(X, Y, Dz, Fa[tri_o], W, H, dmin, dscale)
        face = np.where(face >= 0, tri_o[np.maximum(face, 0)], -1)
    else:
        face, dep = np.full(W * H, -1, np.int64), np.full(W * H, np.inf, np.float32)
    has = face >= 0
    rgb = np.where(has[:, None], frgb[np.maximum(face, 0)], np.float32(1.0))
    A = has.astype(np.float32)
    dk, gr = outline(face, dep)
    rgb[gr] = GREY
    rgb[dk] = DARK
    A[gr | dk] = 1.0

    # transparent layers (both faces drawn, two peeled layers, far one first)
    tri_t = np.where(~opaque_f)[0]
    if len(tri_t):
        f1, d1 = _zpass(X, Y, Dz, Fa[tri_t], W, H, dmin, dscale, limit=dep)
        f2, d2 = _zpass(X, Y, Dz, Fa[tri_t], W, H, dmin, dscale, limit=dep, after=d1)
        for fl, dl in ((f2, d2), (f1, d1)):
            hv = fl >= 0
            if not hv.any():
                continue
            fl = np.where(hv, tri_t[np.maximum(fl, 0)], -1)
            ix = np.nonzero(hv)[0]
            fc = fl[ix]
            al = (alpha[fob[fc]] * np.where(gf[fc], 0.55, 1.0)).astype(np.float32)[:, None]
            rgb[ix] = rgb[ix] * (1 - al) + frgb[fc] * al
            A[ix] = np.maximum(A[ix], np.minimum(1.0, al[:, 0] * 1.8))
            dk, gr = outline(fl, dl)
            for msk, colr in ((gr, GREY), (dk, DARK * 0.6 + np.array([0.05, 0.25, 0.4], np.float32) * 0.4)):
                jx = np.nonzero(msk)[0]
                if not len(jx):
                    continue
                near = np.maximum(fl[jx], 0)
                ln = np.where((fl[jx] >= 0) & gf[near], 0.45, 0.80).astype(np.float32)[:, None]
                rgb[jx] = rgb[jx] * (1 - ln) + colr * ln
                A[jx] = np.maximum(A[jx], ln[:, 0])

    img = np.dstack([rgb.reshape(H, W, 3), A.reshape(H, W)])
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA")
    cam.extra["depth"] = dep.reshape(H, W)
    return im, cam


def finish(im, ss=2):
    """downsample the supersampled RGBA canvas (box filter on premultiplied colour, so edges stay clean)."""
    W, H = im.size
    a = np.asarray(im).astype(np.float32) / 255.0
    a = a[:H // ss * ss, :W // ss * ss]
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    s = pm.reshape(H // ss, ss, W // ss, ss, 4).mean(axis=(1, 3))
    al = s[..., 3:4]
    s[..., :3] = np.where(al > 1e-3, s[..., :3] / np.maximum(al, 1e-3), 1.0)
    return Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8), "RGBA")
