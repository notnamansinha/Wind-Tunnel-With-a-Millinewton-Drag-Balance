"""Read the bench logs of the ENR206 wind tunnel and reduce them.

Every log line from the final firmware looks like
    <PC time s>|millis,duty,rpm,tach_hz,hx_raw,force,p_Pa,T_bmp,T_ntc,v_heat,fan_V,fan_mA,fan_mW,rho,acc_rms_g,flags,p_test_Pa,dp_Pa,v_dp
Lines whose CSV part starts with '#' are firmware or PC notes.

Force is always taken from the raw HX711 counts (hx_raw) so that a tare done by the
firmware in the middle of a run cannot shift the result.
"""
import glob
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
LOGS = os.path.join(ROOT, "05_Firmware_and_Logger", "NEW_BringUp_Tests", "logs")

K_COUNTS_PER_N = -293800.0      # one-point calibration of 15 Nov (cube 1 g on the pulley thread)
A_REF = 144e-6                  # m^2, frontal area of the 12 mm cube (sphere d 13.54 mm has the same)
CD_CUBE_REF = 1.05              # face-on cube, Hoerner (1965)
CD_SPHERE_REF = 0.40            # smooth sphere, Re 4e3 - 1e4, subcritical
V_PER_RPM = 0.00214             # m/s per rpm, as-built speed calibration (17 Nov)

COLS = ("millis,duty,rpm,tach_hz,hx_raw,force,p_Pa,T_bmp,T_ntc,v_heat,fan_V,fan_mA,fan_mW,"
        "rho,acc_g,flags,p_test_Pa,dp_Pa,v_dp").split(",")


def _f(x):
    try:
        return float(x)
    except ValueError:
        return math.nan


