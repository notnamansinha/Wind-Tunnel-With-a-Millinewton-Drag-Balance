"""Post-processing of the ENR206 CFD runs: figures, CFD_results.json and CFD_results.md.

Only numbers read from results/*.json / *.npz (written by actual runs) are reported.
"""
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

import lbm3d as L

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FIG = HERE / "figures"
pd = L.pd

# palette (reference instance of the dataviz skill): categorical slots in fixed order, recessive ink
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID, SOLIDC = "#0b0b0b", "#52514e", "#e4e3df", "#bdbcb7"
SEQ = LinearSegmentedColormap.from_list("blue_seq", ["#f4f8fe", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5",
                                                     "#256abf", "#184f95", "#0d366b"])
DIV = LinearSegmentedColormap.from_list("div", ["#184f95", "#6da7ec", "#e9e8e4", "#f2a07c", "#b8461a"])
GRIDS = [2.0, 1.4, 1.0]
GCOL = {2.0: C3, 1.4: C2, 1.0: C1}

plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "figure.dpi": 100, "savefig.dpi": 170, "lines.linewidth": 2.0})


def load(case, phase):
    j = RES / ("%s_%s.json" % (case, phase))
    if not j.exists():
        return None, None
    return json.loads(j.read_text(encoding="utf-8")), dict(np.load(RES / ("%s_%s.npz" % (case, phase)), allow_pickle=False))


def r(x, n=3):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), n)


def stations(sc):
    return sc["stations"]


def shade_sections(ax, st, ymin=None):
    for a, b, lab in ((st["set_in"], st["J1"], "settling"), (st["con_w0"], st["con_w1"], "contraction"),
                      (st["ts_w0"], st["ts_w1"], "test section"), (st["dif_w0"], st["dif_w1"], "diffuser")):
        ax.axvspan(a, b, color="#f3f2ef", zorder=0, lw=0)
        ax.text(0.5 * (a + b), 1.0, lab, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=7.5, color=INK2)


def field(ax, x, z, f, flag, cmap=SEQ, vmin=None, vmax=None, norm=None):
    f = np.array(f, float)
    f[flag != L.FLUID] = np.nan
    m = np.ma.masked_invalid(f.T)
    cm = cmap.copy() if hasattr(cmap, "copy") else cmap
    cm.set_bad(SOLIDC)
    im = ax.pcolormesh(x, z, m, shading="nearest", cmap=cm, vmin=vmin, vmax=vmax, norm=norm, rasterized=True)
    ax.set_aspect("equal")
    ax.grid(False)
    return im


# ----------------------------------------------------------------------------- metrics
def core_stats(d, name, A, frac):
    """velocity statistics on the central frac x frac part of the square test section."""
    u = d["sec_%s_ux" % name].astype(float)
    v = d["sec_%s_uy" % name].astype(float)
    w = d["sec_%s_uz" % name].astype(float)
    k = d["sec_%s_kres" % name].astype(float)
    fl = d["sec_%s_flag" % name]
    y, z = d["yc"], d["zc"]
    h = frac * A / 2
    m = (np.abs(y)[:, None] <= h) & (np.abs(z)[None, :] <= h) & (fl == L.FLUID)
    um = u[m].mean()
    ang = np.degrees(np.arctan2(np.sqrt(v[m] ** 2 + w[m] ** 2), u[m]))
    return {"core_side_mm": 2 * h, "cells": int(m.sum()), "u_mean_mps": um,
            "max_abs_dev_pct": 100 * np.abs(u[m] - um).max() / um, "range_pct": 100 * (u[m].max() - u[m].min()) / um,
            "std_pct": 100 * u[m].std() / um, "max_flow_angle_deg": float(ang.max()),
            "turb_intensity_resolved_pct": 100 * np.sqrt(2 * k[m].clip(0).mean() / 3) / um}


def bl_thickness(d, name, A):
    """displacement / 99 % thickness on the floor centre-line of a cross-section."""
    u = d["sec_%s_ux" % name].astype(float)
    fl = d["sec_%s_flag" % name]
    j = int(np.argmin(np.abs(d["yc"])))
    col = u[j, :]
    z = d["zc"]
    m = (fl[j, :] == L.FLUID) & (z < 0)
    zz, uu = z[m] + A / 2, col[m]                    # distance from the floor
    Ue = float(np.interp(0.0, z, col))
    ue = uu / Ue
    o = np.argsort(zz)
    zz, ue = np.r_[0.0, zz[o]], np.r_[0.0, ue[o]]
    dstar = float(np.trapezoid(1 - np.clip(ue, 0, 1.2), zz))
    i99 = int(np.argmax(ue >= 0.99)) if (ue >= 0.99).any() else len(ue) - 1
    return {"delta_star_mm": dstar, "delta99_mm": float(zz[i99]), "U_edge_mps": Ue}


_DES = None


def near_wall(d, plane, dist):
    """mean u_x at `dist` mm from the analytic wall on the roof (plane 'my') or the +y side wall ('mz'),
    interpolated between the no-slip wall and the cell centres of the mid-plane."""
    global _DES
    if _DES is None:
        _DES = L.load_design()
    u = d["%s_ux" % plane].astype(float)
    fl = d["%s_flag" % plane]
    c = d["zc"] if plane == "my" else d["yc"]
    out = np.full(len(d["xc"]), np.nan)
    for i, x in enumerate(d["xc"]):
        h = L.half_side(_DES, x) if x >= 0 else None
        if h is None:
            continue
        m = (fl[i] == L.FLUID) & (c > 0)
        if not m.any():
            continue
        dd = np.r_[0.0, h - c[m]]
        uu = np.r_[0.0, u[i][m]]
        o = np.argsort(dd)
        out[i] = np.interp(dist, dd[o], uu[o])
    return out


def separation(d, st, x0, x1):
    x = d["xc"]
    m = (x >= x0) & (x < x1)
    rw = d["lay_rev_wall_frac"][m]
    uw = d["lay_ux_wall_min"][m]
    rmx = d["lay_rev_wall_max"][m]
    i = int(np.nanargmax(rw)) if np.isfinite(rw).any() else 0
    first = x[m][np.nonzero(rw > 0.01)[0][0]] if (rw > 0.01).any() else None
    return {"x_range_mm": [x0, x1], "max_frac_wall_cells_mean_reversed": float(np.nanmax(rw)),
            "x_of_max_mm": float(x[m][i]), "first_x_with_reversed_wall_flow_mm": None if first is None else float(first),
            "min_mean_wall_ux_mps": float(np.nanmin(uw)), "max_time_fraction_reversed_at_wall": float(np.nanmax(rmx)),
            "mean_reversed": bool(np.nanmax(rw) > 0.01)}


def pt_at(d, x):
    i = int(np.argmin(np.abs(d["xc"] - x)))
    return float(d["lay_pt_mass"][i])


def last_before(d, x):
    xx = d["xc"]
    i = int(np.nonzero(xx < x)[0][-1])
    return float(d["lay_pt_mass"][i]), float(xx[i])


def cfd_components(d, sc):
    """CFD total-pressure losses (Pa) between stations; lumped inlet / guard from the 1-D model."""
    st = stations(sc)
    hc0 = st["set_in"] + sc["sizes"]["T"]
    p_mesh, x_mesh = last_before(d, hc0)                    # after the inlet mesh, before the straws
    p60 = pt_at(d, 60.0)
    p78 = pt_at(d, st["J1"] + 2.5)
    pcon = pt_at(d, st["con_w1"] + 2.0)
    pj3 = pt_at(d, st["J3"])
    pj4 = pt_at(d, st["J4"] - 0.5)
    pface = sc["pt_face_mean"]
    comp = {"inlet edge (lumped 1-D, K_in 0.5)": sc["L_inlet_lumped_Pa"],
            "inlet mesh": -p_mesh,
            "straws + corner stops (to X 60)": p_mesh - p60,
            "settling walls + turbulence screen": p60 - p78,
            "contraction": p78 - pcon,
            "test section (walls + model) to J3": pcon - pj3,
            "diffuser to J4": pj3 - pj4,
            "fan plate to fan face": pj4 - pface,
            "exhaust guard (lumped 1-D)": sc["L_guard_lumped_Pa"]}
    return comp


