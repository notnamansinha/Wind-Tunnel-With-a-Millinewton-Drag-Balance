#!/usr/bin/env python3
"""Drag from a fan on/off run: the step method, for YOUR logger files.

Usage
    python step_analysis.py data/raw_20261117_115840.csv --cal -293800 --v-per-rpm 0.00201
    python step_analysis.py 20261117_115840_final_D3R1_cube_5brackets.txt --cal -293800 --v-per-rpm 0.00201
    Give it one run at a time: several files are pooled into one mean, so never mix calibration or check runs
    with a drag run.

What it does
  * Reads the CSV written by wind_tunnel_logger.py (columns pc_time_iso, pc_unix_s, then the 19 firmware columns;
    lines starting with '#' are skipped). It also reads our bench logs ('<seconds>|<firmware CSV>').
  * Finds every fan switch from the rpm column (fan ON = rpm >= --on-rpm, OFF = rpm < 1). Plug-in bounce shorter than
    5 s is ignored, so it works when the fan is stopped by pulling its +12 V lead (no PWM needed).
  * For each switch: mean of the raw HX711 counts (hx_raw) over the last 20 s of the old state (the final 1 s skipped)
    and over 20 s starting 15 s into the new state. Drag = (on - off) / cal. Slow zero drift cancels.
    hx_raw is used, not the force column, so a tare in the middle of a run does no harm.
  * Corrupt HX711 words (a loose wire gives values far off) are dropped: more than 6 median absolute deviations
    from the window median.
  * Prints each step, then mean, standard deviation and standard error, the mean fan speed, the air density, and, if you
    give --v-per-rpm, the air speed, dynamic pressure and drag coefficient for --area (mm²).
Needs only Python 3.8+ (no extra packages). Licence: MIT, (c) 2026 Naman Kumar Sinha.
"""
import argparse
import csv
import glob
import math
import statistics as st
import sys

FW_COLS = ["millis", "duty_cmd_pct", "rpm", "tach_hz", "hx_raw", "force_N_or_NA", "p_Pa", "T_bmp_C", "T_ntc_C",
           "v_heat_mV", "fan_V", "fan_mA", "fan_mW", "rho", "acc_rms_g", "status_flags", "p_test_Pa", "dp_Pa", "v_dp_mps"]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def load(path):
    rows = []
    with open(path, encoding="utf-8", errors="replace") as f:
        first = None
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" in line:                                   # bench log: '<t>|<firmware csv>'
                t, c = line.split("|", 1)
                if c.startswith("#"):
                    continue
                p = c.split(",")
                if len(p) != len(FW_COLS) or not p[0].isdigit():
                    continue
                d = dict(zip(FW_COLS, p))
                d["t"] = num(t)
            else:                                             # logger CSV
                p = next(csv.reader([line]))
                if p[0] == "pc_time_iso":
                    continue
                if len(p) != 2 + len(FW_COLS):
                    continue
                d = dict(zip(["pc_time_iso", "pc_unix_s"] + FW_COLS, p))
                if first is None:
                    first = num(d["pc_unix_s"])
                d["t"] = num(d["pc_unix_s"]) - first
            rows.append({"t": d["t"], "rpm": num(d["rpm"]), "hx": num(d["hx_raw"]), "rho": num(d["rho"])})
    return rows


def state(rpm, on_rpm):
    if math.isnan(rpm):
        return "trans"
    if rpm < 1:
        return "off"
    return "on" if rpm >= on_rpm else "trans"


def runs(rows, label):
    out = []
    for r in rows:
        s = label(r)
        if not out or out[-1]["s"] != s:
            out.append({"s": s, "rows": []})
        out[-1]["rows"].append(r)
    for o in out:
        o["t0"], o["t1"] = o["rows"][0]["t"], o["rows"][-1]["t"]
    return out


def segments(rows, on_rpm, min_len=5.0):
    segs = runs(rows, lambda r: state(r["rpm"], on_rpm))
    short = {id(r) for s in segs if s["t1"] - s["t0"] < min_len for r in s["rows"]}
    segs = [s for s in runs(rows, lambda r: "trans" if id(r) in short else state(r["rpm"], on_rpm)) if s["s"] != "trans"]
    merged = []
    for s in segs:                                            # off ... bounce ... off  ->  one off run
        if merged and merged[-1]["s"] == s["s"]:
            merged[-1]["rows"] += s["rows"]
            merged[-1]["t1"] = s["t1"]
        else:
            merged.append(dict(s, rows=list(s["rows"])))
    return merged


