"""ENR206 wind tunnel - every number and graph in the final report and slides.

Run:  python make_figures.py
Writes
    ../report/figures/*.pdf        vector figures for the LaTeX report
    ../presentation/img/*.png      the same figures, larger text, for the slides
    results_computed.json          every value quoted in the report text

Inputs (nothing is typed in by hand except textbook constants):
    05_Firmware_and_Logger/NEW_BringUp_Tests/logs/   raw bench logs, 15-17 Nov 2026
    99_Source_Files/design/paper_design.py           thesis equations + fan / loss model
"""
import json
import math
import os
import statistics as st
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import logdata as L

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PDF = os.path.join(HERE, "..", "report", "figures")
OUT_PNG = os.path.join(HERE, "..", "presentation", "img")
sys.path.insert(0, os.path.join(L.ROOT, "99_Source_Files", "design"))
import paper_design as PD  # noqa: E402

# colours: validated categorical slots 1-3 (blue, orange, aqua) + neutral inks
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#d9d8d4"
NU_AIR = 1.58e-5          # m^2/s at 27 C (bench air 26.9-27.7 C)
R = {}                    # results written to JSON


# ----------------------------------------------------------------------------- style
def style(mode):
    big = mode == "slide"
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 15 if big else 8.5,
        "axes.labelsize": 15 if big else 8.5, "axes.titlesize": 15 if big else 9,
        "xtick.labelsize": 13 if big else 8, "ytick.labelsize": 13 if big else 8,
        "legend.fontsize": 13 if big else 7.5, "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "legend.frameon": False, "lines.linewidth": 2.0 if big else 1.4, "savefig.dpi": 200,
        "figure.dpi": 100, "pdf.fonttype": 42,
    })


def save(fig, name, mode):
    fig.tight_layout()
    if mode == "slide":
        fig.savefig(os.path.join(OUT_PNG, name + ".png"), dpi=170, facecolor="white")
    else:
        fig.savefig(os.path.join(OUT_PDF, name + ".pdf"))
    plt.close(fig)


def size(mode, w_rep, h_rep, w_sl=11.0, h_sl=5.6):
    return (w_sl, h_sl) if mode == "slide" else (w_rep, h_rep)