def one_d(S, Q, case="nominal"):
    out, vel = pd.system_losses(S, Q, case)
    m = {"inlet edge (lumped 1-D, K_in 0.5)": out["inlet edge"], "inlet mesh": out["inlet mesh"],
         "straws + corner stops (to X 60)": out["straw honeycomb"] + out["corner stops"],
         "settling walls + turbulence screen": out["turbulence screen"], "contraction": out["contraction"],
         "test section (walls + model) to J3": out["test-section walls"] + out["model + sting"],
         "diffuser to J4": out["diffuser"], "fan plate to fan face": out["fan plate"],
         "exhaust guard (lumped 1-D)": out["exhaust finger guard"]}
    return m


def speed_for_Ps(Qf, pf, Q, Ps):
    lo, hi = 0.1, 1.5
    for _ in range(80):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if pd.fan_p(Qf, pf, Q, m) < Ps else (lo, m)
    return 0.5 * (lo + hi)


# ----------------------------------------------------------------------------- main
def sig(x, n=3):
    """round to n significant figures (None / non-finite -> None)."""
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    if x == 0:
        return 0.0
    return round(x, -int(math.floor(math.log10(abs(x)))) + (n - 1))


def fmt(x, n=3):
    """table text: n significant figures, no exponent, '-' for missing."""
    v = sig(x, n)
    if v is None:
        return "-"
    if abs(v) >= 10 ** (n - 1):
        return "%d" % round(v)
    if v == 0:
        return "0"
    dec = max(0, n - 1 - int(math.floor(math.log10(abs(v)))))
    return "%.*f" % (dec, v)


def mass_dev_pct(sc, d):
    """max deviation (%) of the time-averaged mass flux of any cross-section from the mean flow, inlet to fan face."""
    x, q = d["xc"], d["lay_Q"]
    m = (x > sc["stations"]["set_in"]) & (x < sc["stations"]["fan_in"] + 4) & np.isfinite(q)
    return float(100 * np.max(np.abs(q[m] / sc["Q_mean"] - 1)))


def sanity(sc, d, kind, ph, A):
    """reasons why a run must NOT be used (empty list = usable)."""
    why = []
    Q = sc["Q_mean"]
    v = Q / (A / 1000) ** 2
    if not (3.0 < v < 9.0):
        why.append("test-section speed %.2f m/s outside the physically possible 3-9 m/s band" % v)
    if abs(sc["Q_drift_last_vs_first_half"]) / Q > 0.005:
        why.append("flow still drifting (%.2f %% between halves of the averaging window)" % (100 * sc["Q_drift_last_vs_first_half"] / Q))
    if sc["Q_std"] / Q > 0.02:
        why.append("flow fluctuating %.1f %% rms" % (100 * sc["Q_std"] / Q))
    mb = mass_dev_pct(sc, d)
    if mb > 2.0:
        why.append("time-averaged mass flux varies by %.1f %% along the tunnel" % mb)
    if sc["fan_static_required_Pa"] <= 0 or sc["pt_face_mean"] >= 0:
        why.append("non-physical fan-face total pressure (%.1f Pa)" % sc["pt_face_mean"])
    if abs(sc.get("pt_inlet_layer_mean", 0.0)) > 0.1:
        why.append("inlet total pressure not held at 0 (%.2f Pa)" % sc["pt_inlet_layer_mean"])
    comp = cfd_components(d, sc)
    neg = {k: v for k, v in comp.items() if v < -0.2}
    if neg:
        why.append("negative component loss %s" % ", ".join("%s %.2f Pa" % kv for kv in neg.items()))
    if ph == "fan100" and abs(sc["fan_static_required_Pa"] - sc["fan_static_at_Q"]) > 0.05 * max(sc["fan_static_at_Q"], 1.0):
        why.append("fan balance not reached (needs %.1f Pa, curve gives %.1f Pa)" % (sc["fan_static_required_Pa"], sc["fan_static_at_Q"]))
    if kind == "empty":
        ti = core_stats(d, "model", A, 0.6)["turb_intensity_resolved_pct"]
        if ti > 2.0:
            why.append("spurious core turbulence %.1f %% at the model station (numerical instability)" % ti)
    return why


NOT_USED_HISTORY = [
    ("first production set, U_lb 0.04 / Cs 0.14 (results/debug/superseded_Ulb0.04_core_instability/)",
     "a numerical instability started at the contraction exit and filled the test-section core with 6-7 % resolved 'turbulence' "
     "(physically it should be < 1 %), which also inflated the diffuser losses; superseded by the U_lb 0.02 runs"),
    ("dx 1.4 mm runs of that set (results/debug/invalid_dx1.4_two_inlet_layers/)",
     "grid-origin bug left two inlet layers, the second one copied its own velocity and drove the flow to 11.8 m/s "
     "(loss -345 Pa); bug fixed (exactly one inlet layer is now asserted) and the case rerun"),
    ("development tests (results/debug/tests/)",
     "staircase walls (false separation in the contraction), a room plenum with total-pressure side faces (injected energy), "
     "an actuator-disc fan (exaggerated exit losses) and stability tests for U_lb / Cs; used only to choose the final set-up"),
]


