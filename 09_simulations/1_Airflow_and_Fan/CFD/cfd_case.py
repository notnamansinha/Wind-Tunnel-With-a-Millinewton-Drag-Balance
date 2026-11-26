"""Run one CFD case (grid + phases), drive the fan model, time-average and reduce the 3-D fields.

A case = one grid (dx, with / without the cube) and one or more phases:
  {"name": "fan100", "mode": "fan", "speed": 1.0, "t_dev": s, "t_avg": s}     fan curve -> operating point
  {"name": "q5", "mode": "fixedQ", "Q": m3/s, "t_dev": s, "t_avg": s}          flow held at Q (PI on the jump)
Each phase writes results/<case>_<phase>.npz (planes, lines, layer integrals) and .json (scalars, history).
"""
import json
import math
import time
from pathlib import Path

import numpy as np

import lbm3d as L

RES = L.HERE / "results"


class Logger:
    def __init__(self, path):
        self.f = open(path, "a", encoding="utf-8")

    def __call__(self, *a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        self.f.write(s + "\n")
        self.f.flush()


def plane_probe(g, xs):
    """node indices of the fluid cells of the layers nearest to the stations xs."""
    idx, owner = [], []
    for p, x in enumerate(xs):
        i = int(np.argmin(np.abs(g.xc - x)))
        jj, kk = np.nonzero(g.flag[i] == L.FLUID)
        idx.append((i * g.ny + jj) * g.nz + kk)
        owner.append(np.full(jj.size, p))
    return np.concatenate(idx).astype(np.int32), np.concatenate(owner)


def run_case(case, dx, cube, phases, Q0, U_lb=0.08, Cs=0.10, allow_provisional=False, ibb=True, omega_bulk=1.0):
    RES.mkdir(exist_ok=True)
    log = Logger(RES / ("%s.log" % case))
    D = L.load_design(allow_provisional)
    g = L.Grid(D, dx, cube, ibb)
    P = L.Params(g, U_lb=U_lb, Cs=Cs, omega_bulk=omega_bulk)
    log("=" * 80)
    log("case %s  dx %.3f mm  cube %s  provisional_geometry %s" % (case, dx, cube, D["provisional"]))
    log("grid", json.dumps(g.summary()))
    log("params", json.dumps(P.as_dict()))
    S = L.Solver(g, P, log)
    log("device %s, memory %.2f GB" % (S.dev.name, S.mem_GB))
    S.init(Q0)
    A_ts = (D["A"] * 1e-3) ** 2
    xs_q = [x for x in (55, 150, 230, D["x_ts0"] + 10, D["x_model"] - 30, D["x_model"] + 40, D["x_ts1"],
                        D["x_dif0"] + 50, D["x_dif0"] + 120, D["J4"] - 1)]
    pidx, owner = plane_probe(g, xs_q)
    probe = S.make_probe(pidx)
    npl = len(xs_q)
    jj, kk = np.nonzero(g.flag[g.nx - 2] == L.FLUID)                  # fan-face layer (inward of the outlet)
    oprobe = S.make_probe(((g.nx - 2) * g.ny + jj) * g.nz + kk)
    jj, kk = np.nonzero(g.flag[1] == L.FLUID)                          # first interior layer of the inlet duct
    iprobe = S.make_probe((1 * g.ny + jj) * g.nz + kk)
    # point probes for convergence: test-section core ahead of the model, wake, diffuser near the top wall
    j0 = g.iy0()
    k0 = j0
    kz20 = int(np.argmin(np.abs(g.zc - g.bias - 20)))
    pts = {"core_upstream": (D["x_model"] - 30, j0, k0), "core_above_model": (D["x_model"], j0, kz20),
           "wake_1.5D": (D["x_model"] + 6 + 18, j0, k0)}
    p_idx = []
    for nm, (x, j, k) in pts.items():
        i = int(np.argmin(np.abs(g.xc - x)))
        p_idx.append(g.index(i, j, k))
    pprobe = S.make_probe(np.array(p_idx, np.int32))
    dx_m = dx * 1e-3
    results = []
    ctrl_every = 20
    pt0 = P.pt_target(Q0, phases[0].get("speed", 1.0) or 1.0)
    S.set_pout(pt0 - 0.5 * P.rho * (Q0 / P.A_fan) ** 2)
    t_wall0 = time.time()
    for ph in phases:
        n_dev = int(round(ph["t_dev"] / P.dt))
        n_avg = int(round(ph["t_avg"] / P.dt))
        hist = {"t": [], "Q": [], "Q_planes_spread": [], "p_out": [], "pt_face": [], "pt_inlet": [], "probes": []}
        base = S.p_out
        integ = 0.0
        ptf_f, Q_f, pti_f = None, None, None
        filt = min(1.0, ctrl_every * P.dt / ph.get("filter_tau", 0.002))
        relax = ph.get("relax", 0.1)
        if ph["mode"] == "fixedP":
            S.set_pout(ph["p_out"])
        log("phase %s: %s, %d + %d steps (dt %.3e s)" % (ph["name"], ph["mode"], n_dev, n_avg, P.dt))
        S.reset_avg()
        t0 = time.time()
        step0 = S.step_count
        total = n_dev + n_avg
        done = 0
        next_log = 0
        while done < total:
            n = min(ctrl_every, total - done)
            avg_every = 10 if done >= n_dev else 0
            S.run(n, avg_every)
            done += n
            out = S.extract(probe)
            mflux = (1.0 + out[:, 0]) * out[:, 1]
            Qp = np.bincount(owner, weights=mflux, minlength=npl) * P.uc * dx_m * dx_m
            Q = float(Qp.mean())
            of = S.extract(oprobe)
            mo = (1.0 + of[:, 0]) * of[:, 1]
            ptf = float(((np.log1p(of[:, 0]) / 3.0 + 0.5 * (of[:, 1] ** 2 + of[:, 2] ** 2 + of[:, 3] ** 2)) * mo).sum() / mo.sum()) * P.P0
            fi = S.extract(iprobe)
            mi = (1.0 + fi[:, 0]) * fi[:, 1]
            pti = float(((np.log1p(fi[:, 0]) / 3.0 + 0.5 * (fi[:, 1] ** 2 + fi[:, 2] ** 2 + fi[:, 3] ** 2)) * mi).sum() / mi.sum()) * P.P0
            pti_f = pti if pti_f is None else pti_f + filt * (pti - pti_f)
            S.set_pin(S.p_in - 0.3 * pti_f)
            ptf_f = ptf if ptf_f is None else ptf_f + filt * (ptf - ptf_f)      # low-pass (tau ~ 2 ms) against acoustic noise
            Q_f = Q if Q_f is None else Q_f + filt * (Q - Q_f)
            if ph["mode"] == "fan":
                target = P.pt_target(max(Q_f, 1e-6), ph.get("speed", 1.0))
                S.set_pout(S.p_out + relax * (target - ptf_f))
            elif ph["mode"] == "fixedP":
                pass
            else:
                Qt = ph["Q"]
                Kp = 8.0 * max(abs(base), 5.0) / Qt          # ~4x the system-curve slope 2 p / Q
                err = Qt - Q_f
                integ += (ctrl_every * P.dt / 0.03) * Kp * err
                S.set_pout(base - integ - Kp * err)
            pv = S.extract(pprobe)[:, 1] * P.uc
            hist["t"].append(S.step_count * P.dt)
            hist["Q"].append(Q)
            hist["Q_planes_spread"].append(float(Qp.max() - Qp.min()))
            hist["p_out"].append(S.p_out)
            hist["pt_face"].append(ptf)
            hist["pt_inlet"].append(pti)
            hist["probes"].append(pv.tolist())
            if done >= next_log or done >= total:
                el = time.time() - t0
                mlups = g.N * (S.step_count - step0) / max(el, 1e-9) / 1e6
                log("  %s step %6d/%d  t %.4f s  Q %.5f m3/s (%.1f cfm)  v_ts %.3f m/s  pt_face %.2f Pa  probes %s  %.0f MLUPS  %.0f s"
                    % (ph["name"], done, total, S.step_count * P.dt, Q, Q / pd_cfm(), Q / A_ts, ptf,
                       " ".join("%.2f" % v for v in pv), mlups, el))
                next_log += 2000
            if not np.isfinite(Q):
                log("  DIVERGED")
                raise RuntimeError("diverged")
        S.q.finish()
        wall = time.time() - t0
        avg = S.read_avg()
        inst = S.read_inst_plane_y()
        red = reduce_fields(g, P, avg, inst)
        h = {k: np.array(v) for k, v in hist.items()}
        ia = h["t"] > (S.step_count - n_avg) * P.dt - 1e-12
        sc = {"case": case, "phase": ph["name"], "mode": ph["mode"], "speed": ph.get("speed"), "Q_target": ph.get("Q"),
              "dx_mm": dx, "cube": cube, "grid": g.summary(), "params": P.as_dict(), "provisional_geometry": D["provisional"],
              "stations": D["stations"], "sizes": D["sizes"],
              "steps_dev": n_dev, "steps_avg": n_avg, "t_dev_s": ph["t_dev"], "t_avg_s": ph["t_avg"], "n_samples": S.n_avg,
              "wall_time_s": wall, "MLUPS": g.N * (n_dev + n_avg) / wall / 1e6,
              "Q_mean": float(h["Q"][ia].mean()), "Q_std": float(h["Q"][ia].std()),
              "Q_drift_last_vs_first_half": float(h["Q"][ia][len(h["Q"][ia]) // 2:].mean() - h["Q"][ia][:len(h["Q"][ia]) // 2].mean()),
              "Q_planes_spread_mean": float(h["Q_planes_spread"][ia].mean()),
              "pt_face_mean": float(h["pt_face"][ia].mean()), "pt_face_std": float(h["pt_face"][ia].std()),
              "p_out_mean": float(h["p_out"][ia].mean()), "pt_inlet_layer_mean": float(h["pt_inlet"][ia].mean()),
              "p_in_correction_Pa": float(S.p_in),
              "v_test_mean": float(h["Q"][ia].mean() / A_ts), "A_fan_m2": P.A_fan,
              "L_inlet_lumped_Pa": P.inlet_loss(float(h["Q"][ia].mean())), "L_guard_lumped_Pa": P.guard_loss(float(h["Q"][ia].mean())),
              "fan_static_required_Pa": -float(h["pt_face"][ia].mean()) + P.inlet_loss(float(h["Q"][ia].mean())) + P.guard_loss(float(h["Q"][ia].mean())),
              "fan_static_at_Q": P.fan_static(float(h["Q"][ia].mean()), ph.get("speed", 1.0) or 1.0),
              "probe_names": list(pts.keys())}
        sc.update(red["scalars"])
        name = "%s_%s" % (case, ph["name"])
        np.savez_compressed(RES / (name + ".npz"), **red["arrays"], hist_t=h["t"], hist_Q=h["Q"], hist_pout=h["p_out"], hist_ptface=h["pt_face"],
                            hist_probes=h["probes"], hist_spread=h["Q_planes_spread"])
        (RES / (name + ".json")).write_text(json.dumps(sc, indent=1, default=float), encoding="utf-8")
        log("phase %s done in %.0f s: Q %.5f m3/s  v_test %.3f m/s  pt_face %.2f Pa  P_s required %.2f / curve %.2f Pa  (std Q %.2e, drift %.2e)"
            % (ph["name"], wall, sc["Q_mean"], sc["v_test_mean"], sc["pt_face_mean"], sc["fan_static_required_Pa"], sc["fan_static_at_Q"],
               sc["Q_std"], sc["Q_drift_last_vs_first_half"]))
        results.append(sc)
        del avg
    log("case %s total wall time %.0f s" % (case, time.time() - t_wall0))
    return results


def pd_cfm():
    return L.pd.CFM


def reduce_fields(g, P, avg, inst):
    D = g.D
    dx = g.dx
    uc, P0 = P.uc, P.P0
    drho, ux, uy, uz, uu, vv, ww, rev, dtau = avg
    fl = g.flag
    fluid = fl == L.FLUID
    nut = dtau / (P.tau0 - 0.5)
    nx, ny, nz = g.nx, g.ny, g.nz
    # ---- per-layer integrals
    lay = {k: np.full(nx, np.nan) for k in ("area", "Q", "Qvol", "p_area", "pt_mass", "ke_mass", "rev_wall_frac",
                                             "ux_wall_min", "rev_max", "rev_wall_max", "nut_mean", "kres_mass")}
    sol = ~fluid
    for i in range(nx):
        m = fluid[i]
        if not m.any():
            continue
        r = 1.0 + drho[i][m]
        u = ux[i][m]
        pt = (np.log(1.0 + drho[i][m]) / 3.0 + 0.5 * (uu[i][m] + vv[i][m] + ww[i][m])) * P0
        ke = 0.5 * (uu[i][m] + vv[i][m] + ww[i][m]) * P0
        kres = 0.5 * ((uu[i] - ux[i] ** 2) + (vv[i] - uy[i] ** 2) + (ww[i] - uz[i] ** 2))[m] * uc * uc
        mf = r * u
        lay["area"][i] = m.sum() * dx * dx
        lay["Q"][i] = mf.sum() * uc * (dx * 1e-3) ** 2
        lay["Qvol"][i] = u.sum() * uc * (dx * 1e-3) ** 2
        lay["p_area"][i] = (drho[i][m] / 3.0).mean() * P0
        lay["pt_mass"][i] = (pt * mf).sum() / mf.sum()
        lay["ke_mass"][i] = (ke * mf).sum() / mf.sum()
        lay["kres_mass"][i] = (kres * mf).sum() / mf.sum()
        lay["rev_max"][i] = rev[i][m].max()
        lay["nut_mean"][i] = nut[i][m].mean()
        s = sol[i]
        wadj = m & (np.roll(s, 1, 0) | np.roll(s, -1, 0) | np.roll(s, 1, 1) | np.roll(s, -1, 1))
        if wadj.any():
            lay["rev_wall_frac"][i] = (ux[i][wadj] < 0).mean()
            lay["ux_wall_min"][i] = ux[i][wadj].min() * uc
            lay["rev_wall_max"][i] = rev[i][wadj].max()
    # ---- planes
    j0 = g.iy0()
    k0 = j0

    def mid_y(a):
        return a[:, j0, :]

    def mid_z(a):
        return a[:, :, k0]
    kres3 = None
    arr = {"xc": g.xc, "yc": g.yc - g.bias, "zc": g.zc - g.bias, "j0": j0, "k0": k0}
    for nm, f in (("ux", ux * uc), ("uy", uy * uc), ("uz", uz * uc), ("p", drho / 3.0 * P0), ("rev", rev), ("nut", nut)):
        arr["my_" + nm] = mid_y(f).astype(np.float32)
        arr["mz_" + nm] = mid_z(f).astype(np.float32)
    for nm, ff in (("kres", None),):
        ky = 0.5 * ((mid_y(uu) - mid_y(ux) ** 2) + (mid_y(vv) - mid_y(uy) ** 2) + (mid_y(ww) - mid_y(uz) ** 2)) * uc * uc
        kz = 0.5 * ((mid_z(uu) - mid_z(ux) ** 2) + (mid_z(vv) - mid_z(uy) ** 2) + (mid_z(ww) - mid_z(uz) ** 2)) * uc * uc
        arr["my_kres"] = ky.astype(np.float32)
        arr["mz_kres"] = kz.astype(np.float32)
    arr["my_flag"] = mid_y(fl)
    arr["mz_flag"] = mid_z(fl)
    arr["inst_y_ux"] = (inst[:, :, 1] * uc).astype(np.float32)
    arr["inst_y_uz"] = (inst[:, :, 3] * uc).astype(np.float32)
    # ---- cross-sections
    secs = {"settling_60": 60.0, "contraction_exit": D["x_con1"] - 1, "test_entry": D["x_ts0"] + 5,
            "model_minus_25": D["x_model"] - 25, "model": D["x_model"], "model_plus_30": D["x_model"] + 30,
            "test_exit": D["x_ts1"], "diffuser_mid": 0.5 * (D["x_dif0"] + D["x_dif1"]), "diffuser_exit": D["x_dif1"] - 1,
            "fan_inlet": D["x_fan0"] - 0.5}
    arr["sec_names"] = np.array(list(secs.keys()))
    arr["sec_x"] = np.array([g.xc[int(np.argmin(np.abs(g.xc - x)))] for x in secs.values()])
    for nm, x in secs.items():
        i = int(np.argmin(np.abs(g.xc - x)))
        arr["sec_%s_ux" % nm] = (ux[i] * uc).astype(np.float32)
        arr["sec_%s_uy" % nm] = (uy[i] * uc).astype(np.float32)
        arr["sec_%s_uz" % nm] = (uz[i] * uc).astype(np.float32)
        arr["sec_%s_p" % nm] = (drho[i] / 3.0 * P0).astype(np.float32)
        arr["sec_%s_rev" % nm] = rev[i].astype(np.float32)
        arr["sec_%s_flag" % nm] = fl[i]
        arr["sec_%s_kres" % nm] = (0.5 * ((uu[i] - ux[i] ** 2) + (vv[i] - uy[i] ** 2) + (ww[i] - uz[i] ** 2)) * uc * uc).astype(np.float32)
    # ---- lines
    kz20 = int(np.argmin(np.abs(g.zc - g.bias - 20)))
    arr["cl_ux"] = np.where(fluid[:, j0, k0], ux[:, j0, k0] * uc, np.nan)
    arr["cl_p"] = np.where(fluid[:, j0, k0], drho[:, j0, k0] / 3.0 * P0, np.nan)
    arr["cl_pt"] = np.where(fluid[:, j0, k0], (np.log(1 + drho[:, j0, k0]) / 3 + 0.5 * (uu + vv + ww)[:, j0, k0]) * P0, np.nan)
    arr["z20_ux"] = np.where(fluid[:, j0, kz20], ux[:, j0, kz20] * uc, np.nan)
    arr["z20_p"] = np.where(fluid[:, j0, kz20], drho[:, j0, kz20] / 3.0 * P0, np.nan)
    arr["z20_z"] = g.zc[kz20] - g.bias
    for k, v in lay.items():
        arr["lay_" + k] = v
    # ---- near-wall lines in the y mid-plane: first fluid cell under the roof and above the floor
    top_ux = np.full(nx, np.nan)
    bot_ux = np.full(nx, np.nan)
    top_rev = np.full(nx, np.nan)
    for i in range(nx):
        col = fluid[i, j0, :]
        if col.any():
            kk = np.nonzero(col)[0]
            top_ux[i] = ux[i, j0, kk[-1]] * uc
            bot_ux[i] = ux[i, j0, kk[0]] * uc
            top_rev[i] = rev[i, j0, kk[-1]]
    arr["wall_top_ux"], arr["wall_bot_ux"], arr["wall_top_rev"] = top_ux, bot_ux, top_rev
    # corner line: the fluid cell nearest the (+y, +z) corner along the diagonal
    corner_ux = np.full(nx, np.nan)
    for i in range(nx):
        m = fluid[i]
        if not m.any() or g.xc[i] < D["x_in"]:
            continue
        jj, kk = np.nonzero(m)
        d = (g.yc[jj] - g.bias) + (g.zc[kk] - g.bias)
        t = int(np.argmax(d))
        corner_ux[i] = ux[i, jj[t], kk[t]] * uc
    arr["wall_corner_ux"] = corner_ux
    sc = {}
    # ---- cube: mean surface pressure on the front / rear faces, recirculation length
    if g.cube:
        c = D["cube"] / 2
        i_f = int(np.nonzero(g.xc >= D["x_model"] - c)[0][0]) - 1
        i_r = int(np.nonzero(g.xc < D["x_model"] + c)[0][-1]) + 1
        Y = (g.yc - g.bias)[:, None]
        Z = (g.zc - g.bias)[None, :]
        face = (Y >= -c) & (Y < c) & (Z >= -c) & (Z < c)
        pf = (drho[i_f][face] / 3).mean() * P0
        pr = (drho[i_r][face] / 3).mean() * P0
        sc["cube_p_front_Pa"] = float(pf)
        sc["cube_p_rear_Pa"] = float(pr)
        cl = ux[:, j0, k0] * uc
        xr = g.xc[i_r] - dx / 2
        Lr = None
        for i in range(i_r, nx - 1):
            if cl[i] < 0 <= cl[i + 1]:
                Lr = float(g.xc[i] + (g.xc[i + 1] - g.xc[i]) * (-cl[i]) / (cl[i + 1] - cl[i]) - xr)
                break
        sc["cube_recirc_length_mm"] = Lr
        sc["cube_wake_min_ux"] = float(np.nanmin(cl[i_r:i_r + int(60 / dx)]))
    return {"arrays": arr, "scalars": sc}