# ----------------------------------------------------------------------------- data reduction
def reduce_all():
    rho_vals = []
    runs = {}
    for key, tag in [("cube_rod", "D3R1_cube_5brackets"), ("rod_a", "D3R2_rod_only"),
                     ("sphere_rod", "D3R3_sphere_v2"), ("rod_b", "D3R4_rod_only_long")]:
        _, rows, _ = L.load(tag)
        S = L.steps(rows)
        runs[key] = {"tag": tag, "steps": S, "rows": rows}
        rho_vals.append(L.rho_of(rows))
    rho = st.fmean(rho_vals)
    F = {k: [s["F_mN"] for s in v["steps"]] for k, v in runs.items()}
    rod_all = F["rod_a"] + F["rod_b"]
    Fc, sc = L.mean_sd(F["cube_rod"])
    Fs, ss = L.mean_sd(F["sphere_rod"])
    Fr, sr = L.mean_sd(rod_all)
    n_c, n_s = len(F["cube_rod"]), len(F["sphere_rod"])

    # two-body airspeed: both reference bodies have the same frontal area, so the rod cancels
    dCd = L.CD_CUBE_REF - L.CD_SPHERE_REF
    q = (Fc - Fs) * 1e-3 / (dCd * L.A_REF)
    v = math.sqrt(2 * q / rho)
    rod_share = Fc - L.CD_CUBE_REF * q * L.A_REF * 1e3
    # uncertainty (1 sigma): step scatter (standard error) and the two textbook Cd values
    se = math.hypot(sc / math.sqrt(n_c), max(ss / math.sqrt(n_s), 0.15))   # sphere: n = 2, floor 0.15 mN
    rel_q = math.hypot(se / (Fc - Fs), math.hypot(0.05, 0.03) / dCd)
    v_err = 0.5 * rel_q * v
    # cube-mass case: slicer 1.00 g (used) vs as-printed estimate 1.25 g -> forces x1.25, v x sqrt(1.25)
    v_if_heavy = v * math.sqrt(1.25)

    # direct: subtract the measured bare rod
    cube_alone = Fc - Fr
    sph_alone = Fs - Fr
    ratio = sph_alone / cube_alone
    ratio_lo = (Fs - min(rod_all)) / (Fc - min(rod_all))
    ratio_hi = (Fs - max(rod_all)) / (Fc - max(rod_all))
    q_direct = cube_alone * 1e-3 / (L.CD_CUBE_REF * L.A_REF)
    v_direct = math.sqrt(2 * q_direct / rho)
    cd_sph_direct = sph_alone * 1e-3 / (q * L.A_REF)
    rpm_full = st.median([s["rpm"] for s in runs["cube_rod"]["steps"]])

    # pressure pair: step in (p_settle - p_box) against q
    dps = [s["dp_Pa"] for k in runs for s in runs[k]["steps"]]
    R.update({
        "rho": rho, "rpm_full": rpm_full,
        "steps_mN": F, "cube_rod_mN": [Fc, sc, n_c], "sphere_rod_mN": [Fs, ss, n_s], "rod_mN": [Fr, sr, len(rod_all)],
        "q_two_body_Pa": q, "v_full_mps": v, "v_full_err_mps": v_err, "v_if_cube_1p25g": v_if_heavy,
        "rod_share_two_body_mN": rod_share, "cube_alone_mN": cube_alone, "sphere_alone_mN": sph_alone,
        "sphere_cube_ratio": [ratio, ratio_lo, ratio_hi], "ratio_textbook": L.CD_SPHERE_REF / L.CD_CUBE_REF,
        "v_direct_mps": v_direct, "cd_sphere_direct": cd_sph_direct,
        "Re_cube_full": v * 0.012 / NU_AIR, "Re_sphere_full": v * 0.01354 / NU_AIR,
        "v_per_rpm": v / rpm_full,
        "dp_steps_Pa": [st.fmean(dps), st.stdev(dps), min(dps), max(dps)], "dp_over_q": st.fmean(dps) / q,
    })
    return runs


def sweep():
    """D3R5 v2: cube on the sting, fan speed set by the supply voltage. Zero from the fan-off parts."""
    _, rows, _ = L.load("D3R5_speed_sweep_cube_v2")
    off = [r["hx"] for r in rows if r["rpm"] < 1 and not math.isnan(r["hx"])
           and (r["t"] < 85 or 175 < r["t"] < 268)]
    zero = st.fmean(off)
    B = L.blocks(rows, 10.0)
    pts = []
    last_change = -1e9
    prev = None
    for b in B:
        if prev is not None and abs(b["rpm"] - prev) > 30:
            last_change = b["t"]
        prev = b["rpm"]
        steady = b["rpm"] > 1500 and b["rpm_sd"] < 12 and b["t"] - last_change >= 10
        if steady:
            pts.append({"t": b["t"], "rpm": b["rpm"], "F": (b["hx"] - zero) / L.K_COUNTS_PER_N * 1e3,
                        "Fsd": b["hx_sd"] / abs(L.K_COUNTS_PER_N) * 1e3 / math.sqrt(b["n"])})
    # plateaus: group steady blocks within 25 rpm of each other and consecutive in time
    plats = []
    for p in pts:
        if plats and abs(p["rpm"] - plats[-1][-1]["rpm"]) < 25 and p["t"] - plats[-1][-1]["t"] <= 10.5:
            plats[-1].append(p)
        else:
            plats.append([p])
    plats = [g for g in plats if len(g) >= 3]
    P = [{"rpm": st.fmean(x["rpm"] for x in g), "F": st.fmean(x["F"] for x in g),
          "Fsd": st.stdev(x["F"] for x in g), "n": len(g), "t0": g[0]["t"], "t1": g[-1]["t"]} for g in plats]
    R["sweep_zero_counts"] = zero
    R["sweep_plateaus"] = P
    return pts, P