def main():
    FIG.mkdir(exist_ok=True)
    for f in FIG.glob("*.png"):
        f.unlink()
    PDJ = json.loads((L.DESIGN / "paper_design.json").read_text(encoding="utf-8"))
    S = PDJ
    pd.CASES["nominal_sealed"] = dict(pd.CASES["nominal"], leak=0.0, penalty=0.0)
    Qf, pf, _, _ = pd.fan_curve()
    A = S["test_section"]["side_mm"]
    A_ts = (A / 1000) ** 2
    rho = pd.RHO
    runs, rejected = {}, []
    for g in GRIDS:
        for kind in ("cube", "empty"):
            for ph in ("fan100", "q5"):
                sc, d = load("dx%.1f_%s" % (g, kind), ph)
                if sc is None:
                    continue
                why = sanity(sc, d, kind, ph, A)
                if why:
                    rejected.append(("dx%.1f_%s_%s" % (g, kind, ph), "; ".join(why)))
                else:
                    runs[(g, kind, ph)] = (sc, d)
    sgs = load("sgs_cs0.14_dx1.0_cube", "fan100")
    if sgs[0] is not None:
        why = sanity(sgs[0], sgs[1], "cube", "fan100", A)
        if why:
            rejected.append(("sgs_cs0.14_dx1.0_cube_fan100", "; ".join(why)))
            sgs = (None, None)
    grids = [g for g in GRIDS if (g, "cube", "fan100") in runs]
    if not grids:
        print("no usable results", rejected)
        return
    gfine = min(grids)
    st = stations(runs[(grids[0], "cube", "fan100")][0])
    out = {"summary_line": "", "verdict": "", "method": {}, "grids": {}, "cases": {}, "one_d": {}, "predictions": {},
           "checks": {}, "sgs_sensitivity": {}, "runs_not_used": [], "limitations": []}
    sc0 = runs[(gfine, "cube", "fan100")][0]
    out["method"] = {
        "solver": "3-D lattice-Boltzmann LES, D3Q19, regularized BGK + Smagorinsky (Cs %.2f), bulk modes relaxed at omega 1, Guo forcing, "
                  "interpolated (Bouzidi) bounce-back walls, float32, OpenCL on an NVIDIA RTX 4050 Laptop GPU" % sc0["params"]["Cs_smagorinsky"],
        "domain": "full air path from an inlet plane at X -%.0f mm (room total pressure held at 0 at the first interior layer) to 5 mm inside "
                  "the fan annulus (fan-face outlet); no symmetry planes" % abs(float(runs[(gfine, "cube", "fan100")][1]["xc"][0]) - 0.5 * gfine),
        "porous_zones": "inlet mesh and turbulence screen = one-cell layers with K = K_mesh K_Rn(Re_w) sigma + sigma^2/beta^2 (K_mesh %.1f, beta %.2f); "
                        "straws = 38 mm anisotropic Darcy-Forchheimer zone fitted to the 1-D Shah-London straw loss (fit error %.1f %%), cross-flow damped"
                        % (sc0["params"]["K_mesh"], sc0["params"]["beta_screen"], 100 * sc0["params"]["honeycomb_fit"]["max_fit_error"]),
        "fan": "fan-face boundary: its mass-averaged total pressure is driven to -(p_s,fan(Q) - L_inlet(Q) - L_guard(Q)) with p_s,fan from the Arctic P12 Pro "
               "curve; 'q5' runs hold Q at the 5 m/s design flow instead and report the fan static pressure needed, converted to rpm / PWM with the fan laws",
        "lumped_1D_terms": "sharp inlet edge (K_in %.1f on q in the settling chamber) and exhaust finger guard (K %.1f on q in the fan annulus) come from the "
                           "1-D nominal case; they are not resolved" % (sc0["params"]["K_inlet_lumped"], sc0["params"]["K_guard"]),
        "lattice_Mach_at_6mps": sig(sc0["params"]["Mach_lattice_at_U_ref"]), "air": {"rho": rho, "nu": pd.NU},
        "averaging": "100 %% fan: %.2f s development + %.2f s averaging; q5: 0.06 s + 0.10 s (simulated time)" % (sc0["t_dev_s"], sc0["t_avg_s"])}
    total_wall = 0.0
    for (g, kind, ph), (sc, d) in sorted(runs.items()):
        total_wall += sc["wall_time_s"]
        gs = sc["grid"]
        out["grids"]["%.1f" % g] = {"dx_mm": g, "cells_million": sig(gs["cells"] / 1e6), "fluid_cells_million": sig(gs["fluid_cells"] / 1e6),
                                    "cells_across_test_section": gs["test_section_cells_across"], "cells_across_cube": sig(12.0 / g),
                                    "straw_zone_layers": gs["zone_layers"]["hc"], "dt_s": sig(sc["params"]["dt_s"]), "tau0": sc["params"]["tau0"]}
    if sgs[0] is not None:
        total_wall += sgs[0]["wall_time_s"]
    out["run_time_final_runs_min"] = sig(total_wall / 60)
    # ---------------- per case
    def case_block(sc, d, kind, ph):
        Q = sc["Q_mean"]
        c = {"Q_m3s": sig(Q, 4), "Q_cfm": sig(Q / pd.CFM), "v_test_mean_mps": sig(Q / A_ts),
             "Q_std_pct": sig(100 * sc["Q_std"] / Q, 2), "Q_drift_pct": sig(100 * sc["Q_drift_last_vs_first_half"] / Q, 2),
             "mass_balance_max_dev_pct": sig(mass_dev_pct(sc, d), 2),
             "fan_static_required_Pa": sig(sc["fan_static_required_Pa"]), "fan_static_curve_at_Q_Pa": sig(sc["fan_static_at_Q"]),
             "pt_fan_face_Pa": sig(sc["pt_face_mean"]), "wall_time_s": sig(sc["wall_time_s"]), "MLUPS": sig(sc["MLUPS"]),
             "steps": sc["steps_dev"] + sc["steps_avg"], "samples": sc["n_samples"], "Cs": sc["params"]["Cs_smagorinsky"]}
        comp = cfd_components(d, sc)
        c["loss_components_Pa"] = {k: sig(v) for k, v in comp.items()}
        c["loss_total_incl_lumped_Pa"] = sig(sum(comp.values()))
        c["loss_coefficient_on_q_test"] = sig(sum(comp.values()) / (0.5 * rho * (Q / A_ts) ** 2))
        od = one_d(S, Q, "nominal_sealed")
        c["one_d_sealed_same_Q_Pa"] = {k: sig(v) for k, v in od.items()}
        c["one_d_sealed_total_Pa"] = sig(sum(od.values()))
        if kind == "empty":
            for frac in (0.6, 0.8):
                c["core%d_model" % (100 * frac)] = {k: sig(v) for k, v in core_stats(d, "model", A, frac).items()}
            c["boundary_layer_floor_model"] = {k: sig(v) for k, v in bl_thickness(d, "model", A).items()}
        else:
            c["core60_model_minus_25"] = {k: sig(v) for k, v in core_stats(d, "model_minus_25", A, 0.6).items()}
        for nm, (x0, x1) in (("diffuser", (st["dif_w0"], st["J4"])), ("contraction", (st["con_w0"], st["con_w1"])),
                             ("contraction_exit", (st["con_w1"] - 20, st["ts_w0"] + 30))):
            sp = separation(d, st, x0, x1)
            x = d["xc"]
            mm = (x >= x0) & (x < x1)
            roof, side = near_wall(d, "my", 1.0)[mm], near_wall(d, "mz", 1.0)[mm]
            rw = d["lay_rev_wall_frac"][mm]
            over = x[mm][rw > 0.02]
            c["separation_" + nm] = {"max_pct_of_wall_perimeter_reversed": sig(100 * sp["max_frac_wall_cells_mean_reversed"], 2),
                                     "x_of_max_mm": sig(sp["x_of_max_mm"], 4),
                                     "first_x_above_2pct_mm": sig(float(over[0]), 4) if over.size else None,
                                     "u_1mm_from_wall_midlines_min_mps": sig(float(np.nanmin(np.r_[roof, side])), 2),
                                     "length_pct_midline_reversed_at_1mm": sig(100 * float(np.nanmean((roof < 0) | (side < 0))), 2)}
        x = d["xc"]
        mt = (x > st["ts_w0"]) & (x < st["ts_w1"])
        md = (x > st["dif_w0"]) & (x < st["dif_w1"])
        c["nu_t_over_nu_test_section_mean"] = sig(np.nanmean(d["lay_nut_mean"][mt]), 2)
        c["nu_t_over_nu_diffuser_mean"] = sig(np.nanmean(d["lay_nut_mean"][md]), 2)
        p_in = float(d["lay_p_area"][int(np.argmin(np.abs(x - st["dif_w0"])))])
        p_out = float(d["lay_p_area"][int(np.argmin(np.abs(x - (st["dif_w1"] - 1))))])
        c["diffuser_Cp"] = sig((p_out - p_in) / (0.5 * rho * (Q / A_ts) ** 2))
        c["diffuser_Cp_ideal"] = sig(1 - (A_ts / (S["diffuser"]["h_out_mm"] / 1000) ** 2) ** 2)
        if kind == "cube":
            c["cube_recirculation_length_mm"] = sig(sc.get("cube_recirc_length_mm"))
            c["cube_p_front_Pa"] = sig(sc.get("cube_p_front_Pa"))
            c["cube_p_rear_Pa"] = sig(sc.get("cube_p_rear_Pa"))
        return c
    for (g, kind, ph), (sc, d) in sorted(runs.items()):
        out["cases"]["dx%.1f_%s_%s" % (g, kind, ph)] = case_block(sc, d, kind, ph)
    for g in grids:
        if (g, "empty", "fan100") in runs:
            ce = out["cases"]["dx%.1f_empty_fan100" % g]
            cc = out["cases"]["dx%.1f_cube_fan100" % g]
            Uc = ce["core60_model"]["u_mean_mps"] * cc["Q_m3s"] / ce["Q_m3s"]
            cc["cube_Cd_pressure_faces"] = sig((cc["cube_p_front_Pa"] - cc["cube_p_rear_Pa"]) / (0.5 * rho * Uc ** 2))
            cc["cube_Cd_reference_speed_mps"] = sig(Uc)
            cc["model_loss_coefficient_cube_minus_empty"] = sig(cc["loss_coefficient_on_q_test"] - ce["loss_coefficient_on_q_test"], 2)
            cc["model_loss_coefficient_1D"] = sig(1.05 * 1.05 * (144e-6 + 2e-3 * ((A / 2000) - 6e-3)) / A_ts, 2)
    # ---------------- 1-D reference
    Qop_1d = pd.solve_Q(S, Qf, pf, 1.0, "nominal")
    Qop_s = pd.solve_Q(S, Qf, pf, 1.0, "nominal_sealed")
    Q5 = S["flow"]["Q_m3s"]
    s5 = pd.speed_for(S, Qf, pf, Q5, "nominal_sealed")
    F = S["fan_check"]
    out["one_d"] = {"nominal": {"v_test_100pct_mps": sig(Qop_1d / A_ts), "v_range_low_high_mps": [F["cases"]["high"]["v_test_100pct_mps"], F["cases"]["low"]["v_test_100pct_mps"]],
                                "loss_at_5mps_Pa": F["system_loss_at_need_Pa"], "pwm_5mps_pct": F["pwm_for_design_speed_pct"]},
                    "nominal_sealed": {"v_test_100pct_mps": sig(Qop_s / A_ts), "loss_at_5mps_Pa": sig(sum(one_d(S, Q5, "nominal_sealed").values())),
                                       "rpm_5mps": sig(3000 * s5), "pwm_5mps_pct": sig(pd.pwm_of(3000 * s5))},
                    "note": "the CFD air path is sealed and has no fan-inlet distortion penalty, so the like-for-like 1-D case is 'nominal' with leak 0 and penalty 0"}
    # ---------------- predictions
    pred = {}
    for g in grids:
        cc = out["cases"]["dx%.1f_cube_fan100" % g]
        p = {"v_test_mean_100pct_mps": cc["v_test_mean_mps"], "Q_100pct_cfm": cc["Q_cfm"], "loss_100pct_Pa": cc["loss_total_incl_lumped_Pa"]}
        if (g, "empty", "fan100") in runs:
            ce = out["cases"]["dx%.1f_empty_fan100" % g]
            p["v_core_model_station_100pct_mps"] = sig(ce["core60_model"]["u_mean_mps"] * cc["Q_m3s"] / ce["Q_m3s"])
        if (g, "cube", "q5") in runs:
            c5 = out["cases"]["dx%.1f_cube_q5" % g]
            s = speed_for_Ps(Qf, pf, c5["Q_m3s"], c5["fan_static_required_Pa"])
            p["loss_at_5mps_Pa"] = c5["loss_total_incl_lumped_Pa"]
            p["rpm_for_5mps"] = sig(3000 * s)
            p["pwm_for_5mps_pct"] = sig(pd.pwm_of(3000 * s))
        pred["dx%.1f" % g] = p
    out["predictions"] = pred
    if len(grids) >= 2:
        g1, g2 = sorted(grids)[:2]
        P1, P2 = pred["dx%.1f" % g1], pred["dx%.1f" % g2]
        out["grid_change_pct"] = {"between_mm": [g2, g1],
                                  **{k: sig(100 * (P1[k] - P2[k]) / P2[k], 2) for k in P1 if k in P2 and P2[k]}}
    # ---------------- checks (finest grid) with plain meaning
    ck = {}
    fe_grid = gfine
    fe = out["cases"].get("dx%.1f_empty_fan100" % gfine)
    if fe is None:                       # finest empty run rejected -> use the finest accepted empty run
        for g in sorted(grids):
            if out["cases"].get("dx%.1f_empty_fan100" % g):
                fe, fe_grid = out["cases"]["dx%.1f_empty_fan100" % g], g
                break
    eg = "" if fe_grid == gfine else ", %.1f mm grid" % fe_grid
    fc = out["cases"]["dx%.1f_cube_fan100" % gfine]
    if fe:
        nu = fe["core60_model"]["max_abs_dev_pct"]
        ck["Core flow uniformity at the model station%s" % eg] = {
            "value": "%s %% max deviation in the central 42 x 42 mm (%s %% in 56 x 56 mm)" % (fmt(nu, 2), fmt(fe["core80_model"]["max_abs_dev_pct"], 2)),
            "criterion": "max deviation from the core mean <= 2 % pass, 2-3 % marginal (empty tunnel, central 60 %)",
            "result": "PASS" if nu <= 2 else ("MARGINAL" if nu <= 3 else "FAIL"),
            "meaning": "the 12 mm model and its wake sit in air of the same speed to within this figure; the wider square reaches into the corner boundary layers"}
        sd = fe["separation_diffuser"]
        ck["Diffuser separation (empty tunnel%s)" % eg] = {
            "value": "%s %% of the wall perimeter with mean reversed flow (max, at X %s mm)" % (fmt(sd["max_pct_of_wall_perimeter_reversed"], 2), fmt(sd["x_of_max_mm"], 3)),
            "criterion": "<= 2 % of the perimeter (only isolated corner cells) = attached",
            "result": "PASS" if sd["max_pct_of_wall_perimeter_reversed"] <= 2 else "FAIL",
            "meaning": "above 2 % part of the diffuser wall (in this case the corners) is stalled: pressure recovery drops, loss and fan load rise, flow at the fan is uneven"}
        sx = fe["separation_contraction_exit"]
        ck["Separation at the contraction exit (empty tunnel%s)" % eg] = {
            "value": "%s %% of the wall perimeter reversed" % fmt(sx["max_pct_of_wall_perimeter_reversed"], 2),
            "criterion": "<= 2 % of the perimeter",
            "result": "PASS" if sx["max_pct_of_wall_perimeter_reversed"] <= 2 else "FAIL",
            "meaning": "a pass means the 12 deg straight-wall contraction delivers attached flow into the test section (no bubble at the joint)"}
    sdc = fc["separation_diffuser"]
    ck["Diffuser separation (with model)"] = {
        "value": "%s %% of the wall perimeter reversed" % fmt(sdc["max_pct_of_wall_perimeter_reversed"], 2),
        "criterion": "<= 2 % of the perimeter", "result": "PASS" if sdc["max_pct_of_wall_perimeter_reversed"] <= 2 else "FAIL",
        "meaning": "same check with the cube wake entering the diffuser"}
    v100 = pred["dx%.1f" % gfine]["v_test_mean_100pct_mps"]
    ck["Test-section speed at 100 % PWM (with model)"] = {
        "value": "%s m/s (Q / A)" % fmt(v100), "criterion": ">= 5.25 m/s (paper_design acceptance test)",
        "result": "PASS" if v100 >= 5.25 else "FAIL", "meaning": "the chosen fan reaches the 5 m/s design speed with margin"}
    ck["Mass balance"] = {"value": "%s %% max deviation of the mean flow rate along the tunnel" % fmt(fc["mass_balance_max_dev_pct"], 2), "criterion": "< 1 %",
                          "result": "PASS" if fc["mass_balance_max_dev_pct"] < 1 else "FAIL", "meaning": "the solver carries the same flow rate through every section, so speeds and losses are consistent"}
    ck["Statistical convergence"] = {"value": "%s %% drift of Q, %s %% rms" % (fmt(fc["Q_drift_pct"], 2), fmt(fc["Q_std_pct"], 2)),
                                     "criterion": "drift < 0.5 %", "result": "PASS" if abs(fc["Q_drift_pct"]) < 0.5 else "FAIL",
                                     "meaning": "the averaged results are steady, not a transient"}
    out["checks"] = ck
    # ---------------- sub-grid model sensitivity
    if sgs[0] is not None:
        cs = case_block(sgs[0], sgs[1], "cube", "fan100")
        out["sgs_sensitivity"] = {"Cs_0.10": {"v_test_mps": fc["v_test_mean_mps"], "loss_Pa": fc["loss_total_incl_lumped_Pa"],
                                              "diffuser_reversed_pct": fc["separation_diffuser"]["max_pct_of_wall_perimeter_reversed"],
                                              "diffuser_Cp": fc["diffuser_Cp"]},
                                  "Cs_0.14": {"v_test_mps": cs["v_test_mean_mps"], "loss_Pa": cs["loss_total_incl_lumped_Pa"],
                                              "diffuser_reversed_pct": cs["separation_diffuser"]["max_pct_of_wall_perimeter_reversed"],
                                              "diffuser_Cp": cs["diffuser_Cp"]}}
    out["runs_not_used"] = [{"run": a, "reason": b} for a, b in rejected] + [{"run": a, "reason": b} for a, b in NOT_USED_HISTORY]
    out["limitations"] = LIMITATIONS
    # ---------------- verdict
    P = pred["dx%.1f" % gfine]
    lo, hi = out["one_d"]["nominal"]["v_range_low_high_mps"]
    v = P["v_test_mean_100pct_mps"]
    where = "inside" if lo <= v <= hi else ("below" if v < lo else "above")
    L5 = P.get("loss_at_5mps_Pa")
    L5_1d = out["one_d"]["nominal"]["loss_at_5mps_Pa"]
    c5 = out["cases"].get("dx%.1f_cube_q5" % gfine)
    diffs = []
    if c5:
        diffs = sorted(((c5["loss_components_Pa"][k] - c5["one_d_sealed_same_Q_Pa"][k], k) for k in c5["loss_components_Pa"]), reverse=True)[:2]
    rev = fc["separation_diffuser"]["max_pct_of_wall_perimeter_reversed"]          # finest grid, model installed
    sep_txt = ("the diffuser corners show mean reversed flow on up to %s %% of the wall perimeter" % fmt(rev, 2) if rev > 2 else "the diffuser stays attached")
    v1d = out["one_d"]["nominal"]["v_test_100pct_mps"]
    verdict = [
        "%s at 100 %% PWM the finest grid (%.1f mm) gives %s m/s in the test section (Q / A, model installed), %s the 1-D range %s-%s m/s (1-D best estimate %s m/s)."
        % ("CFD supports the fan choice:" if v >= 5.25 else "CFD does NOT confirm the fan choice:", gfine, fmt(v), where, fmt(lo), fmt(hi), fmt(v1d)),
        "The CFD system loss at 5 m/s is %s Pa against %s Pa in the 1-D model (x%s), so 5 m/s needs about %s %% PWM (%s rpm) instead of %s %%."
        % (fmt(L5), fmt(L5_1d), fmt(L5 / L5_1d if L5 else None, 2), fmt(P.get("pwm_for_5mps_pct")), fmt(P.get("rpm_for_5mps")), fmt(out["one_d"]["nominal"]["pwm_5mps_pct"])),
        "Most of the extra loss is in %s; %s, and the wall boundary layers are thickened by the coarse grid and sub-grid viscosity, so these losses are an upper-side estimate."
        % (" and ".join("the %s (+%s Pa)" % (k.split(" (")[0], fmt(dv, 2)) for dv, k in diffs) if diffs else "the diffuser", sep_txt),
        ("The 1-D speed is confirmed to within %s %% because the fan curve is steep near free delivery (more loss costs little flow), but the 1-D loss figure looks optimistic; "
         "check with v_dp from the BMP280 pair at the acceptance test (R3.2: no anemometer)." % fmt(100 * abs(v - v1d) / v1d, 2)) if where == "inside" else
        ("The CFD speed is %s %% %s the 1-D best estimate, outside its range; treat the 1-D margin as uncertain and check with v_dp from the BMP280 pair." % (fmt(100 * abs(v - v1d) / v1d, 2), "below" if v < v1d else "above")),
    ]
    out["verdict"] = " ".join(verdict)
    out["summary_line"] = ("3-D LBM-LES (%.1f mm, %s M cells): %s m/s at 100 %% PWM (1-D 6.27), loss %s Pa at 5 m/s (1-D 9.3), 5 m/s at ~%s %% PWM; "
                           "core uniform to %s %% (%.1f mm grid); %s."
                           % (gfine, fmt(out["grids"]["%.1f" % gfine]["cells_million"]), fmt(v), fmt(L5), fmt(P.get("pwm_for_5mps_pct")),
                              fmt(fe["core60_model"]["max_abs_dev_pct"], 2) if fe else "-", fe_grid,
                              "diffuser corners partly reversed (%s %% of the perimeter)" % fmt(rev, 2) if rev > 2 else "diffuser attached"))
    out["verdict_lines"] = verdict
    (HERE / "CFD_results.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    figures(runs, grids, gfine, out, S, Qf, pf, A, st)
    report(out, grids, gfine)
    print(out["summary_line"])
    print(out["verdict"])


LIMITATIONS = [
    "Straw honeycomb = anisotropic porous zone (Darcy-Forchheimer fitted to the 1-D Shah-London model); individual straws, their wakes and the 1 mm gaps around the 138 mm pack are not resolved.",
    "Screens = one-cell porous layers using the Barlow K(Re) of the 1-D model (K_mesh 1.3, beta 0.65); the wire-scale flow is not resolved, so their loss is only as good as that input.",
    "Fan = fan-face boundary that follows the published static-pressure curve (fan laws for PWM): no rotor, swirl, tip gap, hub wake or inlet-distortion penalty. The exhaust guard and the sharp inlet edge are lumped 1-D terms, not CFD.",
    "LES with Smagorinsky Cs 0.10 on 2.0 / 1.4 / 1.0 mm cells: the 2-3 mm laminar wall boundary layers get only 2-4 cells at 1 mm and some sub-grid viscosity, so boundary-layer thickness, wall friction and diffuser separation are the least grid-converged results (they tend to be over-predicted).",
    "Lattice Boltzmann is weakly compressible; lattice Mach 0.035 at 6 m/s keeps density changes below 0.1 %. Velocities are reported as mass flux / rho.",
    "Inlet = uniform total-pressure plane (room at rest); the vena contracta at the inlet lip is not simulated (lumped K_in 0.5 instead).",
    "The air path is sealed and smooth: no leakage at joints or the sting hole, no gasket steps or mis-alignment at the 3 mm flanges.",
    "Averages cover 0.12 s of simulated time (about 6 shedding periods of the 12 mm cube): mean values are converged to about 1 %, fluctuation statistics only roughly.",
    "One fan curve digitised from the Arctic datasheet; a real fan can deliver about +/-10 % (see paper_design worst case).",
]


# ----------------------------------------------------------------------------- figures
def figures(runs, grids, gfine, out, S, Qf, pf, A, st):
    rho = pd.RHO
    A_ts = (A / 1000) ** 2
    # 1. mid-plane mean axial velocity, empty and with model (finest grid)
    fig, axs = plt.subplots(2, 1, figsize=(11.5, 5.6), sharex=True)
    for ax, kind in zip(axs, ("empty", "cube")):
        if (gfine, kind, "fan100") not in runs:
            ax.set_visible(False)
            continue
        sc, d = runs[(gfine, kind, "fan100")]
        im = field(ax, d["xc"], d["zc"], d["my_ux"], d["my_flag"], vmin=0, vmax=8)
        f = np.array(d["my_ux"], float)
        f[d["my_flag"] != L.FLUID] = np.nan
        ax.contour(d["xc"], d["zc"], f.T, levels=[0.0], colors=[C2], linewidths=1.0)
        ax.set_ylabel("z (mm)")
        ax.set_title("%s: mean axial velocity on the vertical mid-plane, dx %.1f mm, 100 %% fan (Q %.4f m3/s, v_test %.2f m/s)"
                     % ("Empty test section" if kind == "empty" else "With 12 mm cube on sting", gfine, sc["Q_mean"], sc["Q_mean"] / A_ts),
                     fontsize=9, loc="left", color=INK)
        cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
        cb.set_label("u_x (m/s)")
    axs[-1].set_xlabel("x from the inlet face (mm)")
    axs[0].text(0.995, 0.03, "orange line: u_x = 0 (mean reversed flow inside)", transform=axs[0].transAxes, ha="right", fontsize=7.5, color=INK2)
    fig.tight_layout()
    fig.savefig(FIG / "fig01_midplane_mean_velocity.png")
    plt.close(fig)
    # 2. centreline speed and static pressure along the tunnel (cube runs, all grids)
    fig, axs = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True)
    for g in grids:
        sc, d = runs[(g, "cube", "fan100")]
        x = d["xc"]
        axs[0].plot(x, d["z20_ux"], color=GCOL[g], lw=1.6, label="dx %.1f mm, line z = %+.0f mm (above model)" % (g, float(d["z20_z"])))
        axs[1].plot(x, d["lay_p_area"], color=GCOL[g], lw=1.6, label="dx %.1f mm" % g)
    sc, d = runs[(gfine, "cube", "fan100")]
    axs[0].plot(d["xc"], d["cl_ux"], color=INK2, lw=1.0, ls="--", label="dx %.1f mm, centre-line (through model)" % gfine)
    q1d = sc["Q_mean"] / (d["lay_area"] * 1e-6)
    axs[0].plot(d["xc"], q1d, color=INK, lw=0.8, ls=":", label="1-D Q / A(x) (dx %.1f run)" % gfine)
    for ax in axs:
        shade_sections(ax, st)
    axs[0].set_ylabel("mean axial velocity (m/s)")
    axs[1].set_ylabel("area-mean static pressure (Pa, gauge)")
    axs[1].set_xlabel("x from the inlet face (mm)")
    axs[0].legend(fontsize=7.5, loc="upper left")
    axs[1].legend(fontsize=7.5, loc="lower left")
    axs[0].set_ylim(-1, 9)
    fig.tight_layout()
    fig.savefig(FIG / "fig02_centreline_speed_and_static_pressure.png")
    plt.close(fig)
    # 3. total-pressure loss along the tunnel vs the 1-D model (as loss coefficient on q_test)
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for g in grids:
        sc, d = runs[(g, "cube", "fan100")]
        q = 0.5 * rho * (sc["Q_mean"] / A_ts) ** 2
        Lin = sc["L_inlet_lumped_Pa"]
        x = d["xc"]
        ax.plot(x, (Lin - d["lay_pt_mass"]) / q, color=GCOL[g], lw=1.6, label="CFD dx %.1f mm (+ lumped inlet edge)" % g)
    sc, d = runs[(gfine, "cube", "fan100")]
    Q = sc["Q_mean"]
    q = 0.5 * rho * (Q / A_ts) ** 2
    od = pd.system_losses(S, Q, "nominal_sealed")[0]
    pos = [("inlet edge", 0.0), ("inlet mesh", 0.5), ("straw honeycomb", st["set_in"] + 3 + 19), ("corner stops", 42.5),
           ("turbulence screen", st["J1"]), ("contraction", 0.5 * (st["con_w0"] + st["con_w1"])),
           ("test-section walls", 0.5 * (st["ts_w0"] + st["ts_w1"])), ("model + sting", st["model"]),
           ("diffuser", 0.5 * (st["dif_w0"] + st["dif_w1"])), ("fan plate", st["J4"] + 1.5)]
    xs = [d["xc"][0]]
    ys = [0.0]
    cum = 0.0
    for k, xp in pos:
        xs += [xp, xp]
        ys += [cum, cum + od[k]]
        cum += od[k]
    xs.append(st["fan_in"] + 5)
    ys.append(cum)
    ax.plot(xs, np.array(ys) / q, color=INK, lw=1.2, ls="--", label="1-D model, nominal sealed, same Q (components as steps)")
    ax.axhline(cum / q, color=GRID, lw=0.8)
    shade_sections(ax, st)
    ax.set_xlabel("x from the inlet face (mm)")
    ax.set_ylabel("total-pressure loss / q_test (-)")
    ax.set_title("Cumulative total-pressure loss from the room to the fan face, with model, 100 %% fan (q_test = %.1f Pa at dx %.1f mm)" % (q, gfine),
                 fontsize=9, loc="left", pad=16)
    ax.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "fig03_total_pressure_loss_vs_1D.png")
    plt.close(fig)
    # 4. test-section profiles at the model station (empty) + deviation map
    if any((g, "empty", "fan100") in runs for g in grids):
        fig = plt.figure(figsize=(11, 4.4))
        a1 = fig.add_subplot(1, 3, 1)
        a2 = fig.add_subplot(1, 3, 2, sharey=a1)
        a3 = fig.add_subplot(1, 3, 3)
        for g in grids:
            if (g, "empty", "fan100") not in runs:
                continue
            sc, d = runs[(g, "empty", "fan100")]
            u = d["sec_model_ux"].astype(float)
            fl = d["sec_model_flag"]
            cs = core_stats(d, "model", A, 0.8)
            j = int(np.argmin(np.abs(d["yc"])))
            k = int(np.argmin(np.abs(d["zc"])))
            my = fl[:, k] == L.FLUID
            mz = fl[j, :] == L.FLUID
            a1.plot(d["yc"][my], u[my, k] / cs["u_mean_mps"], color=GCOL[g], lw=1.6, marker="o", ms=2.5, label="dx %.1f mm" % g)
            a2.plot(d["zc"][mz], u[j, mz] / cs["u_mean_mps"], color=GCOL[g], lw=1.6, marker="o", ms=2.5, label="dx %.1f mm" % g)
        for a, lab in ((a1, "y across (mm), at z = 0"), (a2, "z vertical (mm), at y = 0")):
            a.axhspan(0.98, 1.02, color="#e7f0fc", lw=0)
            a.axvspan(-28, 28, color="#f6f6f4", lw=0, zorder=0)
            a.set_xlabel(lab)
            a.set_xlim(-36, 36)
            a.set_ylim(0.90, 1.05)
        a1.set_ylabel("u_x / core mean (-)")
        a1.legend(fontsize=7.5, loc="lower center")
        a1.set_title("Model station, empty tunnel\n(band: +/-2 %, grey: central 80 % core)", fontsize=8.5, loc="left")
        ge = min(g for g in grids if (g, "empty", "fan100") in runs)
        sc, d = runs[(ge, "empty", "fan100")]
        cs = core_stats(d, "model", A, 0.8)
        dev = 100 * (d["sec_model_ux"].astype(float) / cs["u_mean_mps"] - 1)
        im = field(a3, d["yc"], d["zc"], np.clip(dev, -4, 4), d["sec_model_flag"], cmap=DIV, norm=TwoSlopeNorm(0, -4, 4))
        a3.add_patch(plt.Rectangle((-28, -28), 56, 56, fill=False, ec=INK, lw=0.8, ls="--"))
        a3.set_xlim(-36, 36)
        a3.set_ylim(-36, 36)
        a3.set_xlabel("y (mm)")
        a3.set_ylabel("z (mm)")
        a3.set_title("dx %.1f mm: deviation from core mean (%%)\ndashed: 56 x 56 mm core" % gfine, fontsize=8.5, loc="left")
        cb = fig.colorbar(im, ax=a3, fraction=0.046, pad=0.02)
        cb.set_label("(u_x - mean) / mean (%), clipped at +/-4")
        fig.tight_layout()
        fig.savefig(FIG / "fig04_test_section_uniformity.png")
        plt.close(fig)
    # 5. diffuser / contraction near-wall flow
    fig, axs = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    for g in grids:
        key = (g, "empty", "fan100") if (g, "empty", "fan100") in runs else (g, "cube", "fan100")
        sc, d = runs[key]
        x = d["xc"]
        m = (x > st["con_w0"] - 5) & (x < st["J4"])
        roof = near_wall(d, "my", 1.0)
        side = near_wall(d, "mz", 1.0)
        axs[0].plot(x[m], roof[m], color=GCOL[g], lw=1.5, label="dx %.1f mm, roof centre-line" % g)
        axs[0].plot(x[m], side[m], color=GCOL[g], lw=1.0, ls="--", label="dx %.1f mm, side-wall centre-line" % g)
        axs[1].plot(x[m], 100 * d["lay_rev_wall_frac"][m], color=GCOL[g], lw=1.5, label="dx %.1f mm" % g)
    axs[0].axhline(0, color=INK, lw=0.8)
    axs[0].set_ylabel("mean u_x 1 mm from the wall (m/s)")
    axs[1].set_ylabel("wall cells with mean reversed\nflow (% of perimeter)")
    axs[1].set_xlabel("x from the inlet face (mm)")
    for ax in axs:
        shade_sections(ax, st)
    axs[0].legend(fontsize=7, ncol=2, loc="upper left")
    axs[1].legend(fontsize=7.5, loc="upper left")
    axs[0].set_title("Near-wall flow, empty tunnel, 100 % fan: negative = separated (reversed) flow", fontsize=9, loc="left", pad=14)
    fig.tight_layout()
    fig.savefig(FIG / "fig05_near_wall_separation_check.png")
    plt.close(fig)
    # 6. cube wake
    sc, d = runs[(gfine, "cube", "fan100")]
    x, z = d["xc"], d["zc"]
    m = (x > st["model"] - 30) & (x < st["model"] + 90)
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 8.6), sharex=True, layout="constrained")
    f = d["my_ux"][m]
    im = field(axs[0], x[m], z, f, d["my_flag"][m], vmin=-2, vmax=8, cmap=SEQ)
    ff = np.array(f, float)
    ff[d["my_flag"][m] != L.FLUID] = np.nan
    axs[0].contour(x[m], z, ff.T, levels=[0.0], colors=[C2], linewidths=1.2)
    fig.colorbar(im, ax=axs[0], fraction=0.03, pad=0.01).set_label("mean u_x (m/s)")
    axs[0].set_title("Mean axial velocity (orange: u_x = 0, recirculation bubble)", fontsize=9, loc="left")
    im = field(axs[1], x[m], z, d["inst_y_ux"][m], d["my_flag"][m], vmin=-2, vmax=8, cmap=SEQ)
    fig.colorbar(im, ax=axs[1], fraction=0.03, pad=0.01).set_label("u_x (m/s)")
    axs[1].set_title("Instantaneous axial velocity (end of run)", fontsize=9, loc="left")
    kk = np.sqrt(2 * np.clip(d["my_kres"][m], 0, None) / 3) / (sc["Q_mean"] / A_ts) * 100
    im = field(axs[2], x[m], z, kk, d["my_flag"][m], vmin=0, vmax=40, cmap=SEQ)
    fig.colorbar(im, ax=axs[2], fraction=0.03, pad=0.01).set_label("resolved turbulence intensity (%)")
    axs[2].set_title("Resolved turbulence intensity sqrt(2k/3) / v_test", fontsize=9, loc="left")
    for ax in axs:
        ax.set_ylabel("z (mm)")
        ax.set_ylim(-36, 36)
    axs[-1].set_xlabel("x from the inlet face (mm)  (cube centre at %.1f)" % st["model"])
    fig.suptitle("Wake of the 12 mm cube, vertical mid-plane, dx %.1f mm, 100 %% fan" % gfine, fontsize=9.5)
    fig.savefig(FIG / "fig06_cube_wake.png")
    plt.close(fig)
    # 7. operating point
    fig, ax = plt.subplots(figsize=(8, 4.8))
    Qg = np.linspace(0.0, Qf.max(), 300)
    ax.plot(Qg / pd.CFM, [pd.fan_p(Qf, pf, q, 1.0) for q in Qg], color=C1, lw=2, label="Arctic P12 Pro static pressure, 3000 rpm (100 % PWM)")
    pr = out["predictions"]["dx%.1f" % gfine]
    if "rpm_for_5mps" in pr:
        s5 = pr["rpm_for_5mps"] / 3000
        ax.plot(Qg / pd.CFM, [pd.fan_p(Qf, pf, q, s5) for q in Qg], color=C1, lw=1.2, ls="--",
                label="fan at %d rpm (%.0f %% PWM, fan laws) - CFD speed for 5 m/s" % (pr["rpm_for_5mps"], pr["pwm_for_5mps_pct"]))
    sysq = np.linspace(0.004, 0.036, 120)
    ax.plot(sysq / pd.CFM, [sum(one_d(S, q, "nominal_sealed").values()) for q in sysq], color=INK2, lw=1.4, ls=":",
            label="1-D system loss, nominal (sealed)")
    for g in grids:
        cc = out["cases"]["dx%.1f_cube_fan100" % g]
        ax.plot(cc["Q_cfm"], cc["fan_static_required_Pa"], "o", ms=7, color=GCOL[g], mec="white", mew=1.5,
                label="CFD operating point 100 %%, dx %.1f mm: %.2f m/s" % (g, cc["v_test_mean_mps"]))
        if "dx%.1f_cube_q5" % g in out["cases"]:
            c5 = out["cases"]["dx%.1f_cube_q5" % g]
            ax.plot(c5["Q_cfm"], c5["fan_static_required_Pa"], "s", ms=6.5, color=GCOL[g], mec="white", mew=1.5,
                    label="CFD loss at 5 m/s, dx %.1f mm: %.1f Pa" % (g, c5["fan_static_required_Pa"]))
    kf, k5 = "dx%.1f_cube_fan100" % gfine, "dx%.1f_cube_q5" % gfine
    if k5 in out["cases"]:
        q1, p1 = out["cases"][kf]["Q_m3s"], out["cases"][kf]["fan_static_required_Pa"]
        q2, p2 = out["cases"][k5]["Q_m3s"], out["cases"][k5]["fan_static_required_Pa"]
        aa, bb = np.linalg.solve(np.array([[q1, q1 * q1], [q2, q2 * q2]]), np.array([p1, p2]))
        ax.plot(sysq / pd.CFM, aa * sysq + bb * sysq ** 2, color=C2, lw=1.4, ls="-.",
                label="CFD system curve, dx %.1f mm (a Q + b Q^2 through its two points)" % gfine)
    ax.axvline(S["flow"]["Q_m3s"] / pd.CFM, color=GRID, lw=1)
    ax.text(S["flow"]["Q_m3s"] / pd.CFM - 0.6, 2.0, "5 m/s design flow", fontsize=7.5, color=INK2, ha="right")
    ax.set_xlabel("air flow (cfm)")
    ax.set_ylabel("fan static pressure / system loss (Pa)")
    ax.set_xlim(0, 82)
    ax.set_ylim(0, 72)
    ax.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1.0, 1.0))
    ax.set_title("Fan curve vs CFD system resistance (with model)", fontsize=9, loc="left")
    fig.tight_layout()
    fig.savefig(FIG / "fig07_fan_operating_point.png")
    plt.close(fig)
    # 8. convergence histories
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.6), sharey=True)
    for ax, kind in zip(axs, ("cube", "empty")):
        for g in grids:
            for ph, ls in (("fan100", "-"), ("q5", "--")):
                if (g, kind, ph) not in runs:
                    continue
                sc, d = runs[(g, kind, ph)]
                ax.plot(d["hist_t"], np.array(d["hist_Q"]) / A_ts, color=GCOL[g], lw=1.1, ls=ls,
                        label="dx %.1f mm %s" % (g, "100 % fan" if ph == "fan100" else "Q held at 5 m/s"))
                t1 = d["hist_t"][-1]
                ax.axvspan(t1 - sc["t_avg_s"], t1, color="#f3f2ef", lw=0, zorder=0)
        ax.set_xlabel("simulated time (s)")
        ax.set_title("%s: test-section mean speed during the runs (grey: averaging windows)" % ("With model" if kind == "cube" else "Empty"),
                     fontsize=8.5, loc="left")
        ax.legend(fontsize=7, loc="lower right")
    axs[0].set_ylabel("Q / A_test (m/s)")
    fig.tight_layout()
    fig.savefig(FIG / "fig08_convergence_history.png")
    plt.close(fig)


