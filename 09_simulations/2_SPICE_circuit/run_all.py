#!/usr/bin/env python3
"""Re-run every ENR206 ngspice deck, post-process the raw files, draw the plots and write
out/results.json + out/key_numbers.txt (the numbers quoted in SPICE_results.md).

Usage:  python run_all.py [--ngspice PATH] [--ltspice PATH] [--ltspice-ref DIR] [--no-ltspice] [--no-sim]
  --ngspice      ngspice console executable. If omitted: environment variable NGSPICE_CON, then known
                 locations (~/Downloads/ENR206_tools/ngspice47/Spice64/bin/ngspice_con.exe, ./tools/ngspice,
                 C:/Spice64, C:/Program Files/Spice64, /usr/bin/ngspice ...), then PATH. Clear error if none.
  --ltspice      LTspice executable (optional, only for the decks 09/10 cross-check). If omitted: environment
                 variable LTSPICE_EXE, then %LOCALAPPDATA%/Programs/ADI/LTspice/LTspice.exe and the
                 Program Files locations. If none is found the stored LTspice 26.1.1 results are used.
  --ltspice-ref  folder with the saved LTspice results of the two original decks
                 (default: ltspice/reference next to this script; environment variable LTSPICE_REF_DIR)
  --no-ltspice   do not run LTspice even if it is installed (use the stored results only)
  --no-sim       skip the simulations and only re-process existing out/*.raw / *.log files
All paths are relative to this script, so the folder also runs from the hand-over package
(06_Simulations/2_SPICE_circuit/). Requires numpy and matplotlib.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import power_budget  # noqa: E402
from spice_tools import (DECKS, HERE, LTSPICE_DECKS, LTSPICE_REF, OUT, PLOTS, crossings,  # noqa: E402
                         find_ltspice, find_ngspice, first_after, ngspice_version, read_raw, read_results,
                         read_text_any, run_deck, run_ltspice)

LTSPICE_RUN = OUT / "ltspice"     # fresh LTspice batch runs of the two original decks land here

DECK_ORDER = [
    "01_fan_pwm_driver", "02_tach_input", "03_ntc_ambient", "04_heated_probe", "05_rc_filters",
    "06_i2c_rise", "07_bss138_level_shifter", "11_power_inrush", "09_ltspice_fan_pwm_interface_rerun",
    "10_ltspice_heated_probe_rerun",
]

# ------------------------------------------------------------------ plot style (reference palette, light)
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#ebeae6"
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "axes.edgecolor": "#b9b8b3", "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 9.5, "axes.titlesize": 10.5,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False,
    "legend.fontsize": 8.5, "lines.linewidth": 1.7, "savefig.dpi": 150, "figure.titlesize": 12,
    "figure.titleweight": "bold",
})


def hline(ax, y, text="", side="right", va="bottom", x=None, ls=(0, (4, 3)), legend=False):
    """Threshold line. Text is drawn at the line (x = axes fraction) unless legend=True."""
    ax.axhline(y, color=MUTED, lw=1.0, ls=ls, zorder=1, label=text if legend else None)
    if text and not legend:
        if x is None:
            x = 0.995 if side == "right" else 0.005
        ax.text(x, y, " " + text + " ", transform=ax.get_yaxis_transform(), ha=side, va=va, fontsize=8, color=INK2)


def vline(ax, x, text):
    ax.axvline(x, color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(x, 0.98, " " + text, transform=ax.get_xaxis_transform(), ha="left", va="top", fontsize=8, color=INK2)


def save(fig, name):
    PLOTS.mkdir(exist_ok=True)
    fig.savefig(PLOTS / name, bbox_inches="tight")
    plt.close(fig)


CHECKS: list[dict] = []


def check(deck, item, value, criterion, ok, note=""):
    status = "PASS" if ok is True else ("FAIL" if ok is False else str(ok))
    CHECKS.append({"deck": deck, "item": item, "value": value, "criterion": criterion, "status": status, "note": note})


# ================================================================== simulations
def simulate(ngspice: Path) -> dict:
    status = {}
    for name in DECK_ORDER:
        for f in OUT.glob(name + ".*"):
            f.unlink()  # our own generated outputs for this deck only
        t0 = time.time()
        p = run_deck(ngspice, DECKS / f"{name}.cir", f"{name}.log")
        log = (OUT / f"{name}.log").read_text(encoding="latin-1") if (OUT / f"{name}.log").exists() else ""
        bad = [ln for ln in log.splitlines() if re.search(r"Timestep too small|aborted|simulation\(s\) aborted|failed!", ln)]
        status[name] = {"returncode": p.returncode, "seconds": round(time.time() - t0, 2), "problems": bad}
        print(f"  {name:<40s} rc={p.returncode} {status[name]['seconds']:6.1f} s  problems={len(bad)}")
    return status


# ================================================================== deck 01
def deck01(R):
    res = read_results(OUT / "01_fan_pwm_driver.log")
    plots = read_raw(OUT / "01_fan_pwm_driver.raw")
    tr = [p for p in plots if p.name.lower().startswith("transient")]
    cases = [(rp, d) for rp in (1050, 10000) for d in (10, 50, 90)]
    vpu, per, t3 = 5.25, 40e-6, 82e-6
    out = {}
    for (rp, d), p in zip(cases, tr):
        t, vg, vf, vz = p.scale, p["v(gpio)"], p["v(fanpwm)"], p["v(fanz)"]
        tw = d / 100 * per
        tgr = first_after(crossings(t, vg, 1.65, "rise"), t3 - 1e-7)
        tgf = first_after(crossings(t, vg, 1.65, "fall"), tgr)
        vlow = res[f"fan.rp{rp}.d{d}.vlow"]
        v90, v10 = vlow + 0.9 * (vpu - vlow), vlow + 0.1 * (vpu - vlow)
        m = {}
        m["delay_on_50"] = first_after(crossings(t, vf, vpu / 2, "fall"), tgr) - tgr
        m["fall_90_10"] = first_after(crossings(t, vf, v10, "fall"), tgr) - first_after(crossings(t, vf, v90, "fall"), tgr)
        m["t_to_below_0v8"] = first_after(crossings(t, vf, 0.8, "fall"), tgr) - tgr
        m["delay_off_50"] = first_after(crossings(t, vf, vpu / 2, "rise"), tgf) - tgf
        m["rise_10_90"] = first_after(crossings(t, vf, v90, "rise"), tgf) - first_after(crossings(t, vf, v10, "rise"), tgf)
        m["t_to_90pct_high"] = first_after(crossings(t, vf, v90, "rise"), tgf) - tgf
        m["delay_off_50_zetex"] = first_after(crossings(t, vz, vpu / 2, "rise"), tgf) - tgf
        tu = np.arange(tgr, tgr + per, 1e-9)
        m["fan_high_fraction"] = float(np.mean(np.interp(tu, t, vf) > vpu / 2))
        m["fan_high_fraction_ideal"] = 1 - d / 100
        for k in ("vlow", "vhigh", "ib_on", "ic_on", "igpio_on", "vbe_on", "vlow_zetex", "ib_on_zetex"):
            m[k] = res[f"fan.rp{rp}.d{d}.{k}"]
        out[f"rp{rp}_d{d}"] = m
    for rp in (1050, 10000):
        for c in ("float", "pullup45k"):
            out[f"rp{rp}_{c}"] = {k: res[f"fan.rp{rp}.{c}.{k}"] for k in ("vfan", "vbase", "ic")}
    R["01"] = out
    # checks
    worst_vlow = max(out[f"rp1050_d{d}"]["vlow"] for d in (10, 50, 90))
    check("01", "Fan input low level V_low = Vce(sat), SPEC pull-up 5.25 V/1.05 k (5 mA)", f"{worst_vlow*1e3:.1f} mV",
          "< 0.8 V (fan spec logic low)", worst_vlow < 0.8)
    worst_t08 = max(out[k]["t_to_below_0v8"] for k in out if "_d" in k)
    worst_t90 = max(out[k]["t_to_90pct_high"] for k in out if "_d" in k)
    check("01", "Edges complete inside the shortest 4 us phase (10 % / 90 % duty)",
          f"to <0.8 V {worst_t08*1e9:.0f} ns; to 90 % high {worst_t90*1e6:.2f} us",
          "both < 4 us", worst_t08 < 4e-6 and worst_t90 < 4e-6)
    ig = max(-out[k]["igpio_on"] for k in out if "_d" in k)
    check("01", "GPIO25 source current with Q1 on", f"{ig*1e3:.2f} mA", "< 20 mA (ESP32 default drive)", ig < 20e-3)
    vf_float = min(out["rp1050_float"]["vfan"], out["rp10000_float"]["vfan"])
    check("01", "GPIO floating/reset -> fan input high (full speed)", f"{vf_float:.2f} V", "fan input high (> 2 V)", vf_float > 2)
    vf_pu = min(out["rp1050_pullup45k"]["vfan"], out["rp10000_pullup45k"]["vfan"])
    check("01", "Reset with ESP32 internal pull-up (~45 k) on GPIO25", f"fan input {vf_pu:.2f} V, Ic {out['rp10000_pullup45k']['ic']*1e6:.0f} uA",
          "fan input stays high (> 2 V)", vf_pu > 2)

    # ---------- plots
    fig, axes = plt.subplots(3, 1, figsize=(10, 8.2), sharex=True)
    for ax, d in zip(axes, (10, 50, 90)):
        ps = tr[cases.index((1050, d))]
        pw = tr[cases.index((10000, d))]
        x = (ps.scale - 42e-6) * 1e6
        ax.plot(x, ps["v(gpio)"], color=C[0], label="GPIO25 (Q1 base drive, before R1)")
        ax.plot(x, ps["v(fanpwm)"], color=C[1], label="Fan PWM pin 4, SPEC pull-up 5.25 V / 1.05 k")
        ax.plot((pw.scale - 42e-6) * 1e6, pw["v(fanpwm)"], color=C[2], ls=(0, (5, 2)), label="Fan PWM pin 4, WEAK pull-up 5.25 V / 10 k")
        hline(ax, 0.8, "fan logic-low limit 0.8 V", x=0.6, side="left")
        ax.set_ylim(-0.3, 5.9)
        ax.set_ylabel("Voltage (V)")
        ax.set_title(f"GPIO duty {d} %  ->  fan input high {100-d} % of the period", fontsize=10)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.955))
    axes[-1].set_xlabel("Time (us), two 25 kHz periods after a 2 us lead-in")
    fig.suptitle("Fan PWM driver: GPIO25 high pulls the fan PWM input low (inverted), Q2N2222A model")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "01_fan_pwm_waveforms.png")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    for ax, edge, span in ((a1, "rise", (-0.1, 0.6)), (a2, "fall", (-0.2, 4.5))):
        for idx, col, lab in ((cases.index((1050, 50)), C[1], "SPEC 1.05 k"), (cases.index((10000, 50)), C[2], "WEAK 10 k")):
            p = tr[idx]
            t = p.scale
            te = first_after(crossings(t, p["v(gpio)"], 1.65, edge), 81.9e-6)
            x = (t - te) * 1e6
            sel = (x > span[0]) & (x < span[1])
            ax.plot(x[sel], p["v(fanpwm)"][sel], color=col, label=f"Fan pin 4, {lab}, National model")
            ax.plot(x[sel], p["v(fanz)"][sel], color=col, ls=(0, (2, 1.5)), lw=1.4, label=f"Fan pin 4, {lab}, Zetex model")
            if idx == cases.index((1050, 50)):
                ax.plot(x[sel], p["v(gpio)"][sel], color=C[0], label="GPIO25")
        hline(ax, 0.8, "0.8 V")
        ax.set_xlabel("Time from GPIO edge (us)")
        ax.set_ylabel("Voltage (V)")
        ax.set_ylim(-0.3, 5.7)
    a1.set_title("GPIO rising: Q1 turns on, fan input pulled low")
    a2.set_title("GPIO falling: Q1 storage delay, then pull-up RC rise")
    a2.legend(loc="center right")
    fig.suptitle("Fan PWM driver edges at 50 % duty (both 2N2222A models)", y=1.02)
    save(fig, "01_fan_pwm_edges.png")


# ================================================================== deck 02
def deck02(R):
    res = read_results(OUT / "02_tach_input.log")
    plots = read_raw(OUT / "02_tach_input.raw")
    out = {}
    for p, f, td, half in ((plots[0], 100, 100e-6, 5e-3), (plots[1], 3000, 10e-6, 1 / 6000)):
        t, v, dr = p.scale, p["v(gpio27)"], p["v(tdrv)"]
        t_on = first_after(crossings(t, dr, 2.5, "rise"), td - 1e-7)
        t_off = first_after(crossings(t, dr, 2.5, "fall"), t_on)
        m = {
            "fall_90_10": first_after(crossings(t, v, 0.33, "fall"), t_on) - first_after(crossings(t, v, 2.97, "fall"), t_on),
            "rise_10_90": first_after(crossings(t, v, 2.97, "rise"), t_off) - first_after(crossings(t, v, 0.33, "rise"), t_off),
            "t_release_to_VIH": first_after(crossings(t, v, 2.475, "rise"), t_off) - t_off,
            "t_on_to_VIL": first_after(crossings(t, v, 0.825, "fall"), t_on) - t_on,
            "vmax": res[f"tach.f{f}.vmax"], "vmin": res[f"tach.f{f}.vmin"], "vlow": res[f"tach.f{f}.vlow"],
            "iclamp_up_max": res[f"tach.f{f}.iclamp_up_max"], "iclamp_dn_max": res[f"tach.f{f}.iclamp_dn_max"],
        }
        m["rise_pct_of_half_period"] = 100 * m["rise_10_90"] / half
        out[f"f{f}"] = m
    out["whatif_12v_47k"] = {"vgpio": res["tach.whatif12v47k.vgpio"], "iclamp_up": res["tach.whatif12v47k.iclamp_up"]}
    R["02"] = out
    vmax = max(out["f100"]["vmax"], out["f3000"]["vmax"])
    vmin = min(out["f100"]["vmin"], out["f3000"]["vmin"])
    icl = max(out[k][j] for k in ("f100", "f3000") for j in ("iclamp_up_max", "iclamp_dn_max"))
    check("02", "GPIO27 voltage range (100 Hz and 3000 Hz)", f"{vmin:.3f} to {vmax:.3f} V",
          "-0.3 V to 3.6 V (VDD+0.3) and no clamp conduction (> 1 uA)", (vmin > -0.3) and (vmax < 3.6) and icl < 1e-6,
          note=f"exceeds 3.30 V by {1e3*(vmax-3.3):.0f} mV (ringing); max clamp current {icl:.1e} A")
    check("02", "Rising edge 10-90 % at 3000 Hz", f"{out['f3000']['rise_10_90']*1e6:.2f} us ({out['f3000']['rise_pct_of_half_period']:.1f} % of half period)",
          "< 5 % of half period", out["f3000"]["rise_pct_of_half_period"] < 5)
    check("02", "Low level with tach transistor on", f"{out['f100']['vlow']*1e3:.1f} mV", "< VIL 0.825 V", out["f100"]["vlow"] < 0.825)
    check("02", "What-if: fan tach with internal 47 k pull-up to 12 V", f"{out['whatif_12v_47k']['vgpio']:.2f} V, clamp {out['whatif_12v_47k']['iclamp_up']*1e6:.0f} uA",
          "<= 3.6 V", out["whatif_12v_47k"]["vgpio"] <= 3.6, note="hypothetical - measure the fan's tach pin open-circuit voltage before connecting")

    fig, ax = plt.subplots(2, 2, figsize=(11, 7))
    for a, p, scale, unit, ttl in ((ax[0, 0], plots[0], 1e3, "ms", "100 Hz (3000 rpm at 2 pulses/rev), two periods"),
                                   (ax[0, 1], plots[1], 1e3, "ms", "3000 Hz stress case, three periods")):
        a.plot(p.scale * scale, p["v(gpio27)"], color=C[0], label="GPIO27 (ESP32 pin)")
        a.plot(p.scale * scale, p["v(tfan)"], color=C[1], lw=1.2, ls=(0, (4, 2)), label="Fan pin 3 (cable far end)")
        hline(a, 2.475, "ESP32 VIH 2.475 V", x=0.6, side="left")
        hline(a, 0.825, "ESP32 VIL 0.825 V", x=0.6, side="left", va="top")
        a.set_ylim(-0.4, 3.8)
        a.set_xlabel(f"Time ({unit})")
        a.set_ylabel("Voltage (V)")
        a.set_title(ttl)
    h, lab = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 0.955))
    p = plots[1]
    t, v, dr = p.scale, p["v(gpio27)"], p["v(tdrv)"]
    t_on = first_after(crossings(t, dr, 2.5, "rise"), 9.9e-6)
    t_off = first_after(crossings(t, dr, 2.5, "fall"), t_on)
    for a, te, span, ttl in ((ax[1, 0], t_off, (-1, 12), "Rising edge (fan transistor turns off), 3000 Hz"),
                             (ax[1, 1], t_on, (-0.2, 1.5), "Falling edge (fan transistor turns on), 3000 Hz")):
        x = (t - te) * 1e6
        sel = (x > span[0]) & (x < span[1])
        a.plot(x[sel], v[sel], color=C[0], label="GPIO27")
        a.plot(x[sel], p["v(tfan)"][sel], color=C[1], lw=1.2, ls=(0, (4, 2)), label="Fan pin 3")
        hline(a, 3.3, "3.3 V")
        hline(a, 0.0, "0 V", va="top")
        a.set_xlabel("Time from fan drive edge (us)")
        a.set_ylabel("Voltage (V)")
        a.set_ylim(-0.4, 3.8)
        a.set_title(ttl)
    fig.suptitle("Tach input: R3 10 k to 3.3 V, 50 pF at GPIO + 100 pF cable (0.5 uH), generic NPN open collector")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "02_tach_input.png")


# ================================================================== deck 03
# Firmware constants (Firmware/ENR206_WindTunnel, R3.1 brief): beta equation, R25 10 k, beta 3950,
# supply 3300 mV, R6 10 k; > 3000 mV = open, < 20 mV = short.
NTC_B = 3950.0
NTC_OPEN_MV, NTC_SHORT_MV = 3000.0, 20.0
NTC_DISS_MW_PER_K = 2.0   # MF58 glass bead dissipation constant, >= 2 mW/C in still air (typical MF58 listing, ASSUMED)
NTC_TABLE_T = (-20, -10, 0, 10, 20, 25, 30, 40, 50, 60, 70, 80)
LAB_RANGE = (10.0, 40.0)  # assumed indoor operating range of the tunnel


def ntc_temp_from_v(v, vs=3.3, r6=10e3, r25=10e3, b=NTC_B):
    """Uncalibrated firmware conversion with nominal values (what the ESP32 would compute)."""
    r = r6 * v / (vs - v)
    return 1.0 / (1.0 / 298.15 + np.log(r / r25) / b) - 273.15


def deck03(R):
    res = read_results(OUT / "03_ntc_ambient.log")
    plots = read_raw(OUT / "03_ntc_ambient.raw")
    nom, corners, mc = plots[0], plots[1:17], plots[17:]
    Tall = nom.scale
    sel = (Tall > -1e-9) & (Tall < 60 + 1e-9)   # nominal sweep runs -25..85 C
    T = Tall[sel]
    vnom = nom["v(adc)"][sel]
    sens = nom["sens_mv_per_c"][sel]
    assert np.allclose(T, corners[0].scale)
    err_nom = ntc_temp_from_v(vnom) - T
    cerr = np.array([ntc_temp_from_v(p["v(adc)"]) - T for p in corners])
    merr = np.array([ntc_temp_from_v(p["v(adc)"]) - T for p in mc])
    cv = np.array([p["v(adc)"] for p in corners])
    mv = np.array([p["v(adc)"] for p in mc])
    per_run_max = np.max(np.abs(merr), axis=1)
    lab = (T >= LAB_RANGE[0] - 1e-9) & (T <= LAB_RANGE[1] + 1e-9)
    per_run_max_lab = np.max(np.abs(merr[:, lab]), axis=1)
    worst_c = int(np.argmax(np.max(np.abs(cerr), axis=1)))
    pc = corners[worst_c]
    ok_T = T[np.all(cv <= 2.45, axis=0)]
    # firmware open / short thresholds in temperature (nominal parts)
    t_open = float(ntc_temp_from_v(NTC_OPEN_MV / 1000))
    t_short = float(ntc_temp_from_v(NTC_SHORT_MV / 1000))
    table = {t: {"v_adc_V": res[f"ntc.nom.v_{t}C"], "r_ntc_ohm": res[f"ntc.nom.r_{t}C"]} for t in NTC_TABLE_T}
    out = {
        "B_K": NTC_B, "table": table,
        "v_0C": res["ntc.nom.v_0C"], "v_25C": res["ntc.nom.v_25C"], "v_40C": res["ntc.nom.v_40C"], "v_60C": res["ntc.nom.v_60C"],
        "sens_0C": res["ntc.nom.sens_0C_mV_per_C"], "sens_10C": res["ntc.nom.sens_10C_mV_per_C"],
        "sens_25C": res["ntc.nom.sens_25C_mV_per_C"], "sens_40C": res["ntc.nom.sens_40C_mV_per_C"],
        "sens_60C": res["ntc.nom.sens_60C_mV_per_C"],
        "sens_min_abs": float(np.min(np.abs(sens))), "sens_max_abs": float(np.max(np.abs(sens))),
        "T_at_sens_max": float(T[np.argmax(np.abs(sens))]),
        "T_at_2v45_nominal": res["ntc.nom.T_at_2v45_C"],
        "p_ntc_max_mW": res["ntc.nom.p_ntc_max_mW"], "i_div_max_mA": res["ntc.nom.i_div_max_mA"],
        "self_heating_max_C": res["ntc.nom.p_ntc_max_mW"] / NTC_DISS_MW_PER_K,
        "nominal_roundtrip_err_max_C": float(np.max(np.abs(err_nom))),
        "corner_max_abs_err_C": float(np.max(np.abs(cerr))),
        "corner_max_abs_err_lab_C": float(np.max(np.abs(cerr[:, lab]))),
        "corner_worst": {"r6": float(pc["r6"][0]), "k": float(pc["kv"][0]), "b": float(pc["bv"][0]), "vs": float(pc["vs"][0])},
        "corner_err_range_C": [float(cerr.min()), float(cerr.max())],
        "mc_runs": len(mc),
        "mc_max_abs_err_C": float(per_run_max.max()),
        "mc_p95_of_run_max_C": float(np.percentile(per_run_max, 95)),
        "mc_p95_of_run_max_lab_C": float(np.percentile(per_run_max_lab, 95)),
        "mc_err_p2_5_p97_5_at_25C": [float(np.percentile(merr[:, np.argmin(abs(T-25))], 2.5)),
                                     float(np.percentile(merr[:, np.argmin(abs(T-25))], 97.5))],
        "corner_v_0C_max": float(cv[:, 0].max()), "corner_v_60C_min": float(cv[:, -1].min()),
        "corner_v_max_0_60": float(cv.max()), "corner_v_min_0_60": float(cv.min()),
        "corner_v_lab_max": float(cv[:, lab].max()), "corner_v_lab_min": float(cv[:, lab].min()),
        "mc_v_0C_max": float(mv[:, 0].max()),
        "lowest_T_all_corners_below_2v45": float(ok_T.min()) if ok_T.size else float("nan"),
        "mc_fraction_above_2v45_at_0C": float(np.mean(mv[:, 0] > 2.45)),
        "fw_open_threshold_T_C": t_open, "fw_short_threshold_T_C": t_short,
    }
    R["03"] = out
    vl = [float(np.interp(x, T, vnom)) for x in LAB_RANGE]
    check("03", f"Nominal ADC voltage, lab range {LAB_RANGE[0]:.0f}-{LAB_RANGE[1]:.0f} C (MF58 B3950)",
          f"{vl[1]:.3f} - {vl[0]:.3f} V; with all tolerance corners {out['corner_v_lab_min']:.3f} - {out['corner_v_lab_max']:.3f} V",
          "0.15 - 2.45 V (ESP32 11/12 dB recommended range)",
          0.15 <= out["corner_v_lab_min"] and out["corner_v_lab_max"] <= 2.45)
    check("03", "Nominal ADC voltage over 0-60 C", f"{out['v_60C']:.3f} - {out['v_0C']:.3f} V",
          "0.15 - 2.45 V", 0.15 <= out["v_60C"] and out["v_0C"] <= 2.45,
          note=f"nominal curve leaves the recommended range below {out['T_at_2v45_nominal']:.1f} C; with tolerances "
               f"below {out['lowest_T_all_corners_below_2v45']:.1f} C (the ADC still reads up to ~3.1 V there, less accurately)")
    check("03", "Firmware open / short thresholds (3000 mV / 20 mV) vs a valid 0-60 C reading",
          f"open at {t_open:.1f} C, short at {t_short:.0f} C (nominal); corners span {out['corner_v_min_0_60']*1e3:.0f}-{out['corner_v_max_0_60']*1e3:.0f} mV over 0-60 C",
          "every 0-60 C reading inside 20-3000 mV (no false NTC_FAULT)",
          out["corner_v_min_0_60"] * 1e3 > NTC_SHORT_MV and out["corner_v_max_0_60"] * 1e3 < NTC_OPEN_MV)
    check("03", "Sensitivity at 0 / 25 / 40 C (nominal)",
          f"{out['sens_0C']:.1f} / {out['sens_25C']:.1f} / {out['sens_40C']:.1f} mV/C",
          "info (1 LSB ~0.8 mV = 0.02-0.03 C)", "INFO",
          note=f"largest {out['sens_max_abs']:.1f} mV/C at {out['T_at_sens_max']:.1f} C")
    check("03", "Self-heating of the bead (max divider power / dissipation constant)",
          f"{out['p_ntc_max_mW']:.3f} mW -> {out['self_heating_max_C']:.2f} C",
          "<= 0.2 C (assumed MF58 dissipation constant >= 2 mW/C, still air)", out["self_heating_max_C"] <= 0.2)
    check("03", "Uncalibrated temperature error, 16 corners (R6 5 %, R25 5 %, B 1 %, 3.2-3.4 V)",
          f"+/-{out['corner_max_abs_err_C']:.2f} C over 0-60 C (+/-{out['corner_max_abs_err_lab_C']:.2f} C over 10-40 C)",
          "+/-1 C (assumed target for an uncalibrated ambient reading)", out["corner_max_abs_err_C"] <= 1.0,
          note=f"Monte Carlo (uniform, {out['mc_runs']} runs): 95 % of runs within +/-{out['mc_p95_of_run_max_C']:.2f} C "
               f"(10-40 C: +/-{out['mc_p95_of_run_max_lab_C']:.2f} C); a 1-2 point calibration removes most of it")

    fig, ax = plt.subplots(1, 3, figsize=(14, 4.3))
    ax[0].fill_between(T, cv.min(0), cv.max(0), color=C[0], alpha=0.18, lw=0, label="16 tolerance corners (envelope)")
    ax[0].plot(Tall[(Tall >= -25) & (Tall <= 85)], nom["v(adc)"][(Tall >= -25) & (Tall <= 85)], color=C[0], label="Nominal")
    hline(ax[0], 2.45, "ADC recommended max 2.45 V")
    hline(ax[0], 3.0, "firmware open threshold 3.0 V", side="left")
    hline(ax[0], 0.15, "ADC recommended min 0.15 V", va="top")
    ax[0].axvspan(*LAB_RANGE, color=MUTED, alpha=0.10, lw=0)
    ax[0].set_ylim(0, 3.3)
    ax[0].set_xlim(-25, 85)
    ax[0].set_xlabel("NTC temperature (C)")
    ax[0].set_ylabel("ADC voltage at GPIO35 (V)")
    ax[0].set_title("Divider output vs temperature (grey band = 10-40 C)")
    ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    ax[1].plot(T, sens, color=C[0])
    for t0 in (0, 25, 40):
        ax[1].plot([t0], [out[f"sens_{t0}C"]], "o", color=C[1], ms=5)
        ax[1].annotate(f"{out[f'sens_{t0}C']:.1f} mV/C", (t0, out[f"sens_{t0}C"]), textcoords="offset points",
                       xytext=(4, -12), fontsize=8, color=INK2)
    ax[1].set_xlabel("NTC temperature (C)")
    ax[1].set_ylabel("Sensitivity (mV/C)")
    ax[1].set_title("Sensitivity dV/dT (nominal)")
    ax[2].fill_between(T, merr.min(0), merr.max(0), color=C[0], alpha=0.15, lw=0, label=f"Monte Carlo min-max ({len(mc)} runs)")
    ax[2].fill_between(T, np.percentile(merr, 5, 0), np.percentile(merr, 95, 0), color=C[0], alpha=0.35, lw=0, label="Monte Carlo 5-95 %")
    ax[2].plot(T, cerr.min(0), color=C[1], lw=1.3, label="Corner envelope")
    ax[2].plot(T, cerr.max(0), color=C[1], lw=1.3)
    ax[2].axhline(0, color=MUTED, lw=0.8)
    ax[2].set_xlabel("True NTC temperature (C)")
    ax[2].set_ylabel("Reading error, uncalibrated (C)")
    ax[2].set_title("Error if firmware converts with nominal values")
    ax[2].legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    fig.suptitle("Ambient NTC divider: R6 10 k + MF58 10 k B3950 from 3.3 V (R6 5 %, R25 5 %, B 1 %, supply 3.2-3.4 V)", y=1.03)
    fig.tight_layout()
    save(fig, "03_ntc_ambient.png")


# ================================================================== deck 04
def deck04(R):
    res = read_results(OUT / "04_heated_probe.log")
    plots = read_raw(OUT / "04_heated_probe.raw")
    supplies = (11.4, 12.0, 12.6)
    rs = {vs: plots[2 * i] for i, vs in enumerate(supplies)}
    ts = {vs: plots[2 * i + 1] for i, vs in enumerate(supplies)}
    st = {4: plots[6], 12: plots[7]}
    out = {"supplies": {}}
    for vs in supplies:
        key = f"{vs:.1f}" if vs != 12.0 else "12.0"
        p, q = rs[vs], ts[vs]
        i = int(np.argmax(q["p_bead_t_mw"]))
        j = int(np.argmax(p["p_bead_mw"]))
        out["supplies"][key] = {
            "p_bead_max_mW": res[f"heat.vs{key}.rsweep.p_bead_max_mW"],
            "r_at_pmax_ohm": float(p["r_ntc"][j]),
            "T_at_pmax_C": float(q.scale[i]),
            "p_bead_25C_mW": res[f"heat.vs{key}.tsweep.p_bead_25C_mW"],
            "vadc_25C": res[f"heat.vs{key}.tsweep.vadc_25C"],
            "vheat_25C": res[f"heat.vs{key}.tsweep.vheat_25C"],
            "open_vadc": res[f"heat.vs{key}.open.vadc"],
            "short_vadc": res[f"heat.vs{key}.short.vadc"],
            "short_i_r7_mA": res[f"heat.vs{key}.short.i_r7_mA"],
            "short_p_r7_mW": res[f"heat.vs{key}.short.p_r7_mW"],
            "p_bead_0C_mW": float(np.interp(0, q.scale, q["p_bead_t_mw"])),
            "p_bead_100C_mW": float(np.interp(100, q.scale, q["p_bead_t_mw"])),
        }
    out["worst_open_12v6_tol_vadc"] = res["heat.worst.open_12v6_tol.vadc"]
    for lg, p in st.items():
        t, v = p.scale, p["v(adcs)"]
        vf = res[f"heat.settle.lgr{lg}.vfinal"]
        outside = np.where(np.abs(v - vf) > 0.4e-3)[0]
        t_half_lsb = float(t[outside[-1] + 1] - 1e-3) if outside.size and outside[-1] + 1 < len(t) else float("nan")
        out[f"settle_lgr{lg}"] = {"vfinal": vf, "t63": res[f"heat.settle.lgr{lg}.t63_after_on"],
                                  "t99": res[f"heat.settle.lgr{lg}.t99_after_on"], "t_within_0p4mV": t_half_lsb}
    R["04"] = out
    w = out["worst_open_12v6_tol_vadc"]
    check("04", "Max ADC voltage, NTC open, 12.6 V, worst resistor tolerances", f"{w:.3f} V", "< 3.3 V (and < 2.45 V usable)", w < 2.45)
    check("04", "Open NTC at 12.0 V (design-note value 1.945 V)", f"{out['supplies']['12.0']['open_vadc']:.4f} V", "= 1.945 V", abs(out['supplies']['12.0']['open_vadc'] - 1.945) < 1e-3)
    check("04", "Shorted NTC: R7 dissipation at 12.6 V", f"{out['supplies']['12.6']['short_p_r7_mW']:.1f} mW", "< 250 mW (1/4 W)", out['supplies']['12.6']['short_p_r7_mW'] < 250)
    check("04", "Bead power maximum (any temperature), 12.6 V", f"{out['supplies']['12.6']['p_bead_max_mW']:.2f} mW", "bead rating unknown (HOLD)", "HOLD")
    check("04", "C5 settling after 12 V switch-on (to 0.4 mV)", f"{out['settle_lgr12']['t_within_0p4mV']*1e3:.1f} ms (open NTC), "
          f"{out['settle_lgr4']['t_within_0p4mV']*1e3:.1f} ms (10 k)", "info", "INFO")

    fig, ax = plt.subplots(2, 2, figsize=(11.5, 8))
    for k, (vs, col) in enumerate(zip(supplies, C[:3])):
        p, q = rs[vs], ts[vs]
        ax[0, 0].semilogx(p["r_ntc"], p["v(adc)"], color=col, label=f"{vs:.1f} V supply")
        ax[0, 1].semilogx(p["r_ntc"], p["p_bead_mw"], color=col, label=f"{vs:.1f} V")
        ax[1, 0].plot(q.scale, q["p_bead_t_mw"], color=col, label=f"{vs:.1f} V")
    hline(ax[0, 0], 3.3, "3.3 V absolute limit")
    hline(ax[0, 0], 2.45, "2.45 V usable max", side="left")
    for vs, col in zip(supplies, C[:3]):
        key = f"{vs:.1f}"
        ax[0, 0].plot([1.2e6], [out["supplies"][key]["open_vadc"]], marker=">", ms=7, color=col, ls="none")
    ax[0, 0].text(1.0e6, out["supplies"]["12.6"]["open_vadc"] + 0.12, "open NTC", ha="right", fontsize=8, color=INK2)
    ax[0, 0].set_xlabel("Bead resistance RT2 (ohm)")
    ax[0, 0].set_ylabel("ADC voltage at GPIO32 (V)")
    ax[0, 0].set_ylim(0, 3.6)
    ax[0, 0].set_title("ADC node vs bead resistance")
    ax[0, 0].legend(loc="upper left")
    ax[0, 1].set_xlabel("Bead resistance RT2 (ohm)")
    ax[0, 1].set_ylabel("Bead power (mW)")
    ax[0, 1].set_title("Bead power vs resistance (max at RT2 ~ R7 || 57 k)")
    ax[1, 0].set_xlabel("Bead temperature (C), B3950 (same MF58 type) assumed")
    ax[1, 0].set_ylabel("Bead power (mW)")
    ax[1, 0].set_title("Bead power vs bead temperature")
    ax[1, 0].legend(loc="upper right")
    for lg, col, lab in ((4, C[0], "RT2 = 10 k"), (12, C[1], "RT2 open")):
        p = st[lg]
        ax[1, 1].plot((p.scale - 1e-3) * 1e3, p["v(adcs)"], color=col, label=lab)
    ax[1, 1].set_xlim(-0.5, 8)
    ax[1, 1].set_xlabel("Time after 12 V switch-on (ms)")
    ax[1, 1].set_ylabel("ADC voltage at GPIO32 (V)")
    ax[1, 1].set_title("C5 100 nF settling, tau ~ 0.84 ms")
    ax[1, 1].legend(loc="lower right")
    fig.suptitle("Heated probe (HOLD): 12 V - R7 4.7 k - RT2, divider R8 47 k / R9 10 k, C5 100 nF - electrical limits only", y=1.01)
    fig.tight_layout()
    save(fig, "04_heated_probe.png")


# ================================================================== deck 05
def deck05(R):
    res = read_results(OUT / "05_rc_filters.log")
    plots = read_raw(OUT / "05_rc_filters.raw")
    out = {k.replace("rc.", ""): v for k, v in res.items()}
    R["05"] = out
    s20 = [out["s20k.knob_x0.5.sample_err_mV"], out["s20k.knob_x0.667.sample_err_mV"], out["s20k.ntc_0C.sample_err_mV"]]
    s1 = [out["s1k.knob_x0.5.sample_err_mV"], out["s1k.knob_x0.667.sample_err_mV"], out["s1k.ntc_0C.sample_err_mV"]]
    check("05", "Sampling error at 1 kS/s (knob x=0.5 / x=2/3 / NTC 0 C)", " / ".join(f"{v:.2f}" for v in s1) + " mV",
          "< 0.8 mV (~1 LSB)", max(abs(v) for v in s1) < 0.8)
    check("05", "Sampling error at 20 kS/s continuous (same nodes)", " / ".join(f"{v:.2f}" for v in s20) + " mV",
          "< 0.8 mV (~1 LSB)", max(abs(v) for v in s20) < 0.8,
          note="NTC error is about %.2f C at 0 C (B3950)" % (abs(s20[2]) / abs(R["03"]["sens_0C"])) if "03" in R else "")
    att = [out["ac.knob_x0.1.att_25kHz_dB"], out["ac.knob_x0.5.att_25kHz_dB"]] + \
          [v for k, v in out.items() if k.startswith("ac.ntc") and k.endswith("att_25kHz_dB")]
    check("05", "Attenuation of 25 kHz (fan PWM) at the ADC pins", f"{max(att):.1f} dB worst (knob x=0.1)", "<= -20 dB", max(att) <= -20)

    vn0 = out["ntc.videal_0C"]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    for a, p, ttl, scale in ((ax[0], plots[0], "Continuous 20 kS/s sampling", 1e3), (ax[1], plots[1], "1 kS/s sampling", 1e3)):
        x = p.scale * scale
        a.plot(x, (p["v(wa)"] - 1.65) * 1e3, color=C[0], label="Knob x = 0.5 (2.5 k source)")
        a.plot(x, (p["v(wb)"] - 2.2) * 1e3, color=C[1], label="Knob x = 2/3 (2.2 k)")
        a.plot(x, (p["v(wn)"] - vn0) * 1e3, color=C[2], label=f"Ambient NTC at 0 C ({10*out['ntc.r_0C']/(10e3+out['ntc.r_0C']):.1f} k, B3950)")
        hline(a, -0.8, "-1 LSB (~0.8 mV)", va="top")
        a.set_xlabel("Time (ms)")
        a.set_ylabel("Filter node error (mV)")
        a.set_title(ttl)
    h, lb = ax[0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=3, bbox_to_anchor=(0.36, 0.03))
    lab = ["Knob x = 0.1", "Knob x = 0.5", "NTC 0 C", "NTC 25 C", "NTC 60 C"]
    for k, p in enumerate(plots[2:7]):
        h = np.abs(p["h"])
        ax[2].semilogx(p.scale, 20 * np.log10(h), color=C[k], label=lab[k])
    vline(ax[2], 25e3, "25 kHz")
    ax[2].set_ylim(-60, 3)
    ax[2].set_xlabel("Frequency (Hz)")
    ax[2].set_ylabel("Gain relative to DC (dB)")
    ax[2].set_title("Low-pass response at the ADC pin")
    ax[2].legend(loc="lower left")
    fig.suptitle("RC filters C3 / C4 100 nF with an assumed ADC sampling load (20 pF, 1 k, 0.5 us, pre-discharged)", y=1.03)
    fig.tight_layout()
    save(fig, "05_rc_filters.png")


# ================================================================== deck 06
I2C_CAPS = [50, 100, 200, 300, 400]
CFG33 = {"2422.7": "A: INA219 10 k || MPU6050 4.7 k || converter LV 10 k, both GY-BMP280 pull-up pairs lifted (2.42 k, R3.2)",
         "3333.3": "B: MPU6050 (optional) not fitted: BMP280 U5 10 k || INA219 10 k || LV 10 k, U10 lifted (3.33 k, R3.2)"}
CFG5 = {"3197.3": "F: converter HV 10 k || backpack 4.7 k (3.20 k, realistic)",
        "5000": "K: converter 10 k || backpack 10 k (5.0 k, if the backpack measures 10 k)",
        "1902.8": "J: F + R10/R11 4.7 k also fitted (1.90 k, keep DNP)",
        "10000": "E: converter 10 k only (backpack without pull-ups, reference)"}
TR_MAX = 1e-6        # I2C standard mode (UM10204 Table 10), 30-70 % / 0.3-0.7 VDD
LN73 = math.log(7 / 3)


def deck06(R):
    res = read_results(OUT / "06_i2c_rise.log")
    out = {"v33": {}, "v5": {}}
    for side, cfg, vdd in (("v33", CFG33, 3.3), ("v5", CFG5, 5.0)):
        for rp in cfg:
            d = {c: res[f"i2c.{side}.rp{rp}.cb{c}p.tr_30_70"] for c in I2C_CAPS}
            d["swing"] = {c: res[f"i2c.{side}.rp{rp}.cb{c}p.tr_swing"] for c in I2C_CAPS}
            d["isink_mA"] = res[f"i2c.{side}.rp{rp}.cb100p.isink_mA"]
            d["vol"] = res[f"i2c.{side}.rp{rp}.cb100p.vol"]
            d["cmax_pF_for_1us"] = TR_MAX / (float(rp) * LN73) * 1e12
            out[side][rp] = d
    R["06"] = out
    for side, cfg, crit in (("v33", CFG33, "<= 1000 ns (standard mode)"),
                            ("v5", CFG5, "<= 1000 ns (standard mode; PCF8574 100 kHz part, ticr 1 us)")):
        sname = "3.3 V bus" if side == "v33" else "5 V LCD side"
        for rp, lab in cfg.items():
            d = out[side][rp]
            bad = [c for c in I2C_CAPS if max(d[c], d["swing"][c]) > TR_MAX]
            check("06", f"{sname} {lab}: RC rise 0.3-0.7 VDD at 50/100/200/300/400 pF",
                  " / ".join(f"{d[c]*1e9:.0f}" for c in I2C_CAPS) + " ns", crit, not bad,
                  note=(("fails at " + ", ".join(f"{c} pF" for c in bad) + "; ") if bad else "")
                  + f"passes up to {d['cmax_pF_for_1us']:.0f} pF; 30-70 % of swing identical for an RC edge")
            check("06", f"{sname} {lab}: sink current for this side's pull-ups alone",
                  f"{d['isink_mA']:.2f} mA (VOL {d['vol']*1e3:.0f} mV with a 50 ohm driver)",
                  "<= 3 mA (I2C standard-mode IOL)", d["isink_mA"] <= 3.0,
                  note="through the converter the other side's pull-ups add to this - deck 07 DC check")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    for k, (rp, lab) in enumerate(CFG33.items()):
        ax[0].plot(I2C_CAPS, [out["v33"][rp][c] * 1e9 for c in I2C_CAPS], color=C[k], marker="o", ms=6, label=lab)
    for k, (rp, lab) in enumerate(CFG5.items()):
        ax[1].plot(I2C_CAPS, [out["v5"][rp][c] * 1e9 for c in I2C_CAPS], color=C[k + 2], marker="o", ms=6, label=lab)
    ax[1].set_ylim(0, 3600)
    hline(ax[0], 1000, "1000 ns standard-mode limit", side="left")
    hline(ax[1], 1000, "1000 ns standard-mode limit", side="right", va="bottom")
    hline(ax[0], 300, "300 ns fast-mode limit", va="top")
    for a in ax:
        a.set_xlabel("Bus capacitance (pF)")
        a.set_xticks(I2C_CAPS)
        a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=8)
    ax[0].set_ylabel("Rise time 0.3-0.7 VDD (ns)")
    ax[0].set_title("3.3 V bus (GPIO21/22): module pull-ups in parallel")
    ax[1].set_title("5 V LCD side, RC only (deck 07: through the shifter)")
    fig.suptitle("I2C rise time vs bus capacitance, RC per side (open-drain release, ESP32 internal pull-ups ignored)", y=1.02)
    fig.tight_layout()
    save(fig, "06_i2c_rise.png")


# ================================================================== deck 07
LCD_CASES = [("2422.7", "3197.3", "realistic: LV 2.42 k (BMP280 pull-ups lifted, R3.2) / HV 10 k || backpack 4.7 k"),
             ("2422.7", "5000", "backpack measures 10 k: LV 2.42 k / HV 5.0 k"),
             ("2422.7", "1902.8", "R10/R11 4.7 k wrongly fitted too: LV 2.42 k / HV 1.90 k"),
             ("2422.7", "10000", "backpack without pull-ups (reference): LV 2.42 k / HV 10 k"),
             ("3333.3", "3197.3", "no MPU6050: LV 3.33 k / HV 3.20 k")]
LCD_C = ["50p", "100p", "200p", "300p", "400p"]
TF_MAX = 300e-9      # I2C standard-mode fall time max (UM10204); PCF8574 tocf 300 ns


def _burst_stats(t, v, t0, period, n=25, high=None):
    """Per-pulse statistics of a 25-pulse burst: high time at 2.5 V, time above 3.5 V, peak."""
    out = {"high_2v5": [], "above_3v5": [], "peak": []}
    for k in range(n):
        a, b = t0 + k * period, t0 + k * period + high + 0.3e-6
        sel = (t >= a - 1e-9) & (t <= b)
        tt, vv = t[sel], v[sel]
        out["peak"].append(float(vv.max()))
        for lvl, key in ((2.5, "high_2v5"), (3.5, "above_3v5")):
            r, f = crossings(tt, vv, lvl, "rise"), crossings(tt, vv, lvl, "fall")
            out[key].append(float(f[0] - r[0]) if (r.size and f.size and f[0] > r[0]) else 0.0)
    return out


def _lcd(out, rlv, rhv, c, key):
    return out[f"lcd.rlv{rlv}.rhv{rhv}.c{c}.{key}"]


def deck07(R):
    res = read_results(OUT / "07_bss138_level_shifter.log")
    plots = read_raw(OUT / "07_bss138_level_shifter.raw")
    b1, b6, lcd = plots[0], plots[1], plots[2:]
    out = {k.replace("ls.", "", 1) if k.startswith("ls.") else k: v for k, v in res.items()}
    for tag, b, per, hi in (("1us", b1, 2e-6, 1e-6), ("6us", b6, 12e-6, 6e-6)):
        for model, node in (("onsemi", "v(sck_hv)"), ("fairchild", "v(sck_hvf)")):
            st = _burst_stats(b.scale, b[node], 2e-6, per, high=hi)
            out[f"sck{tag}.{model}.max_high_time_2v5"] = max(st["high_2v5"])
            out[f"sck{tag}.{model}.min_time_above_3v5"] = min(st["above_3v5"])
            out[f"sck{tag}.{model}.min_peak"] = min(st["peak"])
            out[f"sck{tag}.{model}.pulses_reaching_3v5"] = int(sum(p >= 3.5 for p in st["peak"]))
    # largest common capacitance at which a case passes (both models, both sides, both edges)
    for rlv, rhv, lab in LCD_CASES:
        ok_c = []
        for c in LCD_C:
            ts = [_lcd(out, rlv, rhv, c, k) for k in ("hv_rise_abs", "hv_rise_swing", "lv_rise_abs", "lv_rise_swing",
                                                      "hv_rise_abs_fairchild", "lv_rise_abs_fairchild",
                                                      "hv_rise2_abs", "lv_rise2_abs", "hv_rise2_abs_fairchild",
                                                      "lv_rise2_abs_fairchild")]
            if max(ts) <= TR_MAX:
                ok_c.append(int(c[:-1]))
        out[f"lcd.rlv{rlv}.rhv{rhv}.max_C_pass_pF"] = max(ok_c) if ok_c else 0
    R["07"] = out
    # ---- HX711 clock checks (unchanged circuit: 10 k on both sides of channels 3/4)
    check("07", "HX711 PD_SCK, 1 us pulses (library timing, superseded): level on the 5 V side",
          f"peak {out['sck1us.onsemi.min_peak']:.2f} V onsemi / {out['sck1us.fairchild.min_peak']:.2f} V Fairchild; "
          f"above 3.5 V for {out['sck1us.onsemi.min_time_above_3v5']*1e9:.0f} / {out['sck1us.fairchild.min_time_above_3v5']*1e9:.0f} ns",
          ">= 3.5 V for >= 0.2 us (assumed VIH; HX711 T3 min)",
          out["sck1us.onsemi.min_time_above_3v5"] >= 0.2e-6 and out["sck1us.fairchild.min_time_above_3v5"] >= 0.2e-6,
          note="superseded timing - shown only to explain why the firmware uses 6 us")
    m6 = max(out["sck6us.onsemi.max_high_time_2v5"], out["sck6us.fairchild.max_high_time_2v5"])
    check("07", "HX711 PD_SCK, FINAL firmware 6 us pulses: high time (50 % crossing), all 25 pulses",
          f"max {m6*1e6:.2f} us", "< 50 us (HX711 T3 max; > 60 us = power-down)", m6 < 50e-6)
    a6 = min(out["sck6us.onsemi.min_time_above_3v5"], out["sck6us.fairchild.min_time_above_3v5"])
    check("07", "HX711 PD_SCK, FINAL firmware 6 us pulses: level on the 5 V side",
          f"peak {out['sck6us.onsemi.min_peak']:.2f} V onsemi / {out['sck6us.fairchild.min_peak']:.2f} V Fairchild; "
          f"above 3.5 V for {out['sck6us.onsemi.min_time_above_3v5']*1e6:.2f} / {out['sck6us.fairchild.min_time_above_3v5']*1e6:.2f} us "
          f"(reached {out['ls6.sck.onsemi.delay_rise_to_VIH']*1e6:.2f} / {out['ls6.sck.fairchild.delay_rise_to_VIH']*1e6:.2f} us after the GPIO edge)",
          ">= 3.5 V for >= 0.2 us (assumed VIH; HX711 T3 min)", a6 >= 0.2e-6,
          note=f"{out['sck6us.onsemi.pulses_reaching_3v5']}/25 (onsemi) and {out['sck6us.fairchild.pulses_reaching_3v5']}/25 (Fairchild) pulses reach 3.5 V")
    d6 = max(out["ls6.dt.onsemi.delay_rise_to_VIH"], out["ls6.dt.onsemi.delay_fall_to_VIL"],
             out["ls6.dt.fairchild.delay_rise_to_VIH"], out["ls6.dt.fairchild.delay_fall_to_VIL"])
    check("07", "HX711 DOUT (5 V push-pull) -> GPIO33 valid after DOUT edge (6 us timing)", f"{d6*1e9:.0f} ns worst",
          "< 5.7 us (ESP32 reads ~6 us after SCK rise; DOUT edge at +0.3 us)", d6 < 5.7e-6)
    lvmax = max(v for k, v in out.items() if k.endswith("lv_max"))
    check("07", "3.3 V side never driven above 3.3 V by the 5 V side (all channels)", f"{lvmax:.3f} V max", "<= 3.6 V (VDD + 0.3)", lvmax <= 3.6)
    # ---- LCD line through the shifter
    for rlv, rhv, lab in LCD_CASES:
        hv = [_lcd(out, rlv, rhv, c, "hv_rise_abs") for c in LCD_C]
        hvf = [_lcd(out, rlv, rhv, c, "hv_rise_abs_fairchild") for c in LCD_C]
        hvs = [_lcd(out, rlv, rhv, c, "hv_rise_swing") for c in LCD_C]
        bad = [c for c, a, b, s in zip(LCD_C, hv, hvf, hvs) if max(a, b, s) > TR_MAX]
        check("07", f"LCD line, 5 V side rise (ESP32 releases), {lab}: 50/100/200/300/400 pF",
              "onsemi " + " / ".join(f"{x*1e9:.0f}" for x in hv) + " ns; Fairchild " + " / ".join(f"{x*1e9:.0f}" for x in hvf)
              + " ns; 30-70 % of swing (onsemi) " + " / ".join(f"{x*1e9:.0f}" for x in hvs) + " ns",
              "<= 1000 ns (0.3-0.7 VDD and 30-70 % of swing)", not bad,
              note=(("fails at " + ", ".join(c.replace("p", " pF") for c in bad) + "; ") if bad else "")
              + f"all edges/models pass up to {out[f'lcd.rlv{rlv}.rhv{rhv}.max_C_pass_pF']} pF per side")
        lv = [_lcd(out, rlv, rhv, c, "lv_rise_abs") for c in LCD_C]
        lvf = [_lcd(out, rlv, rhv, c, "lv_rise_abs_fairchild") for c in LCD_C]
        lvs = [_lcd(out, rlv, rhv, c, "lv_rise_swing") for c in LCD_C]
        bad = [c for c, a, b, s in zip(LCD_C, lv, lvf, lvs) if max(a, b, s) > TR_MAX]
        check("07", f"LCD line, 3.3 V side rise (ESP32 releases), {lab}: 50/100/200/300/400 pF",
              "onsemi " + " / ".join(f"{x*1e9:.0f}" for x in lv) + " ns; Fairchild " + " / ".join(f"{x*1e9:.0f}" for x in lvf) + " ns",
              "<= 1000 ns", not bad, note=("fails at " + ", ".join(c.replace("p", " pF") for c in bad)) if bad else "")
        tf = max(max(_lcd(out, rlv, rhv, c, "lv_fall_pcf"), _lcd(out, rlv, rhv, c, "lv_fall_pcf_fairchild"),
                     _lcd(out, rlv, rhv, c, "hv_fall_pcf")) for c in LCD_C)
        check("07", f"LCD line, fall when the PCF8574 pulls low (both sides), {lab}", f"{tf*1e9:.0f} ns worst (400 pF)",
              "<= 300 ns (I2C tf max)", tf <= TF_MAX)
    for rlv, rhv, lab in LCD_CASES:
        t = f"dc.rlv{rlv}.rhv{rhv}"
        isk, hv, lv = out[f"{t}.ack.i_sink_mA"], out[f"{t}.ack.hv_low"], out[f"{t}.ack.lv_low"]
        check("07", f"PCF8574 pulls the 5 V line low (133 ohm = 3 mA at 0.4 V), {lab}",
              f"sinks {isk:.2f} mA (Fairchild {out[f'{t}.ack.i_sink_mA_fairchild']:.2f}); 5 V side {hv:.3f} V, 3.3 V side {lv:.3f} V",
              "<= 3 mA (I2C / TI PCF8574 SDA IOL) and 3.3 V side < 0.825 V (ESP32 VIL)", isk <= 3.0 and lv < 0.825,
              note=f"margin {3.0 - isk:+.2f} mA")
        isk, hv, lv = out[f"{t}.lvd.i_sink_mA"], out[f"{t}.lvd.hv_low"], out[f"{t}.lvd.lv_low"]
        check("07", f"3.3 V-side sensor pulls the line low (133 ohm), {lab}",
              f"sinks {isk:.2f} mA (Fairchild {out[f'{t}.lvd.i_sink_mA_fairchild']:.2f}); 3.3 V side {lv:.3f} V, 5 V side {hv:.3f} V",
              "<= 3 mA (I2C IOL) and 5 V side < 1.5 V (PCF8574 VIL 0.3 VCC)", isk <= 3.0 and hv < 1.5,
              note=f"margin {3.0 - isk:+.2f} mA")
    for rlv, rhv, lab in LCD_CASES:
        t = f"dc.rlv{rlv}.rhv{rhv}"
        v, vf = out[f"{t}.off.lv_high"], out[f"{t}.off.lv_high_fairchild"]
        check("07", f"SW1 OFF (5V_AUX = 0 V, ESP32 on USB): 3.3 V bus idle high level, {lab}",
              f"{v:.2f} V onsemi / {vf:.2f} V Fairchild ({out[f'{t}.off.i_lv_pullups_mA']:.2f} mA into the dead 5 V pull-ups)",
              ">= 2.475 V (ESP32 VIH 0.75 VDD); BMP280/INA219 VIH 0.7 VDD = 2.31 V", min(v, vf) >= 2.475,
              note="the channel conducts towards the unpowered 5 V side; 3.3 V I2C traffic is unreliable while SW1 is off - bench check")

    # ---- figure: 1 us vs 6 us clock, DT at 6 us, LCD rise vs capacitance, LCD waveforms
    fig, ax = plt.subplots(2, 3, figsize=(18, 9))
    t = b1.scale
    sel = (t > 17.6e-6) & (t < 24.4e-6)
    a = ax[0, 0]
    a.plot(t[sel] * 1e6, b1["v(sck_src)"][sel], color=C[0], label="ESP32 GPIO26 drive")
    a.plot(t[sel] * 1e6, b1["v(sck_hv)"][sel], color=C[1], label="HX711 PD_SCK, onsemi model")
    a.plot(t[sel] * 1e6, b1["v(sck_hvf)"][sel], color=C[2], ls=(0, (5, 2)), label="HX711 PD_SCK, Fairchild model")
    hline(a, 3.5, "3.5 V = 0.7 x DVDD (assumed HX711 VIH)", legend=True)
    a.set_title("SCK 3.3 -> 5 V, 1 us pulses (superseded)")
    t = b6.scale
    sel = (t > 107e-6) & (t < 145e-6)
    a = ax[0, 1]
    a.plot(t[sel] * 1e6, b6["v(sck_src)"][sel], color=C[0], label="ESP32 GPIO26 drive")
    a.plot(t[sel] * 1e6, b6["v(sck_hv)"][sel], color=C[1], label="HX711 PD_SCK, onsemi model")
    a.plot(t[sel] * 1e6, b6["v(sck_hvf)"][sel], color=C[2], ls=(0, (5, 2)), label="HX711 PD_SCK, Fairchild model")
    hline(a, 3.5, "3.5 V = 0.7 x DVDD (assumed HX711 VIH)", legend=True)
    a.set_title("SCK 3.3 -> 5 V, 6 us pulses (final firmware)")
    for a, xl in ((ax[0, 0], "Time (us), clock pulses 9-11 of 25"), (ax[0, 1], "Time (us), clock pulses 10-12 of 25")):
        a.set_ylim(-0.2, 5.4)
        a.set_xlabel(xl)
        a.set_ylabel("Voltage (V)")
        a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=8)
    a = ax[0, 2]
    sel = (t > 30e-6) & (t < 80e-6)
    a.plot(t[sel] * 1e6, b6["v(dt_src)"][sel], color=C[3], label="HX711 DOUT drive (5 V)")
    a.plot(t[sel] * 1e6, b6["v(dt_lv)"][sel], color=C[1], label="GPIO33, onsemi model")
    a.plot(t[sel] * 1e6, b6["v(dt_lvf)"][sel], color=C[2], ls=(0, (5, 2)), label="GPIO33, Fairchild model")
    hline(a, 2.475, "ESP32 VIH 2.475 V", legend=True)
    hline(a, 0.825, "ESP32 VIL 0.825 V", ls=(0, (1, 2)), legend=True)
    a.set_ylim(-0.2, 5.4)
    a.set_xlabel("Time (us)")
    a.set_ylabel("Voltage (V)")
    a.set_title("DT 5 -> 3.3 V with the 6 us clock")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=8)
    # LCD waveforms, realistic case at 200 pF
    k = 0 * len(LCD_C) + LCD_C.index("200p")
    p = lcd[k]
    a = ax[1, 0]
    a.plot(p.scale * 1e6, p["v(lcd_lv)"], color=C[0], label="3.3 V side (GPIO21), onsemi")
    a.plot(p.scale * 1e6, p["v(lcd_hv)"], color=C[1], label="5 V side (LCD SDA), onsemi")
    a.plot(p.scale * 1e6, p["v(lcd_hvf)"], color=C[2], ls=(0, (5, 2)), label="5 V side, Fairchild")
    hline(a, 3.5, "PCF8574 VIH 3.5 V", legend=True)
    hline(a, 2.31, "0.7 x 3.3 V", ls=(0, (1, 2)), legend=True)
    a.set_xlim(0, 32)
    a.set_ylim(-0.2, 5.4)
    a.set_xlabel("Time (us): ESP32 low 2-7 us, PCF8574 low 18-23 us")
    a.set_ylabel("Voltage (V)")
    a.set_title("LCD line, realistic pull-ups, 200 pF per side")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=8)
    caps = [int(c[:-1]) for c in LCD_C]
    a = ax[1, 1]
    for kk, (rlv, rhv, lab) in enumerate(LCD_CASES):
        a.plot(caps, [_lcd(out, rlv, rhv, c, "hv_rise_abs") * 1e9 for c in LCD_C], color=C[kk], marker="o", ms=5, label=f"{lab}, onsemi")
        a.plot(caps, [_lcd(out, rlv, rhv, c, "hv_rise_abs_fairchild") * 1e9 for c in LCD_C], color=C[kk], marker="o",
               ms=5, mfc="white", ls=(0, (4, 2)), label="  Fairchild")
    hline(a, 1000, "1000 ns standard-mode limit", legend=True)
    a.set_xticks(caps)
    a.set_xlabel("Bus capacitance per side (pF)")
    a.set_ylabel("Rise 0.3-0.7 VDD, 5 V side (ns)")
    a.set_title("LCD line through the shifter: 5 V-side rise")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=7)
    a = ax[1, 2]
    for kk, (rlv, rhv, lab) in enumerate(LCD_CASES):
        a.plot(caps, [_lcd(out, rlv, rhv, c, "lv_rise_abs") * 1e9 for c in LCD_C], color=C[kk], marker="o", ms=5, label=f"{lab}, onsemi")
    hline(a, 1000, "1000 ns standard-mode limit", legend=True)
    a.set_xticks(caps)
    a.set_xlabel("Bus capacitance per side (pF)")
    a.set_ylabel("Rise 0.3-0.7 VDD, 3.3 V side (ns)")
    a.set_title("LCD line through the shifter: 3.3 V-side rise")
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=7)
    fig.suptitle("BSS138 level-shifter channels (onsemi BSS138LT1 and Fairchild BSS138 models; 10 k converter pull-ups both sides)", y=1.0)
    fig.tight_layout()
    save(fig, "07_bss138_level_shifter.png")


# ================================================================== deck 11
FUSES = {  # 1 A, 5 x 20 mm glass fuses: nominal cold resistance and nominal melting I2t
    "F": {"name": "Littelfuse 217 001 (F, fast-acting, IEC 60127-2 sheet 2)", "r_ohm": 0.0964, "i2t": 1.045,
          "src": "Littelfuse 217 Series datasheet rev. 10/30/20"},
    "T": {"name": "Littelfuse 218 001 (T, time-lag, IEC 60127-2 sheet 3)", "r_ohm": 0.0613, "i2t": 6.730,
          "src": "Littelfuse 218 Series datasheet rev. 02/23/15"},
}
PULSE_1000 = 0.38    # Littelfuse pulse-cycle chart: 1,000 pulses -> pulse I2t <= 38 % of nominal melting I2t (10 s apart)
INRUSH_CASES = {1: ("F", "F, 1 x LM2596 Cin 220 uF"), 2: ("F", "F, 1 x LM2596 Cin 680 uF"),
                3: ("F", "F, 2 x LM2596 (servo module) 680 uF each"),
                4: ("F", "F, 2 x 680 uF, ESR 1 mohm, adapter 0.05 ohm (bounding)"),
                5: ("T", "T, 2 x 680 uF"), 6: ("T", "T, 2 x 680 uF, ESR 1 mohm, adapter 0.05 ohm (bounding)"),
                7: ("F", "F, 1 x 680 uF, 1 uH DC cord"),
                8: ("F", "worst steady state: 11.4 V / 0.3 ohm adapter, 20 mohm holder, 1N5822 at max VF, servo moving")}
FAN_NO12V_V = 10.0   # firmware FAN_SUPPLY_MIN_V: INA219 bus voltage below this = NO_12V (fan stopped)


def deck11(R):
    res = read_results(OUT / "11_power_inrush.log")
    plots = read_raw(OUT / "11_power_inrush.raw")
    out = {}
    for c, p in zip(INRUSH_CASES, plots):
        m = {k.split(".", 2)[2]: v for k, v in res.items() if k.startswith(f"inrush.c{c}.")}
        i = p["i(ifuse)"]
        m["t_peak_us"] = float(p.scale[int(np.argmax(i))] * 1e6)
        for fk, f in FUSES.items():
            m[f"i2t_10ms_pct_of_{fk}"] = 100 * m["i2t_10ms"] / f["i2t"]
        m["fuse_type"] = INRUSH_CASES[c][0]
        out[f"c{c}"] = m
    R["11"] = {"cases": out, "fuses": FUSES, "pulse_derate_1000": PULSE_1000}
    check("11", "Switch-on inrush through F1: peak current (cases 1-8)",
          " / ".join(f"{out[f'c{c}']['i_peak_A']:.1f}" for c in INRUSH_CASES) + " A", "info (fuse judged on I2t)", "INFO",
          note="peak set by the series resistances (adapter, holder, fuse, D1, SW1, capacitor ESR); occurs within ~1 us")
    i2t = " / ".join(f"{out[f'c{c}']['i2t_10ms']:.3f}" for c in INRUSH_CASES)
    for fk, f in FUSES.items():
        cs = [c for c in INRUSH_CASES if INRUSH_CASES[c][0] == fk]
        worst = max(out[f"c{c}"]["i2t_10ms"] for c in INRUSH_CASES)   # compare every case with this fuse type
        real = max(out[f"c{c}"]["i2t_10ms"] for c in (1, 2, 3, 5, 7, 8))
        check("11", f"Inrush I2t (first 10 ms) vs {f['name']} melting I2t, single switch-on",
              f"cases 1-8: {i2t} A2s; worst {worst:.3f} A2s = {100*worst/f['i2t']:.0f} % of {f['i2t']} A2s",
              f"< {f['i2t']} A2s nominal melting I2t ({f['src']})", worst < f["i2t"])
        check("11", f"Inrush I2t vs {f['name']}, 1,000 switch-ons (pulse derating)",
              f"realistic cases (1-3, 5, 7, 8) up to {real:.3f} A2s = {100*real/f['i2t']:.0f} %; bounding cases 4/6 "
              f"{out['c4']['i2t_10ms']:.3f} / {out['c6']['i2t_10ms']:.3f} A2s = {100*out['c4']['i2t_10ms']/f['i2t']:.0f} / "
              f"{100*out['c6']['i2t_10ms']/f['i2t']:.0f} %",
              f"<= {PULSE_1000*100:.0f} % of melting I2t = {PULSE_1000*f['i2t']:.3f} A2s (Littelfuse pulse-cycle chart, 1,000 pulses)",
              real <= PULSE_1000 * f["i2t"],
              note=("bounding cases also pass" if max(out['c4']['i2t_10ms'], out['c6']['i2t_10ms']) <= PULSE_1000 * f["i2t"]
                    else "the 1 mohm-ESR / 0.05 ohm bounding cases exceed it - only if the real ESRs are far below the assumed values"))
    s = max(m["i_fuse_max_after_20ms"] for m in out.values())
    s_norm = max(out[f"c{c}"]["i_fuse_max_after_20ms"] for c in (1, 2, 3, 5, 7))
    check("11", "Fuse current during the fan start surge (after 20 ms)",
          f"{s_norm:.2f} A max without the servo; {out['c8']['i_fuse_max_after_20ms']:.2f} A with the servo moving (case 8)",
          "< 1 A rating (IEC 60127: no opening below 1.5 x In for >= 1 h, F and T)", s < 1.0,
          note="fan surge assumed 2 x 0.33 A decaying in 0.3 s - measure the real start current")
    for c, lab in ((2, "nominal (12.0 V adapter, 1N5822 typ, F, 1 x LM2596)"), (3, "nominal with LM2596 #2 (servo idle)"),
                   (8, "worst (11.4 V / 0.3 ohm adapter, holder 20 mohm, 1N5822 max VF, SW1 50 mohm, servo moving)")):
        m = out[f"c{c}"]
        check("11", f"Fan-node voltage (12V_FAN, after D1, SW1 and the INA219 shunt) at 0.33 A, {lab}",
              f"{m['v_fan_2s']:.3f} V at {m['i_fan_2s']:.3f} A (D1 {m['v_diode_2s']:.3f} V; 12V_SW {m['v_sw_2s']:.3f} V); "
              f"minimum during the start surge {m['v_fan_min_after_20ms']:.3f} V",
              f"> {FAN_NO12V_V:.1f} V (firmware NO_12V threshold on the INA219 bus voltage)",
              m["v_fan_min_after_20ms"] > FAN_NO12V_V,
              note=f"margin {m['v_fan_min_after_20ms'] - FAN_NO12V_V:.2f} V during the surge, {m['v_fan_2s'] - FAN_NO12V_V:.2f} V steady; "
                   f"{100*(12 - m['v_fan_2s'])/12:.1f} % below the fan's 12 V typical voltage (start-up voltage 3.3 V)")
    vmax = max(m["v_sw_max"] for m in out.values())
    check("11", "12V_SW overshoot at switch-on", f"{vmax:.3f} V max", "<= 25 V (C1 Rubycon 25 V rating)", vmax <= 25)

    fig, ax = plt.subplots(2, 2, figsize=(12, 8.8))
    for k, (c, (fk, lab)) in enumerate(INRUSH_CASES.items()):
        p = plots[k]
        t = p.scale
        sel = t <= 3e-3
        ax[0, 0].plot(t[sel] * 1e3, p["i(ifuse)"][sel], color=C[k], label=f"{c}: {lab}")
        ax[0, 1].plot(t, p["i(ifuse)"], color=C[k])
        pos = t > 0
        ax[1, 0].semilogx(t[pos], p["i(i2t)"][pos], color=C[k])
    ax[0, 0].set_xlim(-0.05, 1.5)
    ax[0, 0].set_xlabel("Time after SW1 closes (ms)")
    ax[0, 0].set_ylabel("Current through F1 (A)")
    ax[0, 0].set_title("Capacitor inrush, first 1.5 ms")
    ax[0, 1].set_ylim(0, 1.2)
    ax[0, 1].set_xlabel("Time after SW1 closes (s)")
    ax[0, 1].set_ylabel("Current through F1 (A)")
    ax[0, 1].set_title("Fan start surge (assumed 2 x 0.33 A, 0.3 s), 0-2 s")
    hline(ax[0, 1], 1.0, "1 A fuse rating")
    for fk, f in FUSES.items():
        hline(ax[1, 0], f["i2t"], f"{fk}: melting I2t {f['i2t']} A2s", side="left")
        hline(ax[1, 0], PULSE_1000 * f["i2t"], f"{fk}: 38 % (1,000 switch-ons)", side="left", ls=(0, (1, 2)))
    ax[1, 0].set_yscale("log")
    ax[1, 0].set_ylim(1e-3, 20)
    ax[1, 0].set_xlim(1e-6, 2)
    ax[1, 0].set_xlabel("Time after SW1 closes (s), log scale")
    ax[1, 0].set_ylabel("Running I2t through F1 (A2 s)")
    ax[1, 0].set_title("I2t vs time (after ~10 ms it is the steady load, not inrush)")
    p = plots[1]
    t = p.scale
    sel = t <= 3e-3
    for node, col, lab in (("v(n2)", C[4], "DC jack / holder input"), ("v(fused)", C[0], "12V_FUSED (after F1)"),
                           ("v(prot)", C[1], "12V_PROT (after D1)"), ("v(sw12)", C[2], "12V_SW (C1, LM2596)"),
                           ("v(fan12k)", C[3], "12V_FAN (after INA219 shunt)")):
        ax[1, 1].plot(t[sel] * 1e3, p[node][sel], color=col, label=lab)
    ax[1, 1].set_xlabel("Time after SW1 closes (ms)")
    ax[1, 1].set_ylabel("Voltage (V)")
    ax[1, 1].set_title("Rail voltages, case 2 (F, 1 x 680 uF, 1N5822)")
    ax[1, 1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=8)
    h, lab = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=2, fontsize=8)
    fig.suptitle("Power path: RIVER FOX 12 V adapter, PCB 5x20 holder + 1 A fuse (F or T), 1N5822, KCD1-101, C1 100 uF, LM2596 Cin, fan", y=1.0)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, "11_power_inrush.png")


# ================================================================== deck 08
def deck08(R, sim_flat):
    res = power_budget.compute(sim_flat)
    (OUT / "08_power_budget.txt").write_text(power_budget.table_text(res), encoding="utf-8")
    R["08"] = res
    for k, v in res["scenarios"].items():
        check("08", f"12 V rail after F1, {k}",
              f"{v['i12V_total_mA']:.0f} mA ({v['fuse_load_pct']:.0f} % of the 1 A fuse, {v['adapter_load_pct']:.0f} % of the 2 A adapter)",
              "<= 750 mA (75 % of fuse rating) and <= 2 A adapter", v["below_derated_fuse"] and v["i12V_total_mA"] <= 2000)
    rs = res["rail_sums"]
    check("08", "5V_AUX (LM2596 #1) load", f"{rs['5V']['typ_mA']:.1f} mA typ / {rs['5V']['max_mA']:.1f} mA max",
          "<= 3 A (LM2596) - info; backlight dominates", rs["5V"]["max_mA"] <= 3000,
          note=f"worst input power {res['lm2596_1_worst_input_W']:.2f} W (used in deck 11)")
    u = res["usb_total_mA"]
    check("08", "Laptop USB port: 3V3 rail + USB-UART + regulator",
          f"3V3 {rs['3V3']['typ_mA']:.1f} / {rs['3V3']['max_mA']:.1f} mA; USB total {u['typ']:.0f} / {u['max']:.0f} mA (typ / max)",
          "<= 500 mA (USB 2.0 port)", u["max"] <= res["usb_limit_mA"])
    c11 = R.get("11", {}).get("cases", {})
    surge = max((m["i_fan_branch_max_after_20ms"] for m in c11.values()), default=float("nan"))
    check("08", "INA219 range as configured by the firmware (ina219.begin(): PGA /8, +/-320 mV, 0.1 ohm)",
          f"fan 0.33 A -> {res['fan_shunt_mV']:.0f} mV of 320 mV; fan start surge {surge:.2f} A (deck 11)",
          "<= 3.2 A full scale", 0.33 <= res["ina219_range_A"] and surge <= res["ina219_range_A"],
          note="current LSB 0.1 mA (Adafruit 32 V / 2 A calibration); the us-long charging spike of the fan's "
               "assumed 4.7 uF input capacitance exceeds 3.2 A but is far shorter than one 532 us conversion")
    st = res["scenarios"]["servo stalled (LM2596 #2)"]["i12V_total_mA"] + 330
    check("08", "Worst combination: servo stalled + fan start surge (+0.33 A)", f"{st:.0f} mA through F1",
          "< 1000 mA (fuse rating, no opening region)", st < 1000,
          note="short event; a stalled SG90 on LM2596 #2 is an assumed 700 mA")

    fig, ax = plt.subplots(figsize=(9, 3.6))
    names = list(res["scenarios"].keys())
    vals = [res["scenarios"][n]["i12V_total_mA"] for n in names]
    ax.barh(names, vals, color=C[0], height=0.55)
    for y, v in enumerate(vals):
        ax.text(v + 12, y, f"{v:.0f} mA", va="center", fontsize=8.5, color=INK)
    ax.set_axisbelow(True)
    ax.axvline(1000, color=C[7], lw=1.2)
    ax.text(1000, 0.99, " 1 A fuse", transform=ax.get_xaxis_transform(), fontsize=8, color=INK2, va="top")
    ax.axvline(750, color=MUTED, lw=1.0, ls=(0, (4, 3)))
    ax.text(750, 0.99, "75 % of rating ", transform=ax.get_xaxis_transform(), fontsize=8, color=INK2, va="top", ha="right")
    ax.invert_yaxis()
    ax.set_xlim(0, 1100)
    ax.set_xlabel("12 V input current after F1 (mA)")
    ax.grid(axis="y", visible=False)
    ax.set_title("12 V rail: fan (rated) + heated probe + LM2596 input(s), by scenario")
    save(fig, "08_power_budget_12V.png")


# ================================================================== decks 09/10 vs LTspice
def _interp_at(p, name, t0):
    t = np.abs(p.scale)
    return float(np.interp(t0, t, p[name]))


def _lt_results(folder: Path, source: str) -> dict:
    """Read LTspice results (fan + heated-probe decks) from a folder with .log / .raw files."""
    out = {"source": source, "folder": str(folder)}
    fan_log, fan_raw = folder / "fan_pwm_interface.log", folder / "fan_pwm_interface.raw"
    heat_raw, heat_log = folder / "heated_probe_limits.raw", folder / "heated_probe_limits.log"
    if fan_log.exists():
        lt = read_text_any(fan_log)
        m = re.search(r"^(LTspice [^\n]*?) for", lt, re.M)
        out["version"] = m.group(1) if m else "unknown"
        meas = {}
        for k in ("pwm_low", "pwm_high", "gpio_current"):
            mm = re.search(rf"^{k}: .*?=([-+0-9.eE]+)", lt, re.M)
            if mm:
                meas[k] = float(mm.group(1))
        out["fan_meas_from_log"] = meas
        if re.search(r"SQLite exception", lt):
            out["log_note"] = ("LTspice could not store its .meas results (SQLite exception; LTspice 26 fails on the "
                               "apostrophe in the folder path) - values taken from the .raw file instead")
    if fan_raw.exists():
        lp = read_raw(fan_raw)[0]
        out["fan_raw"] = lp
        out["fan_meas_from_raw"] = {"pwm_low": _interp_at(lp, "v(pwm)", 10e-6), "pwm_high": _interp_at(lp, "v(pwm)", 30e-6),
                                    "gpio_current": _interp_at(lp, "i(rbase)", 10e-6)}
    if heat_raw.exists():
        p = read_raw(heat_raw)[0]
        lt = {}
        for i, rt in enumerate(p.scale):
            key = "1e12" if rt > 1e11 else f"{rt:.0f}"
            lt[key] = {"adc_voltage": float(p["v(adc)"][i]), "bead_power_from_raw": float(p["v(heat)"][i] ** 2 / rt)}
        out["heat_raw"] = lt
    if heat_log.exists():
        lt = read_text_any(heat_log)
        m1 = re.search(r"^adc_voltage: V\(adc\)=([-+0-9.eE]+)", lt, re.M)
        m2 = re.search(r"^bead_power: .*?=([-+0-9.eE]+)", lt, re.M)
        if m1 and m2:
            out["heat_log_last_step"] = {"adc_voltage": float(m1.group(1)), "bead_power": float(m2.group(1))}
    return out


def ltspice_compare(R, lt_sets: list[dict]):
    ng = {}
    txt = (OUT / "09_ltspice_fan_pwm_interface_rerun.log").read_text(encoding="latin-1")
    ngp = {m.group(1): float(m.group(2)) for m in re.finditer(r"^c_(\w+) = ([-+0-9.eE]+)", txt, re.M)}
    ng_fan_res = read_results(OUT / "09_ltspice_fan_pwm_interface_rerun.log")
    ng["fan"] = {k: ngp.get(k, ng_fan_res.get(f"ltfan.{k}")) for k in ("pwm_low", "pwm_high", "gpio_current")}
    txt = (OUT / "10_ltspice_heated_probe_rerun.log").read_text(encoding="latin-1")
    vals = re.findall(r"^v\(adc\) = ([-+0-9.eE]+)\s*\nbead_power = ([-+0-9.eE]+)", txt, re.M)
    ng["heat"] = {rt: {"adc_voltage": float(va), "bead_power": float(pb)}
                  for rt, (va, pb) in zip(("100", "1000", "4700", "10000", "100000", "1e12"), vals)}
    npl = read_raw(OUT / "09_ltspice_fan_pwm_interface_rerun.raw")[0]
    out = {"ngspice": ng, "ltspice": []}
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(npl.scale * 1e6, npl["v(pwm)"], color=C[1], ls=(0, (4, 3)), lw=1.4, label="ngspice-47 re-run (deck 09)", zorder=3)
    for k, lt in enumerate(lt_sets):
        tag = lt["source"]
        rec = {kk: v for kk, v in lt.items() if kk != "fan_raw"}
        fan = lt.get("fan_meas_from_log") or lt.get("fan_meas_from_raw")
        if fan and all(kk in fan for kk in ("pwm_low", "pwm_high", "gpio_current")):
            for kk in ("pwm_low", "pwm_high", "gpio_current"):
                a, b2 = fan[kk], ng["fan"][kk]
                check("09", f"Old fan deck {kk}: {tag}", f"LTspice {a:.6g} vs ngspice {b2:.6g}", "relative difference < 0.1 %",
                      abs(a - b2) <= 1e-3 * abs(a),
                      note="from the LTspice .log" if lt.get("fan_meas_from_log") else "from the LTspice .raw (log has no .meas lines)")
        if "fan_raw" in lt:
            lp = lt["fan_raw"]
            tg = np.linspace(0, 240e-6, 240001)
            a = np.interp(tg, np.abs(lp.scale), lp["v(pwm)"])
            bb = np.interp(tg, npl.scale, npl["v(pwm)"])
            d = np.abs(a - bb)
            rec["waveform_max_abs_diff_V"] = float(d.max())
            rec["waveform_p99_abs_diff_V"] = float(np.percentile(d, 99))
            check("09", f"Old fan deck V(pwm) waveform 0-240 us: {tag}",
                  f"99 % of points within {rec['waveform_p99_abs_diff_V']*1e3:.2f} mV; max {d.max():.2f} V (on a switching edge)",
                  "99th percentile < 5 mV", rec["waveform_p99_abs_diff_V"] < 5e-3)
            ax.plot(np.abs(lp.scale) * 1e6, lp["v(pwm)"], color=C[0 if k == 0 else 2], lw=1.6 if k == 0 else 1.0,
                    label=f"LTspice {lt.get('version', '')} ({tag})")
        if "heat_raw" in lt:
            worst = max(abs(lt["heat_raw"][kk]["adc_voltage"] - ng["heat"][kk]["adc_voltage"]) for kk in ng["heat"])
            rec["heat_max_abs_diff_V"] = worst
            check("10", f"Old heated-probe deck, V(adc) at 6 RT steps: {tag}", f"max |LTspice - ngspice| = {worst:.1e} V",
                  "< 1 uV", worst < 1e-6)
        out["ltspice"].append(rec)
    ax.set_xlim(0, 120)
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("V(pwm) (V)")
    ax.set_title("Old LTspice fan deck (generic NPN, 5.25 V / 1050 ohm): LTspice vs ngspice, collector voltage")
    ax.legend(loc="center right", fontsize=8)
    save(fig, "09_ltspice_vs_ngspice_fan.png")
    R["09_10"] = out


def run_ltspice_decks(args) -> tuple[list[dict], dict]:
    """Run the two original LTspice decks with LTspice if available; always add the stored reference set."""
    info = {}
    sets = []
    ref = Path(args.ltspice_ref or os.environ.get("LTSPICE_REF_DIR") or LTSPICE_REF)
    if not args.no_ltspice and not args.no_sim:
        exe, tried = find_ltspice(args.ltspice)
        if exe is None:
            info["ltspice_run"] = "LTspice not found (tried: " + "; ".join(tried) + ") - using the stored results only"
        else:
            info["ltspice_exe"] = str(exe)
            for deck in ("fan_pwm_interface.cir", "heated_probe_limits.cir"):
                p = run_ltspice(exe, LTSPICE_DECKS / deck, LTSPICE_RUN)
                info[f"ltspice_rc_{deck}"] = p.returncode
            sets.append(_lt_results(LTSPICE_RUN, "fresh LTspice run"))
    elif (LTSPICE_RUN / "fan_pwm_interface.raw").exists():
        sets.append(_lt_results(LTSPICE_RUN, "earlier LTspice run (out/ltspice)"))
    if (ref / "fan_pwm_interface.log").exists():
        sets.append(_lt_results(ref, "stored LTspice 26.1.1 hand-off results"))
    else:
        info["ltspice_ref"] = f"stored LTspice results not found in {ref}"
    for s in sets:
        if "log_note" in s:
            info.setdefault("notes", []).append(f"{s['source']}: {s['log_note']}")
    print("  LTspice:", info.get("ltspice_exe", info.get("ltspice_run", "skipped")))
    return sets, info


# ================================================================== main
def flatten(d, prefix=""):
    items = {}
    if isinstance(d, dict):
        for k, v in d.items():
            items.update(flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(d, (list, tuple)) and d and not isinstance(d[0], dict):
        items[prefix] = d
    elif isinstance(d, list):
        for i, v in enumerate(d):
            items.update(flatten(v, f"{prefix}[{i}]"))
    else:
        items[prefix] = d
    return items


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ngspice", type=Path, default=None, help="ngspice console executable (else $NGSPICE_CON, known places, PATH)")
    ap.add_argument("--ltspice", type=Path, default=None, help="LTspice executable (else $LTSPICE_EXE, known places)")
    ap.add_argument("--ltspice-ref", type=Path, default=None, help="folder with the stored LTspice results")
    ap.add_argument("--no-ltspice", action="store_true", help="do not run LTspice")
    ap.add_argument("--no-sim", action="store_true", help="only re-process existing out/ files")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    PLOTS.mkdir(exist_ok=True)
    R: dict = {"run_date": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not a.no_sim:
        try:
            ng = find_ngspice(a.ngspice)
        except FileNotFoundError as e:
            sys.exit(str(e))
        R["ngspice_exe"] = str(ng)
        R["ngspice_version"] = ngspice_version(ng)
        print("Running decks with", R["ngspice_version"], "from", ng)
        R["sim_status"] = simulate(ng)
    else:
        missing = [f"out/{n}.{ext}" for n in DECK_ORDER for ext in ("log", "raw")
                   if not (OUT / f"{n}.{ext}").exists() and not (n.startswith("10_") and ext == "raw")]
        if missing:
            sys.exit("--no-sim needs the outputs of an earlier run, missing: " + ", ".join(missing)
                     + "\n(the hand-over package ships without the large .raw files) - run without --no-sim.")
    sim_flat = {}
    for name in DECK_ORDER:
        if (OUT / f"{name}.log").exists():
            sim_flat.update(read_results(OUT / f"{name}.log"))
    for fn in (deck01, deck02, deck03, deck04, deck05, deck06, deck07, deck11):
        print("Post-processing", fn.__name__)
        fn(R)
    deck08(R, sim_flat)
    lt_sets, R["ltspice_info"] = run_ltspice_decks(a)
    ltspice_compare(R, lt_sets)
    R["checks"] = CHECKS

    def default(o):
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, np.bool_):
            return bool(o)
        return str(o)
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=default), encoding="utf-8")
    lines = [f"ENR206 SPICE key numbers - generated by run_all.py on {R['run_date']}",
             f"ngspice: {R.get('ngspice_version', 'not re-run (--no-sim)')}",
             f"LTspice: {R['ltspice_info'].get('ltspice_exe', R['ltspice_info'].get('ltspice_run', 'not run'))}", ""]
    lines.append("CHECKS")
    for c in CHECKS:
        lines.append(f"[{c['status']:>8s}] {c['deck']} {c['item']}: {c['value']}  (criterion {c['criterion']})"
                     + (f"  -- {c['note']}" if c["note"] else ""))
    lines.append("")
    lines.append("ALL DERIVED VALUES")
    for k, v in flatten({k: v for k, v in R.items() if k not in ("checks",)}).items():
        if isinstance(v, float):
            v = f"{v:.6g}"
        lines.append(f"{k} = {v}")
    (OUT / "key_numbers.txt").write_text("\n".join(lines), encoding="utf-8")
    n_pass = sum(c["status"] == "PASS" for c in CHECKS)
    n_fail = sum(c["status"] == "FAIL" for c in CHECKS)
    print("\n".join(lines[:4 + len(CHECKS) + 1]))
    print(f"\n{n_pass} PASS, {n_fail} FAIL, {len(CHECKS) - n_pass - n_fail} INFO/HOLD")


if __name__ == "__main__":
    main()