# ----------------------------------------------------------------------------- figures
def fig_axis_profile(mode):
    """Duct side and mean speed along the tunnel (thesis eq. 22-25, continuity)."""
    sp = 70.0
    seg = [("Settling\nchamber", 0, sp, 140, 140), ("Contraction", sp, sp + 164.66, 140, 70),
           ("Test\nsection", sp + 164.66, sp + 304.66, 70, 70), ("Diffuser", sp + 304.66, sp + 470.37, 70, 98.99)]
    x = np.linspace(0, sp + 470.37, 800)
    h = np.interp(x, [0, sp, sp + 164.66, sp + 304.66, sp + 470.37], [140, 140, 70, 70, 98.99])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=size(mode, 6.3, 3.9, 11, 6.2), sharex=True,
                                 gridspec_kw={"height_ratios": [1, 1.25]})
    a1.fill_between(x, -h / 2, h / 2, color="#e8f0fb", lw=0)
    a1.plot(x, h / 2, color=C1, lw=1.2)
    a1.plot(x, -h / 2, color=C1, lw=1.2)
    a1.fill_between([0, 38], [-70, -70], [70, 70], color="#c9c8c3", alpha=0.6, lw=0)
    a1.text(19, 0, "straws\n38 mm", ha="center", va="center", fontsize=plt.rcParams["legend.fontsize"], color=INK)
    for name, x0, x1, hi, ho in seg:
        a1.axvline(x0, color=GRID, lw=0.8)
        a1.text((x0 + x1) / 2, 76, name if x0 == 0 else name.replace("\n", " "), ha="center", va="bottom", color=INK,
                fontsize=plt.rcParams["legend.fontsize"])
    a1.text(54, 0, "screen", rotation=90, ha="center", va="center", color=INK2, fontsize=plt.rcParams["legend.fontsize"] - 1)
    a1.plot([340], [0], "s", color=C2, ms=6 if mode != "slide" else 9)
    a1.annotate("12 mm cube", (340, 6), (390, 50), color=INK, fontsize=plt.rcParams["legend.fontsize"],
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    a1.set_ylabel("Duct height (mm)")
    a1.set_ylim(-80, 125)
    a1.set_yticks([-70, -35, 0, 35, 70])
    A = (h / 1000) ** 2
    for vt, col, lab in ((5.0, INK2, "design point, 5.0 m/s in the test section"),
                         (R["v_full_mps"], C1, "measured full fan, %.1f m/s" % R["v_full_mps"])):
        Q = vt * 0.07 ** 2
        a2.plot(x, Q / A, color=col, ls="--" if col == INK2 else "-", label=lab)
    a2.set_ylabel("Mean air speed (m/s)")
    a2.set_xlabel("Distance from the inlet along the axis (mm)")
    a2.set_ylim(0, 7.5)
    a2.legend(loc="upper left")
    for xx, vv, txt, tx, ty in ((35, 1.25, "1.25 m/s", 75, 2.9), (540, 2.5, "2.5 m/s at\nthe fan end", 455, 0.5)):
        a2.annotate(txt, (xx, vv), (tx, ty), fontsize=plt.rcParams["legend.fontsize"],
                    color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    save(fig, "fig_axis_profile", mode)


def fig_boundary_layer(mode):
    """Laminar 95 % boundary layer on the test-section floor (thesis eq. 26)."""
    x = np.linspace(1e-3, 0.140, 300)
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.6, 7.2, 5.4))
    for v, col, ls in ((5.0, INK2, "--"), (R["v_full_mps"], C1, "-")):
        d = 5 * x / np.sqrt(v * x / NU_AIR) * 1000
        ax.plot(x * 1000, d, color=col, ls=ls, label="%.1f m/s" % v)
    dm = 5 * 0.07 / math.sqrt(R["v_full_mps"] * 0.07 / NU_AIR) * 1000
    ax.axvline(70, color=C2, lw=1)
    ax.text(72, 0.25, "cube\n(x = 70 mm)", color=INK, fontsize=plt.rcParams["legend.fontsize"], va="bottom")
    ax.plot([70], [dm], "o", color=C2, ms=5 if mode != "slide" else 8)
    ax.set_xlabel("x along the test-section floor (mm)")
    ax.set_ylabel(r"$\delta_{95}$ (mm)")
    ax.set_ylim(0, 4)
    ax.legend(loc="upper left", title="test-section speed", title_fontsize=plt.rcParams["legend.fontsize"])
    R["delta95_at_model_mm"] = dm
    R["delta95_end_mm"] = 5 * 0.14 / math.sqrt(R["v_full_mps"] * 0.14 / NU_AIR) * 1000
    R["Re_x_end"] = R["v_full_mps"] * 0.14 / NU_AIR
    save(fig, "fig_boundary_layer", mode)


