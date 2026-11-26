"""Hidden-line orthographic projection of a triangle mesh (exported from Fusion).

view(mesh, right, up) -> (visible_segments, hidden_segments) in view mm coordinates,
where the viewer looks along -(right x up). Feature edges = sharp edges (> 20 deg) +
silhouettes; visibility by a depth buffer.
"""
import numpy as np
import trimesh


def _zbuffer(tri2, depth, x0, y0, px, W, H):
    zb = np.full((H, W), -np.inf)
    for t, d in zip(tri2, depth):
        xs = (t[:, 0] - x0) / px
        ys = (t[:, 1] - y0) / px
        i0, i1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), W - 1))
        j0, j1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), H - 1))
        if i1 < i0 or j1 < j0:
            continue
        gx, gy = np.meshgrid(np.arange(i0, i1 + 1) + 0.5, np.arange(j0, j1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = zip(xs, ys)
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not inside.any():
            continue
        z = l1 * d[0] + l2 * d[1] + l3 * d[2]
        sub = zb[j0:j1 + 1, i0:i1 + 1]
        np.maximum(sub, np.where(inside, z, -np.inf), out=sub)
    return zb


def view(mesh, right, up, sharp_deg=20.0, px=None, tol=None):
    right = np.asarray(right, float)
    up = np.asarray(up, float)
    toward = np.cross(right, up)          # direction from object to viewer
    R = np.vstack([right, up, toward])
    V = mesh.vertices @ R.T
    N = mesh.face_normals @ R.T
    adj = mesh.face_adjacency
    E = mesh.face_adjacency_edges
    ang = mesh.face_adjacency_angles
    f1, f2 = adj[:, 0], adj[:, 1]
    sharp = ang > np.radians(sharp_deg)
    sil = (N[f1, 2] > 1e-6) != (N[f2, 2] > 1e-6)
    sel = sharp | sil
    edges = E[sel]
    is_sil = (sil & ~sharp)[sel]
    # boundary edges of open meshes
    if not mesh.is_watertight:
        b = trimesh.grouping.group_rows(mesh.edges_sorted, require_count=1)
        edges = np.vstack([edges, mesh.edges_sorted[b]])
        is_sil = np.concatenate([is_sil, np.zeros(len(b), bool)])
    lo, hi = V[:, :2].min(0), V[:, :2].max(0)
    span = float(max(hi - lo))
    if px is None:
        px = max(span / 1600.0, 0.02)
    if tol is None:
        tol = max(0.15, 3 * px)
    W, H = int((hi[0] - lo[0]) / px) + 3, int((hi[1] - lo[1]) / px) + 3
    tri = V[mesh.faces]
    front = N[:, 2] > 1e-9
    zb = _zbuffer(tri[front][:, :, :2], tri[front][:, :, 2], lo[0] - px, lo[1] - px, px, W, H)
    vis, hid = [], []
    for (a, b), silhouette in zip(edges, is_sil):
        p, q = V[a], V[b]
        L = np.hypot(*(q[:2] - p[:2]))
        if L < 1e-6:
            continue
        n = int(min(max(L / (px * 2), 2), 400))
        t = (np.arange(n) + 0.5) / n
        pts = p[None, :] * (1 - t[:, None]) + q[None, :] * t[:, None]
        ii = np.clip(((pts[:, 0] - lo[0] + px) / px).astype(int), 0, W - 1)
        jj = np.clip(((pts[:, 1] - lo[1] + px) / px).astype(int), 0, H - 1)
        if silhouette:
            # a silhouette is visible if some neighbouring pixel is not in front of it
            zref = np.full(n, np.inf)
            for dj in (-2, 0, 2):
                for di in (-2, 0, 2):
                    zref = np.minimum(zref, zb[np.clip(jj + dj, 0, H - 1), np.clip(ii + di, 0, W - 1)])
        else:
            zref = zb[jj, ii]
        visible = pts[:, 2] >= zref - tol
        # split into runs
        k = 0
        while k < n:
            m = k
            while m + 1 < n and visible[m + 1] == visible[k]:
                m += 1
            t0 = (k) / n
            t1 = (m + 1) / n
            seg = (p[:2] * (1 - t0) + q[:2] * t0, p[:2] * (1 - t1) + q[:2] * t1)
            (vis if visible[k] else hid).append(seg)
            k = m + 1
    return vis, hid, (lo, hi)


def load(path):
    m = trimesh.load(path, force="mesh")
    m.merge_vertices()
    return m