def load(tag):
    """Return (path, rows, notes). rows are dicts with t, rpm, hx, p1, p2, T, Tntc, rho, acc."""
    files = sorted(glob.glob(os.path.join(LOGS, "*_final_%s.txt" % tag)))
    if not files:
        raise FileNotFoundError(tag)
    path = files[-1]
    rows, notes = [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if "|" not in line:
            continue
        t, c = line.split("|", 1)
        if c.startswith("#"):
            notes.append((float(t), c))
            continue
        p = c.split(",")
        if len(p) != len(COLS) or not p[0].isdigit():
            continue
        d = dict(zip(COLS, p))
        rows.append({"t": float(t), "rpm": _f(d["rpm"]), "hx": _f(d["hx_raw"]), "p1": _f(d["p_Pa"]),
                     "p2": _f(d["p_test_Pa"]), "T": _f(d["T_bmp"]), "Tntc": _f(d["T_ntc"]),
                     "rho": _f(d["rho"]), "acc": _f(d["acc_g"])})
    return path, rows, notes


def load_wiggle(fname):
    """Bring-up firmware 'wiggle' log: lines 'W,<ms>,<counts>,<flag>'. Returns list of (s, counts)."""
    out = []
    for line in open(os.path.join(LOGS, fname), encoding="utf-8", errors="replace"):
        p = line.strip().split(",")
        if len(p) == 4 and p[0] == "W" and p[3] == "0":
            try:
                out.append((int(p[1]) / 1000.0, int(p[2])))
            except ValueError:
                pass
    return out


def state_of(rpm, on_min=1000.0):
    if math.isnan(rpm):
        return "trans"
    if rpm < 1:
        return "off"
    if rpm >= on_min:
        return "on"
    return "trans"


def _runs(rows, label):
    segs, cur = [], None
    for r in rows:
        s = label(r)
        if cur is None or s != cur["state"]:
            cur = {"state": s, "rows": []}
            segs.append(cur)
        cur["rows"].append(r)
    for s in segs:
        s["t0"], s["t1"] = s["rows"][0]["t"], s["rows"][-1]["t"]
    return segs


def segments(rows, on_min=1000.0, min_len=5.0):
    """Split into runs of constant fan state (off / on / trans).

    Plugging the fan lead in bounces (off, 1 s of rpm, off again, spin-up), so any run
    shorter than `min_len` s is relabelled 'trans' and equal neighbours are merged."""
    segs = _runs(rows, lambda r: state_of(r["rpm"], on_min))
    short = set()
    for s in segs:
        if s["t1"] - s["t0"] < min_len:
            for r in s["rows"]:
                short.add(id(r))
    return _runs(rows, lambda r: "trans" if id(r) in short else state_of(r["rpm"], on_min))


def window_mean(rows, t0, t1, key="hx"):
    v = [r[key] for r in rows if t0 <= r["t"] <= t1 and not math.isnan(r[key])]
    return (st.fmean(v), st.stdev(v), len(v)) if len(v) > 5 else (math.nan, math.nan, len(v))


def steps(rows, before=20.0, settle=15.0, after=20.0, on_min=1000.0, min_n=80):
    """Force step at every fan switch (on->off and off->on).

    The 'before' window is the last `before` s of the old state (the final 1 s skipped);
    the 'after' window starts `settle` s into the new state and lasts `after` s.
    Zero drift between switches cancels because every step uses data <= 55 s apart.
    Returns a list of dicts (t, kind, F_mN, rpm, dp_Pa)."""
    segs = [s for s in segments(rows, on_min) if s["state"] != "trans"]
    merged = []
    for s in segs:          # an off run broken only by a plug-in bounce is one off run
        if merged and merged[-1]["state"] == s["state"]:
            merged[-1]["rows"] += s["rows"]
            merged[-1]["t1"] = s["t1"]
        else:
            merged.append(dict(s, rows=list(s["rows"])))
    segs = merged
    out = []
    for a, b in zip(segs, segs[1:]):
        if a["state"] == b["state"]:
            continue
        ta = (a["t1"] - 1.0 - before, a["t1"] - 1.0)
        tb = (b["t0"] + settle, b["t0"] + settle + after)
        if ta[0] < a["t0"] or tb[1] > b["t1"]:
            continue
        ma, _, na = window_mean(a["rows"], *ta)
        mb, _, nb = window_mean(b["rows"], *tb)
        if na < min_n or nb < min_n:
            continue
        on, off = (a, b) if a["state"] == "on" else (b, a)
        won, woff = (ta, tb) if a["state"] == "on" else (tb, ta)
        m_on = window_mean(on["rows"], *won)[0]
        m_off = window_mean(off["rows"], *woff)[0]
        rpm = st.median([r["rpm"] for r in on["rows"] if won[0] <= r["t"] <= won[1]])
        dp_on = st.fmean([r["p1"] - r["p2"] for r in on["rows"] if won[0] <= r["t"] <= won[1]])
        dp_off = st.fmean([r["p1"] - r["p2"] for r in off["rows"] if woff[0] <= r["t"] <= woff[1]])
        out.append({"t": b["t0"], "kind": "%s->%s" % (a["state"], b["state"]),
                    "F_mN": (m_on - m_off) / K_COUNTS_PER_N * 1000.0, "rpm": rpm, "dp_Pa": dp_on - dp_off})
    return out


def blocks(rows, width=10.0):
    """Means over fixed time blocks: t, rpm, rpm_sd, hx, hx_sd, T, Tntc, acc, n."""
    b = {}
    for r in rows:
        b.setdefault(int(r["t"] // width), []).append(r)
    out = []
    for k in sorted(b):
        rr = b[k]
        hx = [r["hx"] for r in rr if not math.isnan(r["hx"])]
        rp = [r["rpm"] for r in rr if not math.isnan(r["rpm"])]
        if len(hx) < 5 or len(rp) < 5:
            continue
        out.append({"t": (k + 0.5) * width, "rpm": st.fmean(rp), "rpm_sd": st.pstdev(rp),
                    "hx": st.fmean(hx), "hx_sd": st.pstdev(hx), "n": len(hx),
                    "T": st.fmean(r["T"] for r in rr), "Tntc": st.fmean(r["Tntc"] for r in rr),
                    "acc": st.fmean(r["acc"] for r in rr if not math.isnan(r["acc"]))})
    return out


def rho_of(rows):
    v = [r["rho"] for r in rows if not math.isnan(r["rho"])]
    return st.fmean(v)


def mean_sd(v):
    return (st.fmean(v), st.stdev(v) if len(v) > 1 else 0.0)