def fig_fan(mode):
    """Fan curve against the tunnel loss curve, in test-section airspeed units."""
    S, _, _ = PD.design()
    Qf, pf, _, _ = PD.fan_curve()
    a2 = 0.07 ** 2
    s = R["rpm_full"] / 3000.0
    v = np.linspace(0.3, 8.6, 160)
    Q = v * a2
    fan = {}
    loss = {}
    for k in ("low", "nominal", "high"):
        c = PD.CASES[k]
        fan[k] = np.array([PD.fan_p(Qf, pf, q * (1 + c["leak"]), s) * (1 - c["penalty"]) for q in Q])
        loss[k] = np.array([sum(PD.system_losses(S, q, k)[0].values()) for q in Q])
    # operating points at the measured rpm
    vop = {}
    for k in ("low", "nominal", "high"):
        vop[k] = PD.solve_Q(S, Qf, pf, s, k) / a2
    R["model_v_at_measured_rpm"] = vop
    fig, ax = plt.subplots(figsize=size(mode, 6.3, 3.4, 11, 5.7))
    ax.plot(v, fan["nominal"], color=C1, label="fan pressure, Arctic P12 Pro at %d rpm" % round(R["rpm_full"]))
    ax.fill_between(v, loss["low"], loss["high"], color=C2, alpha=0.15, lw=0, label="tunnel loss, low to high estimate")
    ax.plot(v, loss["nominal"], color=C2, label="tunnel loss, best estimate")
    ax.axvspan(R["v_full_mps"] - R["v_full_err_mps"], R["v_full_mps"] + R["v_full_err_mps"], color=C3, alpha=0.18, lw=0)
    ax.axvline(R["v_full_mps"], color=C3, lw=1.6)
    ax.axvline(5.0, color=INK2, ls="--", lw=1)
    yt = 50
    ax.text(5.0 - 0.1, yt, "thesis target\n5 m/s", ha="right", va="top", color=INK2, fontsize=plt.rcParams["legend.fontsize"])
    ax.text(R["v_full_mps"] + R["v_full_err_mps"] + 0.1, yt, "measured\n%.1f $\\pm$ %.1f m/s" % (R["v_full_mps"], R["v_full_err_mps"]),
            ha="left", va="top", color=INK, fontsize=plt.rcParams["legend.fontsize"])
    pn = float(np.interp(vop["nominal"], v, loss["nominal"]))
    ax.plot([vop["nominal"]], [pn], "o", color=INK, ms=5 if mode != "slide" else 8, zorder=5)
    ax.annotate("predicted %.2f m/s" % vop["nominal"], (vop["nominal"], pn), (vop["nominal"] - 3.0, pn + 13),
                fontsize=plt.rcParams["legend.fontsize"], arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_xlim(0, 8.6)
    ax.set_ylim(0, 72)
    ax.set_xlabel("Test-section airspeed (m/s)")
    ax.set_ylabel("Static pressure (Pa)")
    ax.legend(loc="upper right")
    save(fig, "fig_fan_operating_point", mode)


def fig_calibration(mode):
    def clean(s):       # a loose HX711 wire gave a few corrupt words (+-1e5 counts): drop > 1000 counts from the median
        med = st.median(c for _, c in s)
        return [(t, c) for t, c in s if abs(c - med) < 1000], len(s)
    s1, n1raw = clean(L.load_wiggle("20261115_232626_wiggle_CAL_state1_cube_on_pulley.txt"))
    s2, n2raw = clean(L.load_wiggle("20261115_232737_wiggle_CAL_state2_cube_on_rod.txt"))
    m1, m2 = st.fmean(c for _, c in s1), st.fmean(c for _, c in s2)
    sd1, sd2 = st.stdev(c for _, c in s1), st.stdev(c for _, c in s2)
    W = 1.00e-3 * 9.81
    R["cal"] = {"state1_counts": m1, "state2_counts": m2, "sd1": sd1, "sd2": sd2, "n1": len(s1), "n2": len(s2),
                "dropped": (n1raw - len(s1)) + (n2raw - len(s2)),
                "delta": m2 - m1, "K_counts_per_N": -(m2 - m1) / W, "load_N": W}
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.6, 7.2, 5.4))
    t1 = [t for t, _ in s1]
    off = t1[-1] + 8
    ax.plot(t1, [c for _, c in s1], color=C2, lw=0.8)
    ax.plot([t + off for t, _ in s2], [c for _, c in s2], color=C1, lw=0.8)
    ax.hlines(m1, 0, t1[-1], color=INK, lw=1)
    ax.hlines(m2, off, off + s2[-1][0], color=INK, lw=1)
    fs = plt.rcParams["legend.fontsize"]
    ax.text(t1[-1] / 2, m1 + 450, "1 g pulls along\nthe flow", ha="center", fontsize=fs, color=INK)
    ax.text(off + s2[-1][0] / 2, m2 - 900, "cube resting\non the sting", ha="center", fontsize=fs, color=INK)
    ax.annotate("", (off - 4, m2), (off - 4, m1), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.9))
    ax.text(off - 5, (m1 + m2) / 2, "%d counts\n= 9.81 mN " % round(m2 - m1), ha="right", va="center", fontsize=fs)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("HX711 output (counts)")
    ax.set_ylim(2000, 7500)
    save(fig, "fig_calibration", mode)