def wmean(rows, t0, t1):
    v = [r["hx"] for r in rows if t0 <= r["t"] <= t1 and not math.isnan(r["hx"])]
    if len(v) < 10:
        return math.nan, 0
    med = st.median(v)
    mad = st.median([abs(x - med) for x in v]) or 1.0
    keep = [x for x in v if abs(x - med) <= 6 * 1.4826 * mad]
    return st.fmean(keep), len(keep)


def analyse(rows, cal, before=20.0, settle=15.0, after=20.0, on_rpm=1000.0, min_n=80):
    segs = segments(rows, on_rpm)
    out = []
    for a, b in zip(segs, segs[1:]):
        ta = (a["t1"] - 1.0 - before, a["t1"] - 1.0)
        tb = (b["t0"] + settle, b["t0"] + settle + after)
        if ta[0] < a["t0"] or tb[1] > b["t1"]:
            continue
        ma, na = wmean(a["rows"], *ta)
        mb, nb = wmean(b["rows"], *tb)
        if na < min_n or nb < min_n:
            continue
        m_on, m_off = (ma, mb) if a["s"] == "on" else (mb, ma)
        won = ta if a["s"] == "on" else tb
        src = a if a["s"] == "on" else b
        rpm = st.median([r["rpm"] for r in src["rows"] if won[0] <= r["t"] <= won[1]])
        out.append({"t": b["t0"], "kind": a["s"] + "->" + b["s"], "F_mN": (m_on - m_off) / cal * 1000.0, "rpm": rpm})
    return out


def main():
    ap = argparse.ArgumentParser(description="Drag from fan on/off steps in wind-tunnel logger files.")
    ap.add_argument("files", nargs="+", help="logger CSV files (wildcards allowed)")
    ap.add_argument("--cal", type=float, required=True, help="your calibration factor in counts per newton (e.g. -293800)")
    ap.add_argument("--area", type=float, default=144.0, help="model frontal area in mm² (12 mm cube: 144)")
    ap.add_argument("--v-per-rpm", type=float, default=None, help="air speed per rpm in m/s (ours: 0.00201)")
    ap.add_argument("--on-rpm", type=float, default=1000.0, help="rpm above which the fan counts as on (default 1000)")
    ap.add_argument("--settle", type=float, default=15.0, help="seconds skipped after each switch (default 15)")
    ap.add_argument("--window", type=float, default=20.0, help="averaging window in seconds (default 20)")
    a = ap.parse_args()
    paths = sorted({p for f in a.files for p in glob.glob(f)})
    if not paths:
        sys.exit("no files found")
    allF, allrpm, allrho = [], [], []
    for path in paths:
        rows = load(path)
        S = analyse(rows, a.cal, before=a.window, settle=a.settle, after=a.window, on_rpm=a.on_rpm)
        print("\n%s: %d samples, %d usable steps" % (path, len(rows), len(S)))
        if not rows:
            print("  no readable rows: the file must be a logger CSV (pc_time_iso, pc_unix_s and the 19 firmware columns)"
                  " or a bench log with '<seconds>|<firmware CSV>' lines")
        for k, s in enumerate(S, 1):
            print("  step %2d at %7.1f s  %-8s  drag %7.3f mN   fan %5.0f rpm" % (k, s["t"], s["kind"], s["F_mN"], s["rpm"]))
        allF += [s["F_mN"] for s in S]
        allrpm += [s["rpm"] for s in S]
        allrho += [r["rho"] for r in rows if not math.isnan(r["rho"])]
    if not allF:
        sys.exit("\nno complete steps: check that the file was readable (see above) and that each fan-on and fan-off"
                 " period lasts at least 40 s")
    n = len(allF)
    m = st.fmean(allF)
    sd = st.stdev(allF) if n > 1 else 0.0
    print("\nDrag: %.3f mN  (standard deviation %.3f mN, standard error %.3f mN, n = %d)" % (m, sd, sd / math.sqrt(n), n))
    rpm = st.fmean(allrpm)
    print("Fan speed: %.0f rpm" % rpm)
    if allrho:
        rho = st.fmean(allrho)
        print("Air density: %.4f kg/m^3" % rho)
        if a.v_per_rpm:
            v = a.v_per_rpm * rpm
            q = 0.5 * rho * v * v
            cd = (m / 1000.0) / (q * a.area * 1e-6)
            print("Air speed: %.2f m/s, dynamic pressure %.2f Pa, drag coefficient %.3f (area %.0f mm^2; includes the sting)" % (v, q, cd, a.area))


if __name__ == "__main__":
    main()
