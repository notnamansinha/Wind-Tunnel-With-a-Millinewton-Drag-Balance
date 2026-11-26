"""Shared data, charts, renders and page helpers for make_report.py and make_calcs.py (ENR206 R3.2).

Numbers come from the project's generated data (design/paper_design.json + paper_design.py, Calibration_and_Data/*.json,
CFD_results.json) or are copied from a named result file (typed into make_calcs.py, because those .md files are archived).
Charts are redrawn here with matplotlib in one style.
Evidence images that are archived from the repo (CFD figures, SPICE plots, Wokwi screenshots, the fan-curve proof) are read from
99_Source_Files/evidence_images.zip (repo-relative paths inside; filled from the originals while they exist, copy only).
Json / csv inputs are read from their own folders; a copy is kept in build/report_img/src/ as a fallback.

Page style and writing rules: docstyle.py (not edited here).
"""
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from PIL import Image  # noqa: E402
from reportlab import rl_config  # noqa: E402
from reportlab.lib.colors import Color  # noqa: E402

rl_config.useA85 = 0          # binary image streams (ASCII85 would add 25 % to the file size)

import docstyle as ds  # noqa: E402
from docstyle import (GREEN, GREY, INK, LINE, MM, NAVY, ORANGE, ORANGE_D, PALE, PALE_B, PALE_G, PALE_R, PH, PW, RED,  # noqa: E402,F401
                      WHITE, wrap)

HERE = Path(__file__).resolve().parent            # 99_Source_Files/manual
ROOT = HERE.parent                                # 99_Source_Files
PKG = ROOT.parent                                 # repo root
OUT_DOCS = PKG / "01_START_HERE"
IMG = ROOT / "build" / "report_img"
SRC = IMG / "src"
EQD = IMG / "eq"
for _d in (OUT_DOCS, IMG, SRC, EQD, IMG / "check"):
    _d.mkdir(parents=True, exist_ok=True)


# ============================================================================================ source files (cached)
def cached(rel):
    """path of a package file; copied into build/report_img/src/ so the PDFs rebuild after the repo is tidied."""
    s = PKG / rel
    d = SRC / rel
    if s.exists():
        if not d.exists() or d.stat().st_size != s.stat().st_size or d.stat().st_mtime < s.stat().st_mtime:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)
        return d
    if d.exists():
        return d
    raise FileNotFoundError(rel)


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ============================================================================================ evidence images (zip)
# Every image the PDFs embed from the simulations folder is kept in 99_Source_Files/evidence_images.zip, under its repo-relative
# path, because the loose PNG / JPG files are archived. The zip is filled from the originals while they exist (copy only).
EVZIP = ROOT / "evidence_images.zip"
_CFD_FIGS = ["fig01_midplane_mean_velocity.png", "fig02_centreline_speed_and_static_pressure.png", "fig03_total_pressure_loss_vs_1D.png",
             "fig04_test_section_uniformity.png", "fig05_near_wall_separation_check.png", "fig06_cube_wake.png", "fig08_convergence_history.png"]
_SPICE_PLOTS = ["01_fan_pwm_edges.png", "01_fan_pwm_waveforms.png", "02_tach_input.png", "03_ntc_ambient.png", "04_heated_probe.png",
                "05_rc_filters.png", "06_i2c_rise.png", "07_bss138_level_shifter.png", "09_ltspice_vs_ngspice_fan.png", "11_power_inrush.png"]
WOKWI_R31 = ["R31_runA_tach20Hz_knob100pct_serial.jpg", "R31_runB_tach50Hz_1500rpm_ntc_open.jpg", "R31_runC_tach100Hz_3000rpm_mpu_removed.jpg",
             "R31_runD_no_tach_lcd_hx_duty100_tach_fault.jpg", "R31_runE_sw1_late_mock_after_lcd_found.jpg", "R31_sweep_tach40Hz_1200rpm_ntc0C.png",
             "R31_sweep_tach60Hz_1800rpm_ntc24C.png", "R31_dragrun1_step1_end_lcd_force.png", "R31_dragrun1_step2_duty77_lcd_force.png",
             "R31_dragrun1_step3_duty100_lcd_force.png", "R31_drag_step3_duty100_lcd_F_0.003498N.png"]
WOKWI_R3 = ["01_running_interlock_knob_not_at_zero.jpg", "02_running_knob_50pct_lcd_rpm_duty.jpg", "03_serial_override_duty_30.jpg",
            "04_auto_rearms_interlock.jpg", "05_tare_cal_force_1.85kg.jpg", "06_run2_fixed_fw_knob_100pct.jpg", "07_run3_final_fw_50pct_force.jpg",
            "08_run4_final_fw_hx6us_50pct_force.jpg", "T01_runA_tach20Hz_600rpm_interlock.jpg", "T02_runA_knob_100pct.jpg", "T03_runA_knob_back_to_0pct.jpg",
            "T04_runB_tach50Hz_1500rpm_ntc_open.jpg", "T05_runC_tach100Hz_3000rpm_mpu_removed.jpg", "T06_runD_no_lcd_no_hx711_tare_pending.jpg",
            "T07_runD_stall_0Hz_tach_fault_duty100.jpg", "T08_runE_sw1_late_lcd_found_tare_after_power.jpg", "T09_runE2_final_fw_after_lcd_found_rpm_ok.jpg"]
EVIDENCE = (["06_Simulations/1_Airflow_and_Fan/CFD/figures/" + f for f in _CFD_FIGS]
            + ["06_Simulations/1_Airflow_and_Fan/plots/00_fan_curve_digitisation_proof.png"]
            + ["06_Simulations/2_SPICE_circuit/plots/" + f for f in _SPICE_PLOTS]
            + ["06_Simulations/3_Wokwi_firmware/screenshots/" + f for f in WOKWI_R31 + WOKWI_R3])


def make_evidence_zip():
    """add every EVIDENCE image that still exists in the repo and is not yet in the zip (copy only, originals untouched)."""
    import zipfile
    have = set()
    if EVZIP.exists():
        with zipfile.ZipFile(EVZIP) as z:
            have = set(z.namelist())
    todo = [r for r in EVIDENCE if r not in have and (PKG / r).exists()]
    if todo:
        with zipfile.ZipFile(EVZIP, "a" if EVZIP.exists() else "w", zipfile.ZIP_DEFLATED) as z:
            for r in todo:
                z.write(PKG / r, r)
        print("evidence_images.zip: added", len(todo), "files")


_EVCACHE = {}


def EV(rel, trim=None):
    """an evidence image as a PIL image, read from evidence_images.zip. Matched on the path below the top folder, so a renamed
    top folder (e.g. 06_Simulations -> 06_Simulations) still finds it. Plots are cropped to their content; screenshots are not."""
    import io
    import zipfile
    key = rel.split("/", 1)[1]
    if rel not in _EVCACHE:
        with zipfile.ZipFile(EVZIP) as z:
            name = next((n for n in z.namelist() if n.split("/", 1)[-1] == key), None)
            if name is None:
                raise FileNotFoundError("%s is not in %s" % (rel, EVZIP))
            data = z.read(name)
        if rel.lower().endswith(".jpg"):            # JPEG screenshots: unpack the bytes as they are, so the PDF keeps them as JPEG
            out = IMG / "ev" / Path(rel).name
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(data)
            _EVCACHE[rel] = out
            return out
        im = Image.open(io.BytesIO(data))
        im.load()
        if trim is None:
            trim = "screenshots" not in rel
        _EVCACHE[rel] = trim_white(im) if trim else im
    return _EVCACHE[rel]


def trim_white(im, pad=12):
    """crop the white margins of a figure."""
    from PIL import ImageChops
    rgb = im.convert("RGB")
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255))).convert("L").point(lambda v: 255 if v > 12 else 0)
    bb = diff.getbbox()
    if not bb:
        return rgb
    return rgb.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(rgb.width, bb[2] + pad), min(rgb.height, bb[3] + pad)))


make_evidence_zip()
PD = jload(ROOT / "design" / "paper_design.json")
SPEC = jload(ROOT / "design" / "tunnel_spec.json")
MC = jload(ROOT / "Calibration_and_Data" / "measurement_chain.json")
AP = jload(ROOT / "Calibration_and_Data" / "airspeed_pair.json")
PE = jload(ROOT / "Calibration_and_Data" / "performance_estimates.json")
CFD = jload(cached("06_Simulations/1_Airflow_and_Fan/CFD/CFD_results.json"))
F = PD["fan_check"]
OP = F["operating_point_100pct"]
CASES = F["cases"]
SM = SPEC["summary"]

# the design model itself (no side effects on import): curves for the charts, checked against paper_design.json
sys.path.insert(0, str(ROOT / "design"))
import paper_design as PDM  # noqa: E402

_S, _D95, _XS = PDM.design()
_FC, _CURVES = PDM.fan_check(_S)
assert abs(_FC["operating_point_100pct"]["v_test_mps"] - OP["v_test_mps"]) < 0.006, "paper_design.py no longer matches paper_design.json"
assert abs(_FC["system_loss_at_need_Pa"] - F["system_loss_at_need_Pa"]) < 0.006

# ============================================================================================ chart style
C1, C2, C3, C4, C5, C6, C7, C8 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"
HNAVY, HINK, HGREY, HLIM, HGRID = "#18345c", "#1a1a1f", "#6b6b73", "#c62828", "#e3e3e8"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 8.6, "axes.titlesize": 9.2, "axes.titleweight": "bold", "axes.labelsize": 8.6,
    "xtick.labelsize": 8.0, "ytick.labelsize": 8.0, "legend.fontsize": 7.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#55555c", "axes.linewidth": 0.8, "axes.grid": True, "grid.color": HGRID, "grid.linewidth": 0.6,
    "axes.axisbelow": True, "axes.titlelocation": "left", "axes.titlepad": 6, "legend.frameon": False, "lines.linewidth": 1.8,
    "savefig.dpi": 220, "mathtext.fontset": "dejavusans", "axes.labelcolor": HINK, "xtick.color": "#44444a", "ytick.color": "#44444a"})