def fig_timeseries(runs, mode):
    rows = runs["cube_rod"]["rows"]
    t = np.array([r["t"] for r in rows])
    hx = np.array([r["hx"] for r in rows])
    rpm = np.array([r["rpm"] for r in rows])
    offz = np.nanmedian(hx[rpm < 1])
    F = (hx - offz) / L.K_COUNTS_PER_N * 1e3
    k = 10
    Fs = np.convolve(np.nan_to_num(F), np.ones(k) / k, mode="same")
    fig, (a1, a2) = plt.subplots(2, 1, figsize=size(mode, 6.3, 3.6, 11, 6.0), sharex=True,
                                 gridspec_kw={"height_ratios": [2.3, 1]})
    on = rpm > 1000
    for ax in (a1, a2):
        edges = np.flatnonzero(np.diff(on.astype(int)))
        starts = [0] + list(edges + 1)
        for i0 in starts:
            if on[i0]:
                j = i0
                while j < len(on) - 1 and on[j + 1]:
                    j += 1
                ax.axvspan(t[i0], t[j], color="#e8f0fb", lw=0)
    a1.plot(t, F, color="#a9c8ef", lw=0.5, label="single readings (10 Hz)")
    a1.plot(t, Fs, color=C1, lw=1.2, label="1 s moving mean")
    for s in runs["cube_rod"]["steps"]:
        a1.plot([s["t"]], [4.6 if mode != "slide" else 4.9], "v", color=C2, ms=4 if mode != "slide" else 7)
    a1.set_ylabel("Drag (mN)")
    a1.set_ylim(-1.2, 6.5)
    a1.legend(loc="upper right", ncol=2)
    a2.plot(t, np.clip(rpm, 0, 3300), color=INK2, lw=0.9)
    a2.set_ylabel("Fan (rpm)")
    a2.set_ylim(-200, 3600)
    a2.set_yticks([0, 1500, 3000])
    a2.set_xlabel("Time (s)")
    save(fig, "fig_drag_timeseries", mode)