# ----------------------------------------------------------------------------- report
def report(out, grids, gfine):
    P, C = out["predictions"], out["cases"]
    g = "dx%.1f" % gfine
    od, on = out["one_d"]["nominal_sealed"], out["one_d"]["nominal"]
    w = []
    a = w.append

    def table(header, rows):
        a("| " + " | ".join(header) + " |")
        a("|" + "|".join("---" for _ in header) + "|")
        for row in rows:
            a("| " + " | ".join(str(x).replace("|", "/") for x in row) + " |")
        a("")

    def get(k, f):
        try:
            return f(k)
        except (KeyError, TypeError):
            return None

    a("# ENR206 wind tunnel: 3-D CFD of the R3 air path (70 x 70 mm test section, Arctic P12 Pro)\n")
    a("## Verdict\n")
    for line in out["verdict_lines"]:
        a("- " + line)
    a("")
    a("All numbers come from the runs in `results/` and are reproduced by `python run_cfd.py`. Geometry is read from "
      "`design/tunnel_spec.json` and `design/paper_design.json`; loss coefficients and the fan curve come from `design/paper_design.py`.\n")
    a("## What was simulated\n")
    a("- Solver: %s." % out["method"]["solver"])
    a("- Domain: %s." % out["method"]["domain"])
    a("- Porous zones: %s." % out["method"]["porous_zones"])
    a("- Fan: %s." % out["method"]["fan"])
    a("- Lumped terms: %s." % out["method"]["lumped_1D_terms"])
    a("- Time: %s. GPU time of the final runs: %s min." % (out["method"]["averaging"], fmt(out["run_time_final_runs_min"])))
    a("")
    table(["grid", "cells (million)", "cells across test section", "cells across cube", "time step (s)"],
          [["%.1f mm" % v["dx_mm"], fmt(v["cells_million"]), v["cells_across_test_section"], fmt(v["cells_across_cube"]), fmt(v["dt_s"])]
           for v in out["grids"].values()])
    a("## Key numbers\n")
    a("Model installed and fan at 100 % PWM unless stated. 1-D column: nominal case, or 'sealed' (no leakage, no fan-inlet penalty) where marked.\n")
    hdr = ["quantity"] + ["%.1f mm" % x for x in grids] + ["1-D model"]
    rows = []

    def row(name, f, oned="-"):
        rows.append([name] + [fmt(get("dx%.1f" % x, f)) if not isinstance(get("dx%.1f" % x, f), str) else get("dx%.1f" % x, f) for x in grids] + [oned])
    row("test-section speed Q/A at 100 % (m/s)", lambda k: P[k]["v_test_mean_100pct_mps"], "%s (range %s-%s)" % (fmt(on["v_test_100pct_mps"]), fmt(on["v_range_low_high_mps"][0]), fmt(on["v_range_low_high_mps"][1])))
    row("core speed at the model station at 100 % (m/s)", lambda k: P[k].get("v_core_model_station_100pct_mps"))
    row("air flow at 100 % (cfm)", lambda k: P[k]["Q_100pct_cfm"], fmt(S_cfm(on["v_test_100pct_mps"])))
    row("system loss at 5 m/s, room to fan incl. guard (Pa)", lambda k: P[k].get("loss_at_5mps_Pa"), "%s (sealed %s)" % (fmt(on["loss_at_5mps_Pa"]), fmt(od["loss_at_5mps_Pa"])))
    row("fan speed for 5 m/s (rpm)", lambda k: P[k].get("rpm_for_5mps"), "sealed %s" % fmt(od["rpm_5mps"]))
    row("PWM for 5 m/s (%)", lambda k: P[k].get("pwm_for_5mps_pct"), "%s (sealed %s)" % (fmt(on["pwm_5mps_pct"]), fmt(od["pwm_5mps_pct"])))
    row("core non-uniformity, model station, central 42 mm, empty (%)", lambda k: C[k + "_empty_fan100"]["core60_model"]["max_abs_dev_pct"], "-")
    row("same over central 56 mm, empty (%)", lambda k: C[k + "_empty_fan100"]["core80_model"]["max_abs_dev_pct"], "-")
    row("max flow angle in the central 42 mm (deg)", lambda k: C[k + "_empty_fan100"]["core60_model"]["max_flow_angle_deg"], "-")
    row("floor boundary layer at the model, empty: delta99 (mm)", lambda k: C[k + "_empty_fan100"]["boundary_layer_floor_model"]["delta99_mm"], "2.3 (delta95, laminar eq. 26)")
    row("floor displacement thickness at the model, empty (mm)", lambda k: C[k + "_empty_fan100"]["boundary_layer_floor_model"]["delta_star_mm"], "-")
    row("diffuser wall perimeter with mean reversed flow, empty (max %)", lambda k: C[k + "_empty_fan100"]["separation_diffuser"]["max_pct_of_wall_perimeter_reversed"], "0 (assumed attached)")
    row("diffuser static-pressure recovery Cp (ideal %s)" % fmt(C[g + "_cube_fan100"]["diffuser_Cp_ideal"]), lambda k: C[k + "_cube_fan100"]["diffuser_Cp"], "-")
    row("contraction-exit wall perimeter reversed, empty (max %)", lambda k: C[k + "_empty_fan100"]["separation_contraction_exit"]["max_pct_of_wall_perimeter_reversed"], "-")
    row("cube recirculation length behind the rear face (mm)", lambda k: C[k + "_cube_fan100"]["cube_recirculation_length_mm"], "-")
    row("cube pressure-drag coefficient (face pressures)", lambda k: C[k + "_cube_fan100"].get("cube_Cd_pressure_faces"), "1.05 (assumed)")
    row("model + sting loss coefficient on q_test (cube minus empty)", lambda k: C[k + "_cube_fan100"].get("model_loss_coefficient_cube_minus_empty"),
        fmt(C[g + "_cube_fan100"].get("model_loss_coefficient_1D")))
    row("sub-grid / molecular viscosity, test-section mean", lambda k: C[k + "_cube_fan100"]["nu_t_over_nu_test_section_mean"], "-")
    table(hdr, rows)
    gc = out.get("grid_change_pct")
    if gc:
        a("Grid sensitivity, %.1f mm to %.1f mm: speed %s %%, loss at 5 m/s %s %%, PWM for 5 m/s %s %%.\n"
          % (gc["between_mm"][0], gc["between_mm"][1], fmt(gc.get("v_test_mean_100pct_mps"), 2), fmt(gc.get("loss_at_5mps_Pa"), 2), fmt(gc.get("pwm_for_5mps_pct"), 2)))
    a("## Loss breakdown at 5 m/s, %.1f mm grid, model installed (Pa)\n" % gfine)
    c5 = C.get(g + "_cube_q5")
    if c5:
        rows = [[k, fmt(v), fmt(c5["one_d_sealed_same_Q_Pa"][k]), fmt(v - c5["one_d_sealed_same_Q_Pa"][k], 2)] for k, v in c5["loss_components_Pa"].items()]
        rows.append(["total", fmt(c5["loss_total_incl_lumped_Pa"]), fmt(c5["one_d_sealed_total_Pa"]), fmt(c5["loss_total_incl_lumped_Pa"] - c5["one_d_sealed_total_Pa"], 2)])
        table(["component", "CFD", "1-D sealed, same flow", "difference"], rows)
        a("Flow held at %s m3/s (%s m/s). The inlet-edge and guard rows are 1-D terms inside the CFD balance, not CFD results.\n"
          % (fmt(c5["Q_m3s"]), fmt(c5["v_test_mean_mps"])))
    a("## Pass / fail (finest grid, %.1f mm)\n" % gfine)
    table(["check", "value", "criterion", "result", "what it means"],
          [[k, v["value"], v["criterion"], "**%s**" % v["result"], v["meaning"]] for k, v in out["checks"].items()])
    if out.get("sgs_sensitivity"):
        s = out["sgs_sensitivity"]
        a("## Sub-grid model sensitivity (1.0 mm, model installed, 100 % PWM)\n")
        table(["Smagorinsky Cs", "speed (m/s)", "loss at 100 % (Pa)", "diffuser perimeter reversed (max %)", "diffuser Cp"],
              [[k.replace("Cs_", ""), fmt(v["v_test_mps"]), fmt(v["loss_Pa"]), fmt(v["diffuser_reversed_pct"], 2), fmt(v["diffuser_Cp"])] for k, v in s.items()])
    a("## Runs not used and why\n")
    for r_ in out["runs_not_used"]:
        a("- %s: %s." % (r_["run"], r_["reason"]))
    a("\n## Figures (`figures/`)\n")
    for f, cap in FIGCAP:
        if (FIG / f).exists():
            a("- `%s`: %s" % (f, cap))
    a("\n## Limitations\n")
    for x in out["limitations"]:
        a("- " + x)
    a("\n## Files\n")
    a("- `run_cfd.py` runs every case and then `postprocess.py`; `lbm3d.py` = geometry + GPU solver; `cfd_case.py` = fan control, averaging, reduction.")
    a("- `CFD_results.json` = all numbers (with `summary_line` and `verdict`); `results/` = per-run data (.json, .npz, .log); `results/debug/` = superseded runs and test images.")
    (HERE / "CFD_results.md").write_text("\n".join(w) + "\n", encoding="utf-8")


def S_cfm(v):
    return v * 0.0049 / pd.CFM if v else None


FIGCAP = [
    ("fig01_midplane_mean_velocity.png", "mean axial velocity on the vertical mid-plane, empty and with model (u = 0 line marks reversed flow)"),
    ("fig02_centreline_speed_and_static_pressure.png", "axial speed along the tunnel and area-mean static pressure, three grids"),
    ("fig03_total_pressure_loss_vs_1D.png", "cumulative total-pressure loss from the room to the fan face, CFD (three grids) vs the 1-D model"),
    ("fig04_test_section_uniformity.png", "velocity profiles and deviation map across the test section at the model station (empty)"),
    ("fig05_near_wall_separation_check.png", "near-wall velocity and reversed-flow share of the wall perimeter in contraction, test section and diffuser"),
    ("fig06_cube_wake.png", "mean and instantaneous velocity and resolved turbulence around the 12 mm cube"),
    ("fig07_fan_operating_point.png", "fan curve vs CFD operating points and the 1-D system curve"),
    ("fig08_convergence_history.png", "test-section speed during every run, with averaging windows"),
]


if __name__ == "__main__":
    main()