def fig_mm(w, h, **kw):
    return plt.subplots(figsize=(w / 25.4, h / 25.4), **kw)


def save_fig(fig, name):
    p = IMG / name
    fig.savefig(p, dpi=220)
    plt.close(fig)
    return p


def lab_end(ax, x, y, text, color, dx=4, dy=0, size=7.8, ha="left", va="center", bold=True):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=size, ha=ha, va=va,
                fontweight="bold" if bold else "normal")


# ============================================================================================ charts: airflow + fan
CFM = PDM.CFM


def ch_fan_system(w, h, name="fan_vs_system.png", cfd=False):
    Qf, pf, cfm, mm = _CURVES
    fig, ax = fig_mm(w, h)
    grid = np.linspace(0.002, 0.040, 120)
    req = {}
    for k in PDM.CASES:
        c = PDM.CASES[k]
        req[k] = (grid * (1 + c["leak"]) / CFM, np.array([sum(PDM.system_losses(_S, x, k)[0].values()) for x in grid]) / (1 - c["penalty"]))
    ax.fill_between(req["low"][0], req["low"][1], np.interp(req["low"][0], req["high"][0], req["high"][1]), color=C2, alpha=0.16, lw=0)
    ax.plot(*req["nominal"], color=C2, lw=2.2)
    for s, ls, a in ((1.0, "-", 1), (0.8, "--", 0.9), (0.6, ":", 0.9), (0.4, "-.", 0.9)):
        ax.plot(Qf * s / CFM, pf * s * s, ls, color=C1, lw=2.0 if s == 1 else 1.3, alpha=a)
        i = int(np.argmin(np.abs(pf * s * s - 2.0 * s)))
    ax.text(3, 63.5, "fan at 3000 rpm (100 % PWM)", color=C1, fontsize=7.8, fontweight="bold")
    ax.text(3, 41.5, "2400 rpm", color=C1, fontsize=7.5)
    ax.text(3, 23.2, "1800 rpm", color=C1, fontsize=7.5)
    ax.text(3, 10.8, "1200 rpm", color=C1, fontsize=7.5)
    N = CASES["nominal"]
    xo, yo = N["Q_fan_100pct_cfm"], N["p_fan_100pct_Pa"]
    ax.axvline(PD["flow"]["Q_cfm"], color=HGREY, lw=0.9, ls="--")
    ax.text(PD["flow"]["Q_cfm"] - 1, 69, "51.9 cfm needed\nfor 5 m/s", fontsize=7.5, color=HGREY, ha="right", va="top")
    ax.plot([xo], [yo], "o", ms=7, color=HINK, zorder=5)
    ax.annotate("full speed: %.1f cfm, %.1f Pa\n= %.2f m/s in the test section" % (xo, yo, N["v_test_100pct_mps"]), (xo, yo), xytext=(-8, 38),
                textcoords="offset points", ha="right", fontsize=7.8, fontweight="bold", arrowprops=dict(arrowstyle="-", color=HINK, lw=0.8))
    ax.text(84, req["nominal"][1][-1] * 0 + 30, "tunnel loss\n(best estimate,\nband = low ... high)", color=C2, fontsize=7.8, fontweight="bold",
            ha="right", va="center")
    if cfd:
        for g, mk in (("2.0", "s"), ("1.4", "^"), ("1.0", "D")):
            pr = CFD["predictions"]["dx" + g]
            c = CFD["cases"]["dx%s_cube_fan100" % g]
            ax.plot([pr["Q_100pct_cfm"]], [c["fan_static_required_Pa"]], mk, ms=6, color=C7, mec="white", mew=0.8, zorder=6)
            q5 = CFD["cases"]["dx%s_cube_q5" % g]
            ax.plot([q5["Q_cfm"]], [q5["fan_static_required_Pa"]], mk, ms=6, color=C7, mec="white", mew=0.8, zorder=6)
        ax.text(14, 36, "purple = CFD (2.0 / 1.4 / 1.0 mm grids):\nfull speed, and the 5 m/s flow", color=C7, fontsize=7.6,
                fontweight="bold", va="center")
    ax.set_xlim(0, 85)
    ax.set_ylim(0, 72)
    ax.set_xlabel("air flow through the fan (cfm)")
    ax.set_ylabel("static pressure (Pa)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def speed_vs_pwm():
    Qf, pf, cfm, mm = _CURVES
    a2 = (_S["test_section"]["side_mm"] / 1000) ** 2
    sp = np.linspace(0.2, 1.0, 33)
    vv = {k: np.array([PDM.solve_Q(_S, Qf, pf, s, k) / a2 for s in sp]) for k in PDM.CASES}
    return PDM.pwm_of(3000 * sp), vv


def ch_speed_pwm(w, h, name="speed_vs_pwm.png"):
    pw, vv = speed_vs_pwm()
    fig, ax = fig_mm(w, h)
    ax.fill_between(pw, vv["high"], vv["low"], color=C1, alpha=0.16, lw=0)
    ax.plot(pw, vv["nominal"], color=C1, lw=2.2)
    ax.axhline(5.0, color=HLIM, lw=1.0, ls="--")
    ax.axhline(5.25, color=HGREY, lw=0.9, ls=":")
    ax.text(6, 4.92, "design speed 5 m/s", color=HLIM, fontsize=7.6, fontweight="bold", va="top")
    ax.text(6, 5.33, "acceptance: ≥ 5.25 m/s at 100 %", color=HGREY, fontsize=7.4, va="bottom")
    ax.plot([F["pwm_for_design_speed_pct"]], [5.0], "o", color=HINK, ms=5)
    ax.annotate("5 m/s at %.0f %% PWM\n(%d rpm)" % (F["pwm_for_design_speed_pct"], F["rpm_for_design_speed"]), (F["pwm_for_design_speed_pct"], 5.0),
                xytext=(8, -42), textcoords="offset points", ha="left", fontsize=7.6, arrowprops=dict(arrowstyle="-", lw=0.7),
                bbox=dict(fc="white", ec="none", pad=1))
    ax.plot([100], [OP["v_test_mps"]], "o", color=HINK, ms=5)
    ax.annotate("%.2f m/s" % OP["v_test_mps"], (100, OP["v_test_mps"]), xytext=(-6, 8), textcoords="offset points", ha="right", fontsize=7.8,
                fontweight="bold")
    ax.text(40, 1.2, "line = best estimate, band = low ... high loss case", fontsize=7.4, color=HGREY)
    ax.set_xlim(0, 102)
    ax.set_ylim(0, 7)
    ax.set_xlabel("fan PWM duty (%)   [600 rpm at 5 %, 3000 rpm at 100 %]")
    ax.set_ylabel("test-section speed (m/s)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


LOSS_NAMES = list(F["loss_breakdown_at_need_Pa"].keys())


def ch_loss_breakdown(w, h, name="loss_breakdown.png"):
    lb = {k: CASES[k]["loss_breakdown_Pa"] for k in CASES}
    nom = np.array([lb["nominal"][k] for k in LOSS_NAMES])
    lo = np.array([lb["low"][k] for k in LOSS_NAMES])
    hi = np.array([lb["high"][k] for k in LOSS_NAMES])
    fig, ax = fig_mm(w, h)
    y = np.arange(len(LOSS_NAMES))
    ax.barh(y, nom, height=0.62, color=C1)
    ax.errorbar(nom, y, xerr=[np.clip(nom - lo, 0, None), np.clip(hi - nom, 0, None)], fmt="none", ecolor=HINK, elinewidth=0.9, capsize=2.5)
    for yy, v, hh in zip(y, nom, hi):
        ax.text(max(hh, v) + 0.15, yy, "%.2f" % v, va="center", fontsize=7.4, color=HINK)
    ax.set_yticks(y)
    ax.set_yticklabels([n.replace("exhaust finger guard", "exhaust guard (dropped, kept)") for n in LOSS_NAMES])
    ax.invert_yaxis()
    ax.set_xlim(0, 9.6)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("loss at 5 m/s (Pa); whisker = low ... high case")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_delta(w, h, name="delta_vs_side.png"):
    sides = np.linspace(55, 90, 200)
    fig, ax = fig_mm(w, h)
    ax.axhspan(2, 3, color=C3, alpha=0.13, lw=0)
    ax.text(89.5, 2.93, "thesis range 2 ... 3 (eq. 20)", color="#0d6e4c", fontsize=7.6, va="top", ha="right", fontweight="bold")
    ax.plot(sides, PDM.disc(PDM.FAN_BORE) / (sides / 1000) ** 2, color=C1, lw=2.2, label="δ on the Ø117 mm fan bore (used)")
    ax.plot(sides, PDM.disc(PDM.FAN_FRAME) / (sides / 1000) ** 2, "--", color=HGREY, lw=1.3, label="δ on the 120 mm frame size")
    ax.legend(loc="upper right", fontsize=7.4)
    a = PD["test_section"]["side_mm"]
    ax.axvline(a, color=HLIM, lw=1.1)
    ax.plot([a], [PD["fan_section"]["delta_on_bore"]], "o", color=HLIM, ms=5)
    ax.text(a + 0.6, 3.55, "chosen: 70 mm\nδ = %.2f on the bore" % PD["fan_section"]["delta_on_bore"], color=HLIM, fontsize=7.8, fontweight="bold")
    ax.axvline(PD["test_section"]["a_max_for_delta2_mm"], color=HGREY, lw=0.8, ls=":")
    ax.text(PD["test_section"]["a_max_for_delta2_mm"] + 0.5, 1.45, "δ = 2 at\n73.3 mm", color=HGREY, fontsize=7.2)
    ax.set_ylim(1.3, 4.0)
    ax.set_xlim(55, 90)
    ax.set_xlabel("test-section side a (mm)")
    ax.set_ylabel("δ = A_fan / A_test")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_porosity(w, h, name="porosity_vs_wall.png"):
    hc = PD["honeycomb"]
    H = PD["settling"]["side_mm"]
    wl = np.linspace(0.15, 0.6, 50)
    fig, ax = fig_mm(w, h)
    ax.plot(wl, [PDM.straw_beta(PDM.STRAW_OD, PDM.STRAW_OD - 2 * x, hc["cells_square_packing"], H) for x in wl], color=C1, lw=2.2)
    fb = hc["fallback_if_walls_thicker"][0]
    ax.plot(wl, [PDM.straw_beta(fb["OD_mm"], fb["OD_mm"] - 2 * x, fb["cells"], H) for x in wl], "--", color=HGREY, lw=1.4)
    ax.text(0.16, 0.872, "6 mm straws,\n529 cells", color=C1, fontsize=7.8, fontweight="bold", va="top")
    lab_end(ax, 0.42, PDM.straw_beta(8, 8 - 0.84, 289, H), "8 mm fallback, 289 cells", HGREY, dx=4, dy=9, ha="left")
    ax.axhline(0.8, color=HLIM, ls="--", lw=1)
    ax.text(0.155, 0.79, "thesis: β ≥ 0.8", color=HLIM, fontsize=7.6, va="top", fontweight="bold")
    for xw, t in ((0.3, "0.3 mm assumed\nβ = 0.855"), (hc["max_wall_for_beta_0.8_mm"], "0.42 mm\nβ = 0.80"), (0.5, "0.5 mm accepted\nβ = 0.767")):
        b = PDM.straw_beta(6, 6 - 2 * xw, 529, H)
        ax.plot([xw], [b], "o", color=HINK, ms=4.5, zorder=5)
        ax.annotate(t, (xw, b), xytext=(-4, -22), textcoords="offset points", fontsize=7.2, ha="right")
    ax.set_xlabel("measured straw wall (mm)")
    ax.set_ylabel("porosity β (whole 140 x 140 mm section)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_bl(w, h, name="boundary_layer.png"):
    fig, ax = fig_mm(w, h)
    ax.plot(_XS * 1000, _D95 * 1000, color=C1, lw=2.2)
    a = PD["test_section"]["side_mm"]
    ax.axvline(a, color=HGREY, lw=0.9, ls="--")
    ax.plot([a], [PD["flow"]["delta95_at_model_mm"]], "o", color=HINK, ms=5)
    ax.annotate("%.2f mm at the model\n(x = 70 mm)" % PD["flow"]["delta95_at_model_mm"], (a, PD["flow"]["delta95_at_model_mm"]), xytext=(8, -26),
                textcoords="offset points", fontsize=7.6)
    ax.plot([140], [PD["flow"]["delta95_max_mm"]], "o", color=HINK, ms=5)
    ax.annotate("%.2f mm at the end" % PD["flow"]["delta95_max_mm"], (140, PD["flow"]["delta95_max_mm"]), xytext=(-6, 6), textcoords="offset points",
                ha="right", fontsize=7.6)
    ax.set_xlim(0, 145)
    ax.set_ylim(0, 3.8)
    ax.set_xlabel("distance along the test-section floor x (mm)")
    ax.set_ylabel("δ95 at 5 m/s (mm)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_cfd_losses(w, h, name="cfd_vs_1d_losses.png"):
    c = CFD["cases"]["dx1.0_cube_q5"]
    names = list(c["loss_components_Pa"].keys())
    short = {"inlet edge (lumped 1-D, K_in 0.5)": "inlet edge (1-D term)", "straws + corner stops (to X 60)": "straws + corner stops",
             "settling walls + turbulence screen": "settling + turb. screen", "test section (walls + model) to J3": "test section + model",
             "diffuser to J4": "diffuser", "fan plate to fan face": "fan plate", "exhaust guard (lumped 1-D)": "exhaust guard (1-D term)"}
    cf = np.array([c["loss_components_Pa"][n] for n in names])
    od = np.array([c["one_d_sealed_same_Q_Pa"][n] for n in names])
    fig, ax = fig_mm(w, h)
    y = np.arange(len(names))
    ax.barh(y - 0.19, cf, height=0.36, color=C7, label="CFD, 1.0 mm grid")
    ax.barh(y + 0.19, od, height=0.36, color=C2, label="1-D model, sealed, same flow")
    for yy, a, b in zip(y, cf, od):
        if a - b > 0.1:
            ax.text(max(a, b) + 0.06, yy, "+%.2f" % (a - b), va="center", fontsize=7.2, color=C7, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels([short.get(n, n) for n in names])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 3.3)
    ax.set_xlabel("total-pressure loss at 5 m/s (Pa)")
    ax.legend(loc="lower right")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


# ============================================================================================ charts: measurement chain
def ch_snr(w, h, name="snr_vs_speed.png"):
    fig, ax = fig_mm(w, h)
    for mdl, ls in (("cube 12", "-"), ("sphere 13.54", "--")):
        rows = MC["sweep"][mdl]
        V = [x["V"] for x in rows]
        ax.semilogy(V, [x["snr_single"] for x in rows], ls, color=C1)
        ax.semilogy(V, [x["snr_bracket"] for x in rows], ls, color=C2)
    rows = MC["sweep"]["cube 12"]
    lab_end(ax, rows[-1]["V"], rows[-1]["snr_bracket"], "30 s off/on/off", C2, dx=-2, dy=8, ha="right")
    lab_end(ax, rows[-1]["V"], rows[-1]["snr_single"], "one 10 Hz sample", C1, dx=-2, dy=9, ha="right")
    ax.text(1.3, 260, "solid = 12 mm cube, dashed = Ø13.54 mm sphere", fontsize=7.3, color=HGREY, va="top")
    ax.set_ylim(0.4, 400)
    ax.axhline(5, color=HLIM, lw=0.9)
    ax.axvline(4, color=HGREY, lw=0.8, ls=":")
    t = MC["target"]
    ax.plot([4], [t["snr_single"]], "o", color=HINK, ms=5, zorder=5)
    ax.annotate("cube at 4 m/s:\nSNR %.1f per sample" % t["snr_single"], (4, t["snr_single"]), xytext=(8, -30), textcoords="offset points",
                fontsize=7.6, fontweight="bold", bbox=dict(fc="white", ec="none", pad=1.2), arrowprops=dict(arrowstyle="-", lw=0.7))
    ax.text(1.3, 5.6, "target SNR ≥ 5", color=HLIM, fontsize=7.6, fontweight="bold")
    ax.set_xlabel("test-section speed (m/s)")
    ax.set_ylabel("drag signal / noise")
    ax.set_xlim(1.2, 6.6)
    ax.grid(which="both", alpha=0.6)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_cd_unc(w, h, name="cd_uncertainty.png"):
    fig, ax = fig_mm(w, h)
    sty = (("U2_full_pair", C6, "BMP280 pair as speed (R3.2)"), ("U2_full", C2, "good reference (hot-wire / Pitot)"),
           ("U2_prec", C1, "force precision only"))
    for k, col, lab in sty:
        for mdl, ls in (("cube 12", "-"), ("sphere 13.54", "--")):
            rows = MC["sweep"][mdl]
            ax.plot([x["V"] for x in rows], [100 * x[k] for x in rows], ls, color=col, lw=1.9)
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color=col, lw=2) for k, col, lab in sty] + [Line2D([], [], color=HGREY, lw=1.6),
                                                                      Line2D([], [], color=HGREY, lw=1.6, ls="--")]
    ax.legend(hs, [lab for k, col, lab in sty] + ["12 mm cube", "Ø13.54 mm sphere"], loc="upper right", fontsize=7.3)
    for yv in (10, 25):
        ax.axhline(yv, color=HGREY, lw=0.8, ls=":")
        ax.text(1.25, yv + 0.8, "±%d %%" % yv, fontsize=7.2, color=HGREY)
    ax.set_ylim(0, 60)
    ax.set_xlim(1.2, 6.6)
    ax.set_xlabel("test-section speed (m/s)")
    ax.set_ylabel("Cd uncertainty, k = 2 (%)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


STEP_KEYS = [("force_cube 12", "cube drag", C1), ("dp_pair_Pa", "BMP280 pair dp", C2), ("rpm", "rpm (tach)", C3),
             ("ina219_mA", "INA219 current", C4), ("mpu_mg", "MPU6050 vibration", C7), ("ntc_K", "ambient NTC", C8)]


def ch_steps(w, h, name="sensor_steps.png", legend_out=False):
    fig, ax = fig_mm(w, h)
    x = np.arange(len(MC["checks"]))
    for i, (k, lab, col) in enumerate(STEP_KEYS):
        ratio = [abs(c[k][0]) / c[k][1] if c[k][1] else 0 for c in MC["checks"]]
        ax.semilogy(x + (i - 2.5) * 0.06, np.maximum(ratio, 1e-2), "o-", ms=3.8, lw=1.4, color=col, label=lab)
    ax.axhline(3, color=HLIM, lw=1.1)
    ax.text(len(x) - 1, 2.4, "pass line: change ≥ 3 x noise", fontsize=7.6, color=HLIM, ha="right", va="top", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([c["from_to"].replace(" %", "") + " %" for c in MC["checks"]], fontsize=7.2)
    ax.set_ylabel("change / noise of the change")
    ax.set_xlabel("duty step (nominal loss case, 30 s averages)")
    ax.grid(which="both", alpha=0.6)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.13) if legend_out else (0.5, 1.0), fontsize=7.4)
    ax.set_ylim(0.1, 20000)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_dp(w, h, name="dp_vs_duty.png"):
    fig, ax = fig_mm(w, h)
    duty = [s["duty_pct"] for s in MC["steps"]]
    for case, col, ls in (("low", C3, "--"), ("nominal", C1, "-"), ("high", C2, "--")):
        ax.plot(duty, [s["airspeed_pair"]["dp_Pa"] for s in MC["steps_by_case"][case]], ls, color=col, marker="o", ms=3.2,
                lw=2.0 if case == "nominal" else 1.3)
    last = {k: MC["steps_by_case"][k][-1]["airspeed_pair"]["dp_Pa"] for k in ("low", "nominal", "high")}
    lab_end(ax, 100, last["low"], "low loss", C3, dx=-4, dy=6, ha="right", size=7.4)
    lab_end(ax, 100, last["nominal"], "best estimate", C1, dx=4, dy=0, size=7.4)
    lab_end(ax, 100, last["high"], "high loss", C2, dx=-4, dy=-8, ha="right", size=7.4)
    ax.set_xlim(0, 118)
    ax.set_ylim(0, 28)
    ax.set_xlabel("fan duty (%)")
    ax.set_ylabel("dp = p_U5 - p_U10 (Pa)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_uv(w, h, name="uv_vs_duty.png"):
    st = AP["steps_nominal"]
    d = [s["duty_pct"] for s in st]
    fig, ax = fig_mm(w, h)
    for k, col, lab, lw, dy in (("u_v_total_1sigma_pct", HINK, "total (1σ)", 2.4, 6), ("u_v_rand_30s_bracket_pct", C1, "noise, 30 s bracket", 1.5, 0),
                                ("u_v_sys_K_pct", C2, "DP_K spread", 1.5, -6), ("u_v_sys_floor_tap_pct", C3, "floor-tap bias", 1.5, 0)):
        ax.plot(d, [s[k] for s in st], color=col, lw=lw, marker="o", ms=3)
        lab_end(ax, d[-1], st[-1][k], lab, col, dx=4, dy=dy, size=7.3)
    ax.set_xlim(5, 135)
    ax.set_xticks(range(10, 101, 10))
    ax.set_ylim(0, 9)
    ax.set_xlabel("fan duty (%)")
    ax.set_ylabel("speed uncertainty u(v) (%)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def airspeed_schematic(w, h, name="airspeed_pair_side.png"):
    """side view (X-Z) of the air path with the two pressure points, from tunnel_spec.json; every label in mm."""
    st, sz = SM["stations"], SM["sizes"]
    zc, A, H, Bx = sz["ZC"], sz["A"], sz["H"], sz["B"]
    pa = PE["airspeed_pair"]
    bx = SM["balance_box"]
    fig, ax = fig_mm(w, h)
    ax.grid(False)
    duct = HNAVY
    top = [(0, zc + H / 2), (st["con_w0"], zc + H / 2), (st["con_w1"], zc + A / 2), (st["dif_w0"], zc + A / 2), (st["dif_w1"], zc + Bx / 2),
           (st["fan_in"], zc + Bx / 2)]
    ax.plot(*zip(*top), color=duct, lw=1.7)
    ax.plot(*zip(*[(x, 2 * zc - z) for x, z in top]), color=duct, lw=1.7)
    for x, hh in ((0, H), (st["J1"], H), (st["J2"], A), (st["J3"], A), (st["J4"], Bx)):
        ax.add_patch(Rectangle((x - 1.5, zc - hh / 2 - 15), 3, hh + 30, fc="#9aa5b1", ec="none"))
    ax.add_patch(Rectangle((st["fan_in"], zc - 60), st["fan_out"] - st["fan_in"], 120, fc="#d9dde3", ec="#555555", lw=0.8))
    ax.text((st["fan_in"] + st["fan_out"]) / 2, zc, "fan", ha="center", va="center", fontsize=7.2, rotation=90)
    ax.add_patch(Rectangle((-20, 0), st["fan_out"] + 20, 3, fc="#c8b18a", ec="none"))
    ax.add_patch(Rectangle((bx["x"][0], bx["z"][0]), bx["x"][1] - bx["x"][0], bx["z"][1] - bx["z"][0], fc="#eef3fb", ec=duct, lw=1.0))
    ax.text(bx["x"][0] + 3, bx["z"][0] + 3, "sealed\nbalance box", fontsize=7.2, color=duct, va="bottom")
    xm = st["model"]
    ax.plot([xm, xm], SM["cell"]["sting"], color="#333333", lw=1.3)
    ax.add_patch(Rectangle((xm - 6, zc - 6), 12, 12, fc="#666666", ec="none"))
    ax.add_patch(Rectangle((st["ts_w0"], zc - A / 2), st["ts_w1"] - st["ts_w0"], A, fc=C1, alpha=0.07, ec="none"))
    ax.annotate("Ø8 mm sting hole: the box sees\nthe test-section static pressure", xy=(xm + 3, zc - A / 2), xytext=(372, 22), fontsize=7.6,
                arrowprops=dict(arrowstyle="-", lw=0.8))
    px, pz, tp = pa["pod_mm"]["x"], pa["pod_mm"]["z"], pa["tap_mm"]
    green = "#1b7a3a"
    ax.add_patch(Rectangle((px[0], pz[0]), px[1] - px[0], pz[1] - pz[0], fc="#e3f0e4", ec=green, lw=1.3, zorder=3))
    ax.plot([tp["x"]], [tp["z"]], "o", color=HLIM, ms=4.5, zorder=4)
    ax.annotate("U5 (0x76) in the sealed P10 pod, +Y wall\npod X %.0f-%.0f mm, Z %.0f-%.0f mm" % (*px, *pz), xy=((px[0] + px[1]) / 2, pz[1]),
                xytext=(-15, 236), fontsize=7.6, color=green, fontweight="bold", arrowprops=dict(arrowstyle="-", lw=0.8, color=green))
    ax.annotate("Ø%g mm static tap in M08\nX %.0f mm, Z %.0f mm (after the straws)" % (tp["d"], tp["x"], tp["z"]), xy=(tp["x"], tp["z"]),
                xytext=(-15, 12), fontsize=7.6, color=HLIM, arrowprops=dict(arrowstyle="-", lw=0.8, color=HLIM))
    ux, uz = pa["u10_mm"]["x"], pa["u10_mm"]["z"]
    ax.add_patch(Rectangle((ux[0], uz[0]), ux[1] - ux[0], uz[1] - uz[0], fc="#e3f0e4", ec=green, lw=1.3, zorder=3))
    ax.annotate("U10 (0x77) on the +Y box wall\nX %.0f-%.0f mm, Z %.0f-%.1f mm" % (*ux, *uz), xy=(ux[1], (uz[0] + uz[1]) / 2),
                xytext=(455, 40), fontsize=7.6, color=green, fontweight="bold", arrowprops=dict(arrowstyle="-", lw=0.8, color=green))
    ax.annotate("", xy=(st["con_w0"] + 40, zc - 30), xytext=(8, zc - 30), arrowprops=dict(arrowstyle="-|>", lw=1.6, color=C1))
    ax.text(12, zc - 24, "air in", fontsize=7.6, color=C1, fontweight="bold")
    ax.text(st["ts_w0"] + 4, zc + A / 2 + 5, "test section 70 x 70 mm", fontsize=7.4, color=duct)
    ax.text(4, zc + H / 2 - 4, "settling chamber\n140 x 140 mm", fontsize=7.4, color=duct, va="top")
    ax.text(st["fan_out"], -20, "side view, X along the flow; all sizes in mm", fontsize=7.2, ha="right", color=HGREY)
    ax.set_xlim(-25, st["fan_out"] + 8)
    ax.set_ylim(-26, 252)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.1)
    return save_fig(fig, name)


# ============================================================================================ charts: electronics
I2C_CASES = [  # 06_i2c_rise_R3.2_hand_calc.md, "Results" (Rp per line, 3.3 V-side sink, label)
    (1632.0, 1.78, "R3.2, every pull-up kept", C8),
    (1950.0, 1.49, "R3.1 bus / U10 lifted only", HGREY),
    (2423.0, 1.20, "case A: U5 + U10 lifted, MPU fitted", C6),
    (3333.0, 0.87, "case B: U10 lifted, no MPU6050", C1),
    (5000.0, 0.58, "U5 + U10 lifted, no MPU (avoid)", C4)]


def ch_i2c(w, h, name="i2c_rise_sink.png"):
    fig, (a1, a2) = fig_mm(w, h, ncols=2, gridspec_kw=dict(width_ratios=[1.25, 1]))
    C = np.array([50, 100, 200, 300, 400.0])
    for rp, sink, lab, col in I2C_CASES:
        a1.plot(C, 0.847 * rp * C * 1e-3, "o-", ms=3.2, color=col, lw=1.6)
        tag = {2423.0: "  (A)", 3333.0: "  (B)"}.get(rp, "")
        a1.text(408, 0.847 * rp * 0.4, "%.3f kΩ%s" % (rp / 1000, tag), color=col, fontsize=7.2, fontweight="bold", va="center")
    a1.axhline(1000, color=HLIM, lw=1)
    a1.text(52, 1030, "limit 1000 ns (100 kHz)", color=HLIM, fontsize=7.4, fontweight="bold")
    a1.set_xlabel("bus capacitance (pF)")
    a1.set_ylabel("rise time 0.3 → 0.7 VDD (ns)")
    a1.set_title("rise = 0.847 Rp C", fontsize=8.6)
    a1.set_xlim(40, 520)
    a1.set_xticks([50, 100, 200, 300, 400])
    a1.set_ylim(0, 1800)
    y = np.arange(len(I2C_CASES))
    tot = [s + 1.44 for _, s, _, _ in I2C_CASES]
    a2.barh(y, [s for _, s, _, _ in I2C_CASES], color=[c for *_, c in I2C_CASES], height=0.62)
    a2.barh(y, [1.44] * len(y), left=[s for _, s, _, _ in I2C_CASES], color="#c9ccd3", height=0.62)
    for yy, t in zip(y, tot):
        a2.text(t + 0.05, yy, "%.2f mA" % t, va="center", fontsize=7.4, fontweight="bold" if t > 3 else "normal", color=HLIM if t > 3 else HINK)
    a2.axvline(3.0, color=HLIM, lw=1)
    a2.text(3.05, -0.62, "3 mA limit", color=HLIM, fontsize=7.4, ha="left", va="center", fontweight="bold")
    a2.set_yticks(y)
    a2.set_yticklabels(["%.3f kΩ" % (rp / 1000) for rp, *_ in I2C_CASES])
    a2.set_ylim(4.75, -1.0)
    a2.set_xlim(0, 4.1)
    a2.grid(axis="y", visible=False)
    a2.set_xlabel("LCD-line sink at 0.4 V (mA)")
    a2.set_title("colour = 3.3 V side, grey = 5 V side", fontsize=8.0)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


POWER_SCEN = [("normal, LM2596 #2 spare", 360), ("worst, LM2596 #2 spare", 426), ("servo idle (LM2596 #2)", 442),
              ("servo moving (LM2596 #2)", 591), ("servo stalled (LM2596 #2)", 816)]


def ch_power(w, h, name="power_12v.png"):
    fig, ax = fig_mm(w, h)
    y = np.arange(len(POWER_SCEN))
    v = [x[1] for x in POWER_SCEN]
    ax.barh(y, v, color=[C1 if x <= 750 else C8 for x in v], height=0.6)
    for yy, x in zip(y, v):
        ax.text(x + 12, yy, "%d mA" % x, va="center", fontsize=7.6, fontweight="bold" if x > 750 else "normal", color=HLIM if x > 750 else HINK)
    ax.axvline(750, color=HGREY, lw=1, ls="--")
    ax.axvline(1000, color=HLIM, lw=1.2)
    ax.text(745, 4.75, "75 % of F1", color=HGREY, fontsize=7.4, ha="right")
    ax.text(995, 4.75, "1 A fuse", color=HLIM, fontsize=7.4, ha="right", fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels([x[0] for x in POWER_SCEN])
    ax.invert_yaxis()
    ax.set_xlim(0, 1060)
    ax.set_ylim(4.95, -0.6)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("12 V current through F1 (mA)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


INRUSH = [("1  F, 220 µF", 0.063), ("2  F, 680 µF", 0.140), ("3  F, 2 x 680 µF", 0.277), ("4  F, bounding", 0.552), ("5  T, 2 x 680 µF", 0.304),
          ("6  T, bounding", 0.680), ("7  F, 1 µH cord", 0.140), ("8  worst steady state", 0.187)]


def ch_inrush(w, h, name="inrush_i2t.png"):
    fig, ax = fig_mm(w, h)
    y = np.arange(len(INRUSH))
    pct = [100 * v / (6.73 if lab.split()[1] == "T," else 1.045) for lab, v in INRUSH]
    ax.barh(y, pct, color=[C2 if lab.split()[1] == "T," else C1 for lab, _ in INRUSH], height=0.6)
    for yy, p, (lab, v) in zip(y, pct, INRUSH):
        ax.text(p + 1, yy, "%.3f A²s = %.0f %%" % (v, p), va="center", fontsize=7.3)
    ax.axvline(38, color=HLIM, lw=1, ls="--")
    ax.text(38.5, -0.75, "38 %: 1,000 switch-ons", color=HLIM, fontsize=7.3)
    ax.set_yticks(y)
    ax.set_yticklabels([lab for lab, _ in INRUSH])
    ax.invert_yaxis()
    ax.set_xlim(0, 95)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("switch-on I²t (10 ms), % of melting I²t (F 1.045, T 6.73 A²s)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


NTC_TABLE = [(-20, 3.014, 105.4), (-10, 2.816, 58.2), (0, 2.543, 33.6), (10, 2.206, 20.2), (20, 1.836, 12.5), (25, 1.650, 10.0), (30, 1.470, 8.04),
             (40, 1.143, 5.30), (50, 0.871, 3.59), (60, 0.657, 2.49), (70, 0.494, 1.76), (80, 0.372, 1.27)]


def ch_drag_steps(w, h, name="wokwi_drag_steps.png"):
    p = cached("06_Simulations/3_Wokwi_firmware/drag_steps/replay_20261031_131753.csv")
    rows = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if not ln or ln.startswith("#") or ln.startswith("pc_time"):
            continue
        f = ln.split(",")
        try:
            t = float(f[2]) / 1000.0
            duty = float(f[3])
            force = float(f[7]) if f[7] not in ("NA", "") else np.nan
        except (ValueError, IndexError):
            continue
        rows.append((t, duty, force))
    a = np.array(rows)
    red = [ln.split(",") for ln in cached("06_Simulations/3_Wokwi_firmware/drag_steps/drag_steps_reduced.csv").read_text().splitlines()[1:]]
    fig, ax = fig_mm(w, h)
    ok = np.isfinite(a[:, 2])
    ax.plot(a[ok, 0], a[ok, 2] * 1000, color=C1, lw=0.8)
    exp = {58.2: (1.403, "58.15"), 76.7: (2.192, "76.65"), 100.0: (3.448, "100")}   # TEST_MATRIX_RESULTS.md 17a-c
    for r in red:
        t0, t1, d, delta = float(r[2]), float(r[3]), float(r[4]), float(r[18])
        e, dn = exp[round(d, 1)]
        ax.plot([t0, t1], [delta * 1000] * 2, color=C2, lw=2.8)
        ax.text((t0 + t1) / 2, delta * 1000 + 0.5, "%.3f mN\n(expected %.3f)" % (delta * 1000, e), ha="center", fontsize=7.3, color=HINK)
        ax.text((t0 + t1) / 2, -0.62, "duty %s %%" % dn, ha="center", fontsize=7.3, color=HGREY)
    ax.text(2, 4.6, "blue = force column of the CSV (10 Hz rows); orange = off/on/off bracket result", fontsize=7.3, color=HGREY)
    ax.set_ylim(-0.9, 5.0)
    ax.set_xlim(0, a[:, 0].max() + 1)
    ax.set_xlabel("simulated time (s)")
    ax.set_ylabel("force on the mock load cell (mN)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_cfd_op(w, h, name="cfd_operating_point.png"):
    """fan curve vs the CFD operating points and the CFD system curve (a Q + b Q² through its two points), as CFD fig07."""
    Qf, pf, cfm, mm = _CURVES
    fig, ax = fig_mm(w, h)
    ax.plot(Qf / CFM, pf, color=C1, lw=2.2, label="fan 3000 rpm (100 % PWM)")
    s = 2440 / 3000
    ax.plot(Qf * s / CFM, pf * s * s, "--", color=C1, lw=1.4, label="fan 2440 rpm (77.8 %): CFD speed for 5 m/s")
    q = np.linspace(8, 78, 80)
    for g, mk, col in (("2.0", "s", C4), ("1.4", "^", C2), ("1.0", "D", C7)):
        a, b = CFD["cases"]["dx%s_cube_q5" % g], CFD["cases"]["dx%s_cube_fan100" % g]
        Q1, p1, Q2, p2 = a["Q_cfm"], a["fan_static_required_Pa"], b["Q_cfm"], b["fan_static_required_Pa"]
        A = np.array([[Q1, Q1 ** 2], [Q2, Q2 ** 2]])
        ca, cb = np.linalg.solve(A, [p1, p2])
        ax.plot(q, ca * q + cb * q * q, "-.", color=col, lw=1.1 if g != "1.0" else 1.6)
        ax.plot([Q1, Q2], [p1, p2], mk, ms=6, color=col, mec="white", mew=0.8, label="CFD %s mm: %.2f m/s at 100 %%, %.1f Pa at 5 m/s"
                % (g, CFD["predictions"]["dx" + g]["v_test_mean_100pct_mps"], CFD["predictions"]["dx" + g]["loss_at_5mps_Pa"]))
    ax.axvline(PD["flow"]["Q_cfm"], color=HGREY, lw=0.9, ls=":")
    ax.text(PD["flow"]["Q_cfm"] - 1, 2, "5 m/s flow", color=HGREY, fontsize=7.2, ha="right")
    ax.set_xlim(0, 82)
    ax.set_ylim(0, 72)
    ax.set_xlabel("air flow (cfm)")
    ax.set_ylabel("fan static pressure / system loss (Pa)")
    ax.legend(loc="upper right", fontsize=7.0)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_drag_duty(w, h, name="drag_vs_duty.png"):
    fig, ax = fig_mm(w, h)
    duty = [s["duty_pct"] for s in MC["steps"]]
    for key, lab, col in (("cube 12", "12 mm cube", C1), ("sting alone", "sting alone (34 mm)", HGREY), ("sphere 13.54", "Ø13.54 mm sphere", C2)):
        v = [s[key]["F_N"] * 1000 for s in MC["steps"]]
        ax.plot(duty, v, "o-", ms=3.2, color=col, lw=1.8)
        lab_end(ax, 100, v[-1], lab, col, dx=5, size=7.4)
    ax.axvline(58, color=HGREY, lw=0.8, ls=":")
    ax.text(57, 3.2, "4 m/s ≈ 58 %", ha="right", fontsize=7.2, color=HGREY)
    ax.set_xlim(0, 135)
    ax.set_xticks(range(0, 101, 10))
    ax.set_xlabel("fan duty (%)")
    ax.set_ylabel("drag force (mN)")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_adc(w, h, name="wokwi_adc.png"):
    """Wokwi ADC transfer (TEST_MATRIX_RESULTS.md 'Wokwi ADC transfer' and cases 16a-d)."""
    fig, ax = fig_mm(w, h)
    x = np.linspace(0, 2300, 10)
    ax.plot([0, 3300], [0, 3300], ":", color=HGREY, lw=1.1, label="ideal ADC (reading = V)")
    ax.plot(x, 1.04425 * x + 141.92, color=C1, lw=2, label="Wokwi fit: 1.04425 V + 141.92 mV")
    ax.plot([2541.9, 2581, 3300], [2733, 2760, 3171], "s", color=C1, ms=5, label="measured above the knee")
    for (vi, rd, lab) in ((1143.3, 1335.9, "40 °C"), (1686.8, 1903.3, "24 °C"), (2543.5, 2734.1, "0 °C"), (3219.9, 3130, "open")):
        ax.plot([vi], [rd], "o", color=C2, ms=6, zorder=5)
        ax.annotate(lab, (vi, rd), xytext=(-8, 8), textcoords="offset points", ha="right", fontsize=7.4, color=C2, fontweight="bold")
    ax.set_xlim(0, 3500)
    ax.set_ylim(0, 3500)
    ax.set_xlabel("divider voltage V_ideal (mV)")
    ax.set_ylabel("firmware reading (mV)")
    ax.legend(loc="lower right", fontsize=7.0)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


HOST = [("58.15 %", 9.84, 9.92), ("76.65 %", 15.50, 15.50), ("100 %", 24.32, 24.35), ("10 %", 1.21, 1.26)]   # bmp280_dp_host_check.txt


def ch_host(w, h, name="wokwi_host_dp.png"):
    fig, ax = fig_mm(w, h)
    xx = np.arange(len(HOST))
    ax.bar(xx - 0.2, [e for _, _, e in HOST], 0.38, color=HGREY, label="expected dp")
    ax.bar(xx + 0.2, [v for _, v, _ in HOST], 0.38, color=C2, label="host check dp")
    for i, (_, v, e) in enumerate(HOST):
        ax.text(i + 0.2, v + 0.4, "%.2f" % v, ha="center", fontsize=7.2)
    ax.set_xticks(xx)
    ax.set_xticklabels([d for d, _, _ in HOST])
    ax.set_xlabel("fan duty")
    ax.set_ylabel("dp (Pa)")
    ax.set_ylim(0, 28)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=7.2)
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


def ch_fan_plate(w, h, name="diffuser_fan_plate.png"):
    """diffuser side profile and the fan face (98.99 mm square exit vs Ø117 mm bore, Ø42 mm hub); all from paper_design / R3.2 checks."""
    from matplotlib.patches import Circle, Rectangle as Rect
    fig, (a1, a2) = fig_mm(w, h, ncols=2, gridspec_kw=dict(width_ratios=[1.45, 1]))
    L, b = PD["diffuser"]["L_mm"], PD["diffuser"]["h_out_mm"]
    for ax in (a1, a2):
        ax.set_aspect("equal")
        ax.axis("off")
    a1.plot([0, L], [35, b / 2], color=HNAVY, lw=2)
    a1.plot([0, L], [-35, -b / 2], color=HNAVY, lw=2)
    a1.plot([0, 0], [-35, 35], color=HGREY, lw=1, ls="--")
    a1.plot([L, L], [-b / 2, b / 2], color=HGREY, lw=1, ls="--")
    a1.annotate("", (0, -48), (L, -48), arrowprops=dict(arrowstyle="<->", lw=0.8))
    a1.text(L / 2, -56, "L = %.1f mm" % L, ha="center", fontsize=7.8)
    a1.text(-4, 0, "70 mm", ha="right", va="center", fontsize=7.8)
    a1.text(L + 4, 0, "%.1f mm" % b, ha="left", va="center", fontsize=7.8)
    a1.plot([0, L], [35, 35], ":", color=HGREY, lw=0.8)
    a1.text(L * 0.35, 26, "θ = 5° half angle", fontsize=7.8, color=HLIM, fontweight="bold")
    a1.text(L / 2, 60, "diffuser, side view (AR = 2)", ha="center", fontsize=8.2, fontweight="bold")
    a1.set_xlim(-30, L + 40)
    a1.set_ylim(-62, 66)
    sq = Rect((-b / 2, -b / 2), b, b, fc=C3, alpha=0.35, ec="none")
    a2.add_patch(sq)
    circ = Circle((0, 0), 58.5, fc="none", ec=C1, lw=1.8)
    a2.add_patch(circ)
    sq.set_clip_path(circ)
    a2.add_patch(Rect((-b / 2, -b / 2), b, b, fc="none", ec=HNAVY, lw=1.5))
    a2.add_patch(Circle((0, 0), 21, fc="#d9dde3", ec=HGREY, lw=1))
    for sx in (-52.5, 52.5):
        for sy in (-52.5, 52.5):
            a2.add_patch(Circle((sx, sy), 2.15, fc="white", ec=HINK, lw=0.8))
    a2.text(0, 0, "hub\nØ42", ha="center", va="center", fontsize=7.0)
    a2.text(0, -70, "Ø117 mm bore (blue), 99 mm square exit;\nshaded overlap %.0f mm²; 4 x Ø4.3 mm on 105 mm" % F["velocities_at_need"]["A_plate_overlap_mm2"],
            ha="center", va="top", fontsize=7.4)
    a2.text(0, 66, "fan face (M25 plate)", ha="center", fontsize=8.2, fontweight="bold")
    a2.set_xlim(-66, 66)
    a2.set_ylim(-92, 74)
    fig.tight_layout(pad=0.3)
    return save_fig(fig, name)


def ch_block(w, h, name="electronics_block.png"):
    """electronics in one picture (ELECTRICAL_NOTES.md architecture); red = 12 V, orange = 5 V, blue = 3.3 V logic."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = fig_mm(w, h)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 60)
    ax.axis("off")
    red, org, blu = "#c62828", "#d9730d", "#1f5fbf"

    def bx(x, y, bw, bh, t, ec=HINK, fc="white", fs=8.6, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0.3,rounding_size=0.8", fc=fc, ec=ec, lw=1.1))
        ax.text(x + bw / 2, y + bh / 2, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", color=HINK)

    def ar(a, b, col, t=None, dx=0.0, dy=0.9, ha="center"):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=1.3, color=col, shrinkA=0, shrinkB=0))
        if t:
            ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2 + dy, t, ha=ha, va="bottom", fontsize=7.8, color=col, fontweight="bold")

    bx(0.5, 47, 17, 10, "12 V 2 A\nadapter")
    bx(23, 47, 21, 10, "jack, F1 1 A fuse,\nD1 1N5822, SW1")
    bx(51, 47, 17, 10, "INA219\nfan V, I, P")
    bx(76, 47, 21, 10, "fan P12 Pro\n(PWM + tach)")
    bx(51, 31, 17, 10, "LM2596\n12 V → 5.00 V")
    ar((17.5, 52), (23, 52), red)
    ar((44, 52), (51, 52), red, "12V_SW", dy=5.6)
    ar((68, 52), (76, 52), red, "12V_FAN", dy=5.6)
    ar((38, 47), (53, 41), red)
    bx(99, 14, 20.5, 27, "ESP32\nDevKit V1\n\nUSB power +\nserial to\nthe laptop", ec=blu, fc="#eef3fb", bold=True)
    bx(76, 31, 17, 10, "Q1 2N2222\nPWM driver")
    ar((99, 36), (93, 36), blu, "GPIO25", dx=-1.0, dy=-4.2)
    ar((84.5, 41), (84.5, 47), HINK, "pin 4", dx=1.2, dy=-0.6, ha="left")
    ar((95, 49), (106, 41), HINK, "tach → GPIO27", dx=3.5, dy=0.6, ha="left")
    bx(51, 15, 17, 10, "BSS138\nlevel shifter")
    ar((59.5, 31), (59.5, 25), org, "5V_AUX", dx=1.2, dy=-0.6, ha="left")
    bx(23, 15, 21, 10, "LCD 16x2 I2C\n(5 V)")
    bx(23, 1.5, 21, 10, "HX711 + 1 kg\nload cell (5 V)")
    ar((51, 20), (44, 20), org)
    ar((51, 17.5), (44, 7), org)
    ar((68, 20), (99, 22), blu, "I2C + DT / SCK at 3.3 V", dy=0.6)
    bx(70, 1.5, 25, 11, "BMP280 U5 0x76 (pod)\nBMP280 U10 0x77 (box)\nMPU6050, INA219 (I2C)", fs=7.8)
    ar((95, 7), (99, 15), blu)
    bx(0.5, 15, 17, 10, "knob 10 kΩ\n→ GPIO34")
    bx(0.5, 1.5, 17, 10, "NTC ambient\n→ GPIO35\nheated (HOLD)\n→ GPIO32", fs=7.4)
    ax.text(0.5, 27.3, "analog inputs → ESP32 ADC1", fontsize=7.8, color=HGREY)
    fig.tight_layout(pad=0.2)
    return save_fig(fig, name)


STACKS = [("inlet / J1 (mesh in the stack)", 9.7, 12, "M3 x 12"), ("J2 / J3 / J4", 9.4, 12, "M3 x 12"), ("fan on M25 (no guard)", 34.0, 35, "M4 x 35"),
          ("P03 flange to base M02", 11.4, 12, "M3 x 12"), ("P13 plate to base M02", 10.4, 12, "M3 x 12")]   # Design_Checks.md stack-ups


def ch_stacks(w, h, name="fastener_stacks.png"):
    fig, ax = fig_mm(w, h)
    y = np.arange(len(STACKS))
    ax.barh(y, [s for _, s, _, _ in STACKS], color=C1, height=0.55, label="stack under the head (mm)")
    for yy, (lab, s, L, sc) in zip(y, STACKS):
        ax.plot([L, L], [yy - 0.38, yy + 0.38], color=HLIM, lw=2)
        ax.text(L + 0.6, yy, "%s: %.1f mm out" % (sc, L - s), va="center", fontsize=7.6)
    ax.set_yticks(y)
    ax.set_yticklabels([lab for lab, *_ in STACKS])
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlim(5, 120)
    ax.set_xticks([5, 10, 20, 35, 50])
    ax.set_xticklabels(["5", "10", "20", "35", "50"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("length (mm, log scale); red tick = screw length")
    fig.tight_layout(pad=0.4)
    return save_fig(fig, name)


# ============================================================================================ equations (mathtext)
def eq_png(tex, size=13.0, color=HNAVY):
    key = hashlib.md5(("%s|%s|%s" % (tex, size, color)).encode()).hexdigest()[:14]
    p = EQD / ("eq_%s.png" % key)
    if not p.exists():
        fig = plt.figure(figsize=(0.2, 0.2))
        fig.text(0, 0, tex, fontsize=size, color=color)
        fig.savefig(p, dpi=400, bbox_inches="tight", pad_inches=0.03, transparent=True)
        plt.close(fig)
    return p


def eq(c, tex, x, y_top, size=13.0, color=HNAVY, max_w=None):
    """draw an equation image at its natural size (top-left at x, y_top); returns (width, y below)."""
    p = eq_png(tex, size, color)
    im = Image.open(p)
    w, h = im.width / 400 * 72, im.height / 400 * 72
    if max_w and w > max_w:
        h *= max_w / w
        w = max_w
    from reportlab.lib.utils import ImageReader
    c.drawImage(ImageReader(im), x, y_top - h, w, h, mask="auto")
    track(c, y_top - h)
    return w, y_top - h


# ============================================================================================ page helpers
LOW = {}


def track(c, y):
    n = c.getPageNumber()
    LOW[n] = min(LOW.get(n, 1e9), y)


def overflow_report(label):
    bad = {k: round(v / MM, 1) for k, v in LOW.items() if v < 14.5 * MM}
    print(label, "lowest content per page (mm):", {k: round(v / MM, 1) for k, v in sorted(LOW.items())})
    if bad:
        print("  WARNING content below 14.5 mm on pages", bad)
    LOW.clear()


TOP = PH - 28 * MM            # first baseline area under the header band
BOT = 17 * MM                 # keep content above this (source line + footer below)
X0, X1 = 12 * MM, PW - 12 * MM
CW = X1 - X0

CHIP = {"new": (GREEN, "RE-RUN FOR R3.2"), "r31": (ORANGE_D, "R3.1 RUN - STILL VALID"), "r3": (ORANGE_D, "R3 RUN - AIR PATH UNCHANGED"),
        "hand": (Color(0.12, 0.37, 0.75), "HAND CALCULATION"), "notrun": (RED, "NOT RUN - EXPECTED ONLY"),
        "model": (Color(0.16, 0.42, 0.78), "MODEL PREDICTION"),
        "check": (Color(0.35, 0.25, 0.55), "INDEPENDENT CHECK"), "data": (Color(0.3, 0.3, 0.36), "FROM THE SPEC")}


def chip(c, kind, text=None):
    """evidence chip inside the header band, right-aligned."""
    col, t = CHIP[kind]
    t = text or t
    size = 9
    w = c.stringWidth(t, "Black", size) + 12
    x = PW - 12 * MM - w
    y = PH - 13.5 * MM
    c.setFillColor(WHITE)
    c.roundRect(x - 1.2, y - 2.7, w + 2.4, size + 7.4, 4, fill=1, stroke=0)
    c.setFillColor(col)
    c.roundRect(x, y - 1.5, w, size + 5, 3.5, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Black", size)
    c.drawString(x + 6, y + 1.6, t)


def src(c, text):
    """'Source:' line just above the footer."""
    c.setFont("Body", 7.2)
    c.setFillColor(GREY)
    lines = wrap(c, "Source: " + text, "Body", 7.2, CW)
    y = 11.6 * MM + (len(lines) - 1) * 8.4
    for ln in lines[:2]:
        c.drawString(X0, y, ln)
        y -= 8.4


def para(c, text, x, y, w, size=9.2, font="Body", color=INK, lead=1.3):
    y2 = ds.para(c, text, x, y, w, font=font, size=size, color=color, lead=lead)
    track(c, y2)
    return y2


def bul(c, items, x, y, w, size=9.2, gap=3.2, color=INK):
    y2 = ds.bullets(c, items, x, y, w, size=size, gap=gap, color=color)
    track(c, y2)
    return y2


def head(c, text, x, y, size=10.5, color=ORANGE_D):
    return ds.heading(c, text, x, y, color=color, size=size)


def img(c, path, x, y, w, h, anchor="c"):
    """path or PIL image, fitted and centred in the box (a .jpg path is embedded as JPEG)."""
    if not isinstance(path, Image.Image) and str(path).lower().endswith(".jpg"):
        iw, ih = Image.open(str(path)).size
        s = min(w / iw, h / ih)
        dw, dh = iw * s, ih * s
        dx = x + (w - dw) / 2 if anchor == "c" else x
        c.drawImage(str(path), dx, y + (h - dh) / 2, dw, dh)
        track(c, y)
        return dx, y + (h - dh) / 2, dw, dh
    r = ds.img(c, path if isinstance(path, Image.Image) else str(path), x, y, w, h, anchor)
    track(c, y)
    return r


def img_top(c, path, x, y_top, w, h, align="l"):
    """image (path or PIL) fitted in w x h, placed against the TOP of the box (left or centre aligned); returns the y below it."""
    from reportlab.lib.utils import ImageReader
    im = path if isinstance(path, Image.Image) else Image.open(str(path))
    s = min(w / im.width, h / im.height)
    dw, dh = im.width * s, im.height * s
    dx = x if align == "l" else x + (w - dw) / 2
    c.drawImage(ImageReader(im), dx, y_top - dh, dw, dh, mask="auto")
    track(c, y_top - dh)
    return y_top - dh


GOOD = ("PASS", "pass", "CLOSED", "OK", "yes", "Yes", "fixed", "clear", "negligible", "done", "PASS (model)")
WARNW = ("FLAG", "HOLD", "OPEN", "PARTLY", "to", "NOT", "marginal", "edge", "check", "measure", "calibrate", "do", "watch", "weak", "short", "firmware")
BADW = ("FAIL", "fail", "NO")


def _style(t, font, col):
    w = t.split(" ")[0].strip(",;:()")
    if t.startswith("no blocker"):
        return "Bold", GREEN
    if w in ("PASS", "pass", "CLOSED", "OK", "yes", "Yes", "fixed", "clear", "negligible", "done", "PREDICTED"):
        return "Bold", GREEN
    if w in ("FAIL", "fail", "NO", "no"):
        return "Bold", RED
    if w in ("FLAG", "HOLD", "OPEN", "PARTLY", "marginal", "edge", "N/A", "INFO", "NOT", "watch"):
        return "Bold", ORANGE_D
    if t.startswith("to re-run") or t.startswith("not run"):
        return "Bold", ORANGE_D
    return font, col


def tbl(c, rows, x, y_top, widths, size=8.2, lead=1.2, head=True, zebra=True, hl=(), bold0=False, color_words=True, pad=3, draw=True,
        aligns=None, vcols=None):
    """table: navy header, zebra rows, verdict words coloured (PASS green, FAIL red, FLAG/HOLD/OPEN orange) in the verdict columns
    vcols (default: the last column). '**text**' = bold cell. hl = row indexes on a pale-orange band. aligns: per column 'l' / 'r' / 'c'."""
    widths = [wd * MM if wd < 400 else wd for wd in widths]
    if vcols is None:
        vcols = (len(rows[0]) - 1,)
    y = y_top
    for i, r in enumerate(rows):
        hdr = head and i == 0
        cells = []
        for k, t in enumerate(r):
            t = "" if t is None else str(t)
            font = "Bold" if (hdr or (bold0 and k == 0)) else "Body"
            col = WHITE if hdr else INK
            if t.startswith("**") and t.endswith("**") and len(t) > 4:
                t, font = t[2:-2], "Bold"
            if not hdr and color_words and k in vcols:
                font, col = _style(t, font, col)
            cells.append((wrap(c, t, font, size, widths[k] - 2 * pad), font, col))
        hgt = max(len(cl[0]) for cl in cells) * size * lead + 4.2
        if draw:
            if hdr:
                c.setFillColor(NAVY)
                c.rect(x, y - hgt, sum(widths), hgt, fill=1, stroke=0)
            elif i in hl:
                c.setFillColor(PALE)
                c.rect(x, y - hgt, sum(widths), hgt, fill=1, stroke=0)
            elif zebra and i % 2 == 0:
                c.setFillColor(Color(0.955, 0.955, 0.965))
                c.rect(x, y - hgt, sum(widths), hgt, fill=1, stroke=0)
            xx = x
            for k, (lines, font, col) in enumerate(cells):
                c.setFillColor(col)
                c.setFont(font, size)
                yy = y - size - 1.6
                al = (aligns[k] if aligns else "l")
                for ln in lines:
                    if al == "r":
                        c.drawRightString(xx + widths[k] - pad, yy, ln)
                    elif al == "c":
                        c.drawCentredString(xx + widths[k] / 2, yy, ln)
                    else:
                        c.drawString(xx + pad, yy, ln)
                    yy -= size * lead
                xx += widths[k]
        y -= hgt
    if draw:
        c.setStrokeColor(LINE)
        c.setLineWidth(0.6)
        c.line(x, y, x + sum(widths), y)
        track(c, y)
    return y


def box_text(c, x, y_top, w, items, title=None, fill=PALE_B, size=9.0, title_color=NAVY, bullets_=True, pad=7):
    """pale box with an optional title and bullets; height from the content. Returns y below."""
    tmp_y = y_top - pad - (size + 6 if title else 0)
    hgt = pad
    if title:
        hgt += size + 6
    for t in items:
        n = len(wrap(c, t, "Body", size, w - 2 * pad - (9 if bullets_ else 0)))
        hgt += n * size * 1.3 + 3
    hgt += pad - 3
    ds.box(c, x, y_top - hgt, w, hgt, fill)
    yy = y_top - pad - size + 1
    if title:
        c.setFillColor(title_color)
        c.setFont("Black", size + 0.6)
        c.drawString(x + pad, yy, title)
        yy -= size + 6
    for t in items:
        if bullets_:
            yy = ds.para(c, t, x + pad, yy, w - 2 * pad, size=size, bullet="-") - 3
        else:
            yy = ds.para(c, t, x + pad, yy, w - 2 * pad, size=size) - 3
    track(c, y_top - hgt)
    return y_top - hgt - 4


def tile(c, x, y_top, w, h, value, label, color=NAVY, fill=PALE_B, vsize=20, lsize=8.4):
    ds.box(c, x, y_top - h, w, h, fill)
    c.setFillColor(color)
    fs = vsize
    while c.stringWidth(value, "Black", fs) > w - 10 and fs > 10:
        fs -= 1
    c.setFont("Black", fs)
    vb = y_top - 5 - fs * 0.80
    c.drawString(x + 6, vb, value)
    ds.para(c, label, x + 6, vb - 5 - lsize * 0.95, w - 12, size=lsize, color=INK, lead=1.22)


def big_answer(c, x, y_top, w, text, color=GREEN, size=15):
    c.setFillColor(color)
    c.setFont("Black", size)
    for ln in wrap(c, text, "Black", size, w):
        c.drawString(x, y_top - size, ln)
        y_top -= size * 1.18
    return y_top - 6


# ============================================================================================ vector pages (pymupdf, after reportlab)
VEC = []


def vector(c, path, page_no, x, y, w, h, clip=None):
    """reserve a box; after saving, the source PDF page (or clip, in PDF points, top-left origin) is placed there as vectors."""
    VEC.append((c.getPageNumber(), Path(path), page_no, (x, y, w, h), clip))
    track(c, y)


def apply_vectors(pdf):
    if not VEC:
        return
    import fitz
    doc = fitz.open(str(pdf))
    for pg, path, page_no, (x, y, w, h), clip in VEC:
        src_doc = fitz.open(str(path))
        r = src_doc[page_no].rect if clip is None else fitz.Rect(*clip)
        s = min(w / r.width, h / r.height)
        dw, dh = r.width * s, r.height * s
        x0 = x + (w - dw) / 2
        top = PH - (y + h) + (h - dh) / 2
        doc[pg - 1].show_pdf_page(fitz.Rect(x0, top, x0 + dw, top + dh), src_doc, page_no, clip=r)
        src_doc.close()
    tmp = Path(str(pdf) + ".tmp.pdf")
    doc.save(str(tmp), garbage=3, deflate=True)
    doc.close()
    tmp.replace(pdf)
    VEC.clear()


def render_check(pdf, prefix, dpi=80):
    import fitz
    d = fitz.open(str(pdf))
    out = []
    for i, p in enumerate(d):
        f = IMG / "check" / ("%s_%02d.png" % (prefix, i + 1))
        p.get_pixmap(dpi=dpi).save(str(f))
        out.append(f)
    d.close()
    return out


# ============================================================================================ 3-D renders (renderer in manual/)
def manual_img(name):
    """a ready render of the LEGO manual (build/manual_img), cached in report_img/src."""
    return cached("99_Source_Files/build/manual_img/%s.png" % name)


def big_flow(a, p3, length_px, size, label="AIR IN"):
    """flow arrow with a label big enough to print at >= 7 pt."""
    from annot import FLOWC, WHITE as AW
    s = a.s
    e = np.array(a.P(p3))
    t = a.cam.dir2d((1, 0, 0))
    st = e - t * length_px * s
    a.arrow2(st, e, FLOWC, width=14, head=34)
    n = np.array([-t[1], t[0]])
    if n[1] > 0:
        n = -n
    a._text_box(tuple((st + e) / 2 + n * (size + 14) * s), label, size=size, fg=AW, bg=FLOWC, border=FLOWC, pad=4)


def render_map(force=False):
    """finished tunnel with the sections named (labels sized for a 190 mm wide print); same view as the manual's map_sections."""
    p = IMG / "map_sections_big.png"
    if p.exists() and not force:
        return p
    import step_images as si
    from annot import Ann
    from raster import finish, render
    o = si.O(si.EVERYTHING)
    fp = np.array([[-110, -125, 0], [680, 135, 0], [-110, 135, 240], [680, -125, 240], [680, 135, 240], [-110, -125, 240]])
    im, cam = render(o, view=(-0.55, -1.0, 0.6), size=(1500, 900), fit_pts=fp, margin=0.07)
    a = Ann(im, cam)
    L = 23
    a.dim((-20, -110, 0), (670, -110, 0), "690 mm", off3=(0, -40, 0), size=L)
    a.dim((670, -110, 0), (670, 130, 0), "240 mm", off3=(30, 0, 0), size=L)
    xd, yd, dc = -55.0, 88.0, (30, 30, 35, 255)
    a.line((-22, yd, 0), (xd - 4, yd, 0), color=dc, width=1.3)
    a.line((-5, yd, 208), (xd - 4, yd, 208), color=dc, width=1.3)
    a.dim((xd, yd, 0), (xd, yd, 208), "208 mm\n+ 6 mm feet", ext=False, size=L)
    big_flow(a, (-25, -40, 62), 110, L)
    a.label((-3, -40, 190), "INLET +\nSCREEN", (-90, -150), "blue", L)
    a.label((38, -73, 160), "SETTLING CHAMBER\n140 x 140 mm", (30, -215), "blue", L)
    a.label((160, -55, 150), "CONTRACTION\n140 → 70 mm", (140, -125), "blue", L)
    a.label((si.XM, -38, 150), "TEST SECTION\n70 x 70 mm", (60, -215), "blue", L)
    a.label((478, -45, 150), "DIFFUSER\n70 → 99 mm", (60, -150), "blue", L)
    a.label((580, -60, 170), "FAN", (70, -90), "blue", L)
    a.label((320, -84, 50), "FORCE BALANCE BOX", (-170, 110), "blue", L)
    fin = si.trim(finish(im))
    fin.save(p)
    return p


def render_sensors(force=False):
    """the tunnel see-through, every sensor in colour with what it gives (rendered from tunnel_spec.json)."""
    p = IMG / "sensors_3d.png"
    if p.exists() and not force:
        return p
    import step_images as si
    from annot import Ann
    from raster import finish, render
    S = si.S
    sensors = ["R03 Load cell", "P08 Sting clamp", "M24 Sting", "P04 Model A cube (installed)", "R04 HX711 module", "P10 BMP280 tap pod",
               "R14 BMP280 module", "R14 BMP280 #2 (U10, 0x77) in the balance box", "R17 NTC probe", "R18 NTC probe", "R15 MPU6050 GY-521",
               "R01 Fan P12 Pro"]
    rest = [n for n in dict.fromkeys(si.EVERYTHING) if n not in sensors and n in S.inst]
    lo, hi = S.bbox(si.STRUCT)
    fp = np.array([[lo[0], lo[1], lo[2]], [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]], [hi[0], lo[1], lo[2]], [lo[0], lo[1], hi[2]],
                   [hi[0], hi[1], lo[2]]])
    objs = si.X(rest) + S.objs([n for n in sensors if n in S.inst], fit=False)
    view, size = (-0.5, -1.0, 0.62), (1500, 900)
    im, cam = render(objs, view=view, size=size, fit_pts=fp, margin=0.06)
    a = Ann(im, cam)
    c = si.centre
    cell = np.array([SM["cell"]["x_axis"], (SM["cell"]["y_free_end"] + SM["cell"]["y_fixed_end"]) / 2, SM["cell"]["z_axis"]])
    L = 22
    lab = [
        (c(["P10 BMP280 tap pod"]), "BMP280 U5\nin the P10 pod", (-10, -200), "ok"),
        (c(["R14 BMP280 #2 (U10, 0x77) in the balance box"]), "BMP280 U10\nin the balance box", (260, -150), "ok"),
        (c(["P04 Model A cube (installed)"]), "12 mm cube\non the sting", (-230, -170), "part"),
        (cell, "1 kg load cell\n+ HX711", (-240, 150), "blue"),
        (c(["R17 NTC probe"]) + np.array([0, 0, 25]), "ambient NTC", (-90, -235), "part"),
        (c(["R18 NTC probe"]) + np.array([0, 0, 25]), "heated NTC (HOLD)", (150, -235), "note"),
        (c(["R15 MPU6050 GY-521"]), "MPU6050", (40, 150), "part"),
        (c(["R01 Fan P12 Pro"]) + np.array([0, -40, 40]), "fan tach\n(rpm)", (90, -150), "part")]
    for p3, t, off, kind in lab:
        a.label(p3, t, off, kind, L)
    big_flow(a, (-60, 0, 120), 120, L)
    fin = finish(im)
    fin = si.trim(fin)
    fin.save(p)
    return p