def fig_sweep(pts, P, mode):
    Fc, sc, n = R["cube_rod_mN"]
    rf = R["rpm_full"]
    xs = [p["rpm"] ** 2 / 1e6 for p in pts]
    xP = np.array([p["rpm"] ** 2 / 1e6 for p in P] + [rf ** 2 / 1e6])
    yP = np.array([p["F"] for p in P] + [Fc])
    eP = np.array([p["Fsd"] for p in P] + [sc / math.sqrt(n)])
    a = float(np.sum(xP * yP / eP ** 2) / np.sum(xP ** 2 / eP ** 2))     # weighted fit through the origin
    resid = yP / (a * xP) - 1
    R["sweep_fit_mN_per_Mrpm2"] = a
    R["sweep_resid_pct"] = list(100 * resid)
    R["sweep_ratio"] = [{"rpm": p["rpm"], "F_over_Ffull": p["F"] / Fc, "rpm2_ratio": (p["rpm"] / rf) ** 2} for p in P]
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.8, 7.2, 5.4))
    ax.plot(xs, [p["F"] for p in pts], "o", color="#a9c8ef", ms=3 if mode != "slide" else 5, label="10 s means (sweep run)")
    xx = np.linspace(0, 10, 50)
    ax.plot(xx, a * xx, color=INK2, lw=1, ls="--", label=r"fit $F = k\,N^2$")
    ax.errorbar(xP[:-1], yP[:-1], yerr=eP[:-1], fmt="o", color=C1, ms=5 if mode != "slide" else 8, capsize=2, label="speed plateaus")
    ax.errorbar(xP[-1:], yP[-1:], yerr=sc, fmt="s", color=C2, ms=5 if mode != "slide" else 8, capsize=2, label="full fan, 11 steps")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.set_xlabel(r"Fan speed squared, $N^2$ (10$^6$ rpm$^2$)")
    ax.set_ylabel("Drag, cube + sting (mN)")
    ax.legend(loc="upper left")
    save(fig, "fig_drag_vs_rpm2", mode)


def fig_cd(P, mode):
    """Cube Cd against Reynolds number. v = (v_full / rpm_full) * rpm (fan law); rod share scales with N^2."""
    rf, vf, rho = R["rpm_full"], R["v_full_mps"], R["rho"]
    rod = R["rod_share_two_body_mN"]
    pts = []
    for p in P:
        v = vf * p["rpm"] / rf
        q = 0.5 * rho * v * v
        cd = (p["F"] - rod * (p["rpm"] / rf) ** 2) * 1e-3 / (q * L.A_REF)
        pts.append({"Re": v * 0.012 / NU_AIR, "Cd": cd, "err": p["Fsd"] * 1e-3 / (q * L.A_REF), "v": v, "rpm": p["rpm"]})
    R["cd_cube_sweep"] = pts
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.8, 7.2, 5.4))
    ax.axhspan(1.0, 1.10, color=C2, alpha=0.12, lw=0)
    ax.text(2650, 1.115, "cube, textbook 1.05 $\\pm$ 0.05", color=INK2, fontsize=plt.rcParams["legend.fontsize"])
    ax.axhspan(0.37, 0.43, color=C3, alpha=0.15, lw=0)
    ax.text(2650, 0.445, "sphere, textbook 0.40", color=INK2, fontsize=plt.rcParams["legend.fontsize"])
    ax.errorbar([p["Re"] for p in pts], [p["Cd"] for p in pts], yerr=[p["err"] for p in pts], fmt="o", color=C1,
                ms=5 if mode != "slide" else 8, capsize=2, label="cube, speed sweep")
    ax.plot([R["Re_cube_full"]], [L.CD_CUBE_REF], "s", mfc="white", mec=C1, ms=6 if mode != "slide" else 9,
            label="cube, full fan (reference point)")
    ax.plot([R["Re_sphere_full"]], [R["cd_sphere_direct"]], "D", color=C3, ms=5 if mode != "slide" else 8,
            label="sphere, full fan (bare sting removed)")
    ax.set_xlim(2500, 5500)
    ax.set_ylim(0, 1.4)
    ax.set_xlabel("Reynolds number (model width)")
    ax.set_ylabel("Drag coefficient $C_D$")
    ax.legend(loc="center right")
    save(fig, "fig_cd_vs_re", mode)


def fig_bodies(mode):
    F = R["steps_mN"]
    groups = [("Cube\n+ sting", F["cube_rod"], C1), ("Sphere\n+ sting", F["sphere_rod"], C3),
              ("Sting\nalone", F["rod_a"] + F["rod_b"], INK2)]
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.8, 7.2, 5.4))
    rng = np.random.default_rng(3)
    for i, (lab, vals, col) in enumerate(groups):
        m = st.fmean(vals)
        ax.bar(i, m, width=0.6, color=col, alpha=0.25, edgecolor=col, lw=1)
        ax.plot(i + rng.uniform(-0.15, 0.15, len(vals)), vals, "o", color=col, ms=4 if mode != "slide" else 7)
        ax.text(i, max(vals) + 0.2, "%.2f mN\n(n = %d)" % (m, len(vals)), ha="center", va="bottom",
                fontsize=plt.rcParams["legend.fontsize"], color=INK)
    ax.set_xticks(range(3))
    ax.set_xticklabels([g[0] for g in groups])
    ax.set_ylabel("Drag at full fan (mN)")
    ax.set_ylim(0, 5.6)
    ax.grid(axis="x", visible=False)
    save(fig, "fig_body_comparison", mode)


def fig_methods(mode):
    vop = R["model_v_at_measured_rpm"]
    items = [
        ("1-D loss model + fan curve\n(design method, at 3036 rpm)", vop["nominal"], vop["high"], vop["low"], INK2),
        ("3-D CFD, 1.0 mm grid\n(design)", 6.19, None, None, INK2),
        ("Pressure pair, 16 Nov\n(design constant K = 1.05)", 6.83, 6.53, 7.13, C2),
        ("Two reference bodies\n(cube + sphere, this report)", R["v_full_mps"], R["v_full_mps"] - R["v_full_err_mps"],
         R["v_full_mps"] + R["v_full_err_mps"], C1),
        ("Cube minus bare sting\n(this report)", R["v_direct_mps"], None, None, C1),
    ]
    fig, ax = plt.subplots(figsize=size(mode, 6.3, 2.9, 11, 5.6))
    for i, (lab, v, lo, hi, col) in enumerate(items):
        y = len(items) - 1 - i
        if lo is not None:
            ax.plot([lo, hi], [y, y], color=col, lw=3 if mode == "slide" else 2, alpha=0.45, solid_capstyle="round")
        ax.plot([v], [y], "o", color=col, ms=7 if mode != "slide" else 11)
        ax.text(v, y + 0.28, "%.2f" % v, ha="center", fontsize=plt.rcParams["legend.fontsize"], color=INK)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([it[0] for it in items][::-1])
    ax.axvline(5.0, color=INK2, ls="--", lw=1)
    ax.text(5.03, -0.6, "thesis target 5 m/s", color=INK2, fontsize=plt.rcParams["legend.fontsize"], va="bottom")
    ax.set_xlim(4.5, 7.5)
    ax.set_ylim(-0.7, len(items) - 0.4)
    ax.set_xlabel("Test-section airspeed at full fan (m/s)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig_airspeed_methods", mode)


def fig_stability(mode):
    _, rows, _ = L.load("D3_unattended_fan_on_15min")
    B = L.blocks(rows, 10.0)
    t = np.array([b["t"] for b in B]) / 60
    F = np.array([(b["hx"] - B[0]["hx"]) / L.K_COUNTS_PER_N * 1e3 for b in B])
    slope = np.polyfit(t, F, 1)[0]
    rpm = [r["rpm"] for r in rows if r["rpm"] > 1000]
    Tb = [r["T"] for r in rows]
    Tn = [r["Tntc"] for r in rows if not math.isnan(r["Tntc"])]
    acc = [r["acc"] for r in rows if not math.isnan(r["acc"])]
    R["stability"] = {"minutes": (rows[-1]["t"] - rows[0]["t"]) / 60, "rpm_mean": st.fmean(rpm), "rpm_sd": st.pstdev(rpm),
                      "drift_mN_per_min": float(slope), "T_mean": st.fmean(Tb), "T_sd": st.pstdev(Tb),
                      "Tntc_minus_T": st.fmean(Tn) - st.fmean(Tb), "acc_mg_mean": 1000 * st.fmean(acc),
                      "acc_mg_range": [1000 * min(acc), 1000 * max(acc)],
                      "F_block_sd_mN": float(np.std(F - np.polyval(np.polyfit(t, F, 1), t)))}
    fig, axs = plt.subplots(3, 1, figsize=size(mode, 6.3, 3.9, 11, 6.2), sharex=True)
    axs[0].plot(t, [b["rpm"] for b in B], color=INK2)
    axs[0].set_ylabel("rpm")
    axs[0].set_ylim(3020, 3055)
    axs[1].plot(t, F, color=C1)
    axs[1].plot(t, np.polyval(np.polyfit(t, F, 1), t), color=C2, ls="--", lw=1)
    axs[1].text(0.3, 0.25, "drift %.3f mN/min" % slope, color=INK, fontsize=plt.rcParams["legend.fontsize"])
    axs[1].set_ylabel("Force\nchange (mN)")
    axs[1].set_ylim(-0.4, 0.4)
    axs[2].plot(t, [b["T"] for b in B], color=C3, label="BMP180 #1")
    axs[2].plot(t, [b["Tntc"] for b in B], color=C2, ls="--", label="NTC thermistor")
    axs[2].set_ylabel("Air temp.\n(°C)")
    axs[2].legend(loc="lower right", ncol=2)
    lo = min(min(b["T"] for b in B), min(b["Tntc"] for b in B))
    hi = max(max(b["T"] for b in B), max(b["Tntc"] for b in B))
    axs[2].set_ylim(lo - 0.8, hi + 0.3)
    axs[2].set_xlabel("Time with the fan running (min)")
    save(fig, "fig_stability_15min", mode)


def fig_noise(runs, mode):
    rows = runs["cube_rod"]["rows"]
    segs = [s for s in L.segments(rows) if s["state"] != "trans" and s["t1"] - s["t0"] > 30]
    res = {"off": [], "on": []}
    acc = {"off": [], "on": []}
    for s in segs:
        use = [r for r in s["rows"] if s["t0"] + 15 <= r["t"] <= s["t1"] - 2 and not math.isnan(r["hx"])]
        if len(use) < 50:
            continue
        m = st.fmean(r["hx"] for r in use)
        res[s["state"]] += [(r["hx"] - m) / abs(L.K_COUNTS_PER_N) * 1e3 for r in use]
        acc[s["state"]] += [r["acc"] * 1000 for r in use if not math.isnan(r["acc"])]
    sd = {k: st.pstdev(v) for k, v in res.items()}
    R["noise"] = {"sd_reading_mN": sd, "sd_20s_mean_mN": {k: v / math.sqrt(200) for k, v in sd.items()},
                  "acc_mg": {k: st.fmean(v) for k, v in acc.items()}, "snr_single_on": R["cube_rod_mN"][0] / sd["on"]}
    fig, ax = plt.subplots(figsize=size(mode, 3.1, 2.6, 7.2, 5.4))
    bins = np.linspace(-1.5, 1.5, 61)
    ax.hist(res["off"], bins=bins, color=C1, alpha=0.55, density=True, label="fan off, sd %.2f mN" % sd["off"])
    ax.hist(res["on"], bins=bins, color=C2, alpha=0.45, density=True, label="fan on, sd %.2f mN" % sd["on"])
    ax.set_xlabel("Reading minus its segment mean (mN)")
    ax.set_ylabel("Probability density")
    ax.legend(loc="upper left")
    save(fig, "fig_noise", mode)


def main():
    os.makedirs(OUT_PDF, exist_ok=True)
    os.makedirs(OUT_PNG, exist_ok=True)
    runs = reduce_all()
    pts, P = sweep()
    for mode in ("report", "slide"):
        style(mode)
        fig_axis_profile(mode)
        fig_boundary_layer(mode)
        fig_fan(mode)
        fig_calibration(mode)
        fig_timeseries(runs, mode)
        fig_sweep(pts, P, mode)
        fig_cd(P, mode)
        fig_bodies(mode)
        fig_methods(mode)
        fig_stability(mode)
        fig_noise(runs, mode)
    with open(os.path.join(HERE, "results_computed.json"), "w") as f:
        json.dump(R, f, indent=1, default=float)
    show = {k: v for k, v in R.items() if k not in ("steps_mN",)}
    print(json.dumps(show, indent=1, default=lambda o: round(float(o), 4)))


if __name__ == "__main__":
    main()
