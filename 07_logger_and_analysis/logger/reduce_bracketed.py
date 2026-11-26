#!/usr/bin/env python3
"""ENR206 wind tunnel - drag steps from a logged run, by off/on/off bracketing.

The load cell zero drifts slowly (temperature, creep). If every fan-on plateau has a fan-off
segment before AND after it, the zero during the plateau can be estimated from the two off
segments, and a LINEAR drift cancels out:

        delta = mean(on) - zero
        zero  = off_before_mean + (off_after_mean - off_before_mean) * alpha       (--zero interp)
        alpha = (t_on - t_before) / (t_after - t_before)    t_* = mean time of each segment's samples

With symmetric off segments alpha = 0.5 and the zero is simply the mean of the two off means;
--zero mean always uses alpha = 0.5 (exact for linear drift only if the segments are symmetric).

How the file is cut into steps
    1. Data rows are read from the logger's raw CSV (raw_*.csv / replay_*.csv, PC columns are
       ignored) or from a plain firmware capture (CSV lines + '#' lines). The ESP32 time
       (millis) is used. If millis jumps back (ESP32 reset) a new run starts; steps never span
       two runs.
    2. Consecutive rows with the same duty form a segment: duty 0 = fan OFF; duty > 0 = fan ON,
       and the segment continues while the duty stays within --duty-tol of its first value (the
       knob is smoothed but not perfectly constant). Slew ramps become short segments.
    3. The first --settle-s seconds (default 3 s) of EVERY segment are discarded (flow, fan
       and load cell settle after each duty change).
    4. Fan spin-down: after the duty goes to 0 the rotor coasts and still blows air. In an OFF
       segment a row is used only once rpm has been exactly 0 for --off-rpm0-s seconds
       (default 2 s), on top of the settling time. If the rpm column is NA for the whole
       segment, only the settling time applies. The rows dropped for this are counted
       (off_dropped_rpm). A negative --off-rpm0-s switches the rule off (needed for Wokwi runs,
       where the tach is a fixed clock and rpm never reaches 0).
    5. A segment is usable if at least --min-n samples (default 10 = 1 s) are left.
    6. Every usable ON segment whose neighbouring usable segments are both OFF is a step
       (short ramp segments in between are ignored). Others are listed as skipped.

What is averaged
    Force [N] if every used sample of the step carries a calibrated force (force_N_or_NA is a
    number and NO_CAL is clear), otherwise the raw HX711 counts (hx_raw); --quantity forces one.
    ~219000 counts per newton for the 1 kg cell.

Output (CSV, one row per step, and the same as a printed table)
    step, run           step number; ESP32 run (1 = until the first reset)
    t_on_start_s, t_on_end_s   ESP32 time span of the samples averaged in the ON segment
    duty_pct, rpm, fan_mW, rho  means over those ON samples (NA values ignored)
    v_mps               airspeed from --speed-cal at the mean rpm (empty without --speed-cal)
    dp_Pa, v_dp_mps     airspeed pressure step from the BMP280 pair, bracketed like the force
                        (on mean - mean of the two off means), and v = sqrt(2 dp / (rho DP_K)).
                        Empty for R3.1 logs (no pair). This is the MEASURED airspeed for Cd.
    unit                N or counts
    n_on, n_off_before, n_off_after   samples used in each segment
    off_before_mean, on_mean, off_after_mean   segment means
    zero_drift          off_after_mean - off_before_mean (how much the zero moved)
    zero                zero used for this step (see above)
    delta               on_mean - zero  = the drag step
    sd                  standard deviation of the ON samples (sample-to-sample scatter)
    se_noise            noise part of the standard error of delta. Each segment is cut into
                        blocks of --block-s seconds (default 3 s); a segment's standard error is
                        stdev(block means) / sqrt(n_blocks). (10 Hz samples are NOT independent:
                        sd/sqrt(n) would be too small.) Propagated through the zero formula:
                        se_noise^2 = se_on^2 + (1-alpha)^2 se_before^2 + alpha^2 se_after^2.
    se_drift            random-walk part: a zero that wanders (creep, temperature) departs from
                        the straight line between the two off segments. Its rate D is measured
                        from the OFF segments of the whole run (each interior off segment is
                        predicted from its two neighbours; see drift_noise_rate) and gives
                        se_drift^2 = D * gap * alpha * (1 - alpha). Needs >= 3 off segments in
                        a run (>= 2 steps in a row); empty otherwise, and then se = se_noise
                        UNDERESTIMATES the uncertainty if the zero wanders - repeat the step.
    se                  sqrt(se_noise^2 + se_drift^2) = standard error of delta. In simulations
                        with random-walk drift + white noise it matched the true scatter of
                        delta within about +-20 % (test_logger.py checks +-30 %).
    min_blocks          fewest blocks in the three segments (1 = segment shorter than 2 blocks,
                        sd/sqrt(n) used for it - hold each duty longer)
    off_dropped_rpm     off rows (after settling) dropped because the fan was still turning
    The printed summary also gives D and how many off segments it came from.
    Force values are written with 6 decimals, counts with 2.

Usage
    python reduce_bracketed.py ../data/raw_20261105_141500.csv
    python reduce_bracketed.py RAW.csv --speed-cal speed_cal_example.csv --out steps.csv
    python reduce_bracketed.py RAW.csv --settle-s 5 --duty-tol 0.5 --zero mean
    python reduce_bracketed.py replay_wokwi.csv --off-rpm0-s -1     # Wokwi: tach never stops
Best practice: off / on / off / on / ... / off with >= 15 s per segment, so every segment has
several 3 s blocks and the drift rate can be measured.
Default output: <input name>_steps.csv next to the input file.
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

import wind_tunnel_logger as wl

OFF_DUTY_PCT = 0.05       # duty at or below this = fan off (the firmware prints 0.0)
DEFAULT_SETTLE_S = 3.0
DEFAULT_DUTY_TOL = 0.5
DEFAULT_MIN_N = 10
DEFAULT_OFF_RPM0_S = 2.0  # off rows count only after rpm has been 0 this long (fan coasting)
DEFAULT_BLOCK_S = 3.0     # block length for the block-mean standard error

OUTPUT_COLUMNS = [
    "step", "run", "t_on_start_s", "t_on_end_s", "duty_pct", "rpm", "fan_mW", "rho", "v_mps",
    "unit", "n_on", "n_off_before", "n_off_after", "off_before_mean", "on_mean",
    "off_after_mean", "zero_drift", "zero", "delta", "sd", "se_noise", "se_drift", "se",
    "min_blocks", "off_dropped_rpm", "dp_Pa", "v_dp_mps",
]


@dataclass
class Segment:
    run: int
    duty: float                   # duty of the first row
    off: bool
    rows: list = field(default_factory=list)
    usable: list = field(default_factory=list)   # rows after the settling time (+ rpm-0 rule)
    dropped_rpm: int = 0          # OFF rows past the settling time dropped because rpm was not
                                  # yet 0 for off_rpm0_s (fan still coasting)

    @property
    def t_start(self) -> float:
        return self.rows[0]["millis"] / 1000.0


def read_rows(path) -> list[dict]:
    """Data rows (dicts as from wind_tunnel_logger.parse_data_line) from a logger CSV or capture."""
    n_pc = len(wl.PC_COLUMNS)
    n_fw = (len(wl.FIRMWARE_COLUMNS), len(wl.FIRMWARE_COLUMNS_R31))   # current / R3.1 firmware
    rows = []
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split(",")]
        if len(fields) - n_pc in n_fw and not fields[0].isdigit():   # logger file: PC columns first
            fields = fields[n_pc:]
        row = wl.parse_data_line(",".join(fields))
        if row is not None:
            rows.append(row)
    return rows


def _rpm0_filter(rows, hold_s: float):
    """OFF rows that come after rpm has been exactly 0 for >= hold_s (rpm NA breaks the run)."""
    keep, zero_since = [], None
    for r in rows:
        t = r["millis"] / 1000.0
        if r["rpm"] is not None and r["rpm"] == 0:
            if zero_since is None:
                zero_since = t
            if t - zero_since >= hold_s - 1e-9:
                keep.append(r)
        else:
            zero_since = None
    return keep


def split_segments(rows, duty_tol: float = DEFAULT_DUTY_TOL, settle_s: float = DEFAULT_SETTLE_S,
                   off_rpm0_s: float = DEFAULT_OFF_RPM0_S) -> list[Segment]:
    """Cut the rows into constant-duty segments (see module docstring, steps 1-4)."""
    segments: list[Segment] = []
    cur: Segment | None = None
    run = 1
    last_ms = None
    for r in rows:
        if last_ms is not None and r["millis"] < last_ms:
            run += 1
            cur = None
        last_ms = r["millis"]
        d = r["duty_cmd_pct"]
        if d is None:
            cur = None
            continue
        off = d <= OFF_DUTY_PCT
        if (cur is None or off != cur.off or (not off and abs(d - cur.duty) > duty_tol)):
            cur = Segment(run=run, duty=d, off=off)
            segments.append(cur)
        cur.rows.append(r)
    for s in segments:
        t0 = s.t_start
        s.usable = [r for r in s.rows if r["millis"] / 1000.0 >= t0 + settle_s - 1e-9]
        has_rpm = any(r["rpm"] is not None for r in s.rows)
        if s.off and off_rpm0_s >= 0 and has_rpm:        # rpm all NA -> settling time only
            ok = {id(r) for r in _rpm0_filter(s.rows, off_rpm0_s)}
            kept = [r for r in s.usable if id(r) in ok]
            s.dropped_rpm = len(s.usable) - len(kept)
            s.usable = kept
    return segments


def _block_se(pts, block_s: float, slope: float = 0.0):
    """(se, n_blocks): standard error of the mean from the scatter of block means.

    The samples are split into nb = floor(duration / block_s) contiguous blocks of (nearly)
    equal size; se = stdev(block means) / sqrt(nb). Slow drift and correlated noise make
    neighbouring 10 Hz samples alike, so sd/sqrt(n) would be far too optimistic; block means
    a few seconds apart are much closer to independent. `slope` (unit/s) is a linear drift
    removed first: the zero interpolation already corrects it, so it must not count as noise.
    With fewer than 2 blocks the naive sd/sqrt(n) is returned (n_blocks = 1) - such an se is
    too small, treat it with care.
    """
    n = len(pts)
    vals = [v - slope * t for t, v in pts]
    naive = (statistics.stdev(vals) / math.sqrt(n)) if n > 1 else 0.0
    if n < 2 or block_s <= 0:
        return naive, 1
    dt = (pts[-1][0] - pts[0][0]) / (n - 1)
    duration = n * dt
    nb = min(n, int(duration / block_s + 1e-9))
    if nb < 2:
        return naive, 1
    means = []
    for k in range(nb):
        chunk = vals[k * n // nb:(k + 1) * n // nb]
        means.append(statistics.fmean(chunk))
    return statistics.stdev(means) / math.sqrt(nb), nb


def _mean(values):
    vals = [v for v in values if v is not None]
    return statistics.fmean(vals) if vals else None


def _value(row, unit):
    if unit == "N":
        return row["force_N_or_NA"] if wl.is_calibrated(row) else None
    return None if row["hx_raw"] is None else float(row["hx_raw"])


def _seg_stats(rows, unit):
    """n, mean, sd, mean time and the (t, value) points of one segment ('se' added later)."""
    pts = [(r["millis"] / 1000.0, _value(r, unit)) for r in rows]
    pts = [(t, v) for t, v in pts if v is not None]
    n = len(pts)
    if n == 0:
        return {"n": 0}
    vals = [v for _, v in pts]
    mean = statistics.fmean(vals)
    sd = statistics.stdev(vals) if n > 1 else 0.0
    return {"n": n, "mean": mean, "sd": sd, "pts": pts,
            "t": statistics.fmean(t for t, _ in pts), "t0": pts[0][0], "t1": pts[-1][0]}


def _add_block_se(stats, block_s, slope):
    for st in stats:
        st["se"], st["blocks"] = _block_se(st["pts"], block_s, slope)


def bracket_step(before: Segment, on: Segment, after: Segment, unit: str, zero_mode: str = "interp",
                 block_s: float = DEFAULT_BLOCK_S):
    """Statistics of one off/on/off step in `unit` ('N' or 'counts'); None if a segment is empty."""
    b, o, a = (_seg_stats(s.usable, unit) for s in (before, on, after))
    if min(b["n"], o["n"], a["n"]) == 0:
        return None
    slope = (a["mean"] - b["mean"]) / (a["t"] - b["t"]) if a["t"] > b["t"] else 0.0
    _add_block_se((b, o, a), block_s, slope)
    if zero_mode == "mean" or a["t"] == b["t"]:
        alpha = 0.5
    else:
        alpha = (o["t"] - b["t"]) / (a["t"] - b["t"])
    zero = b["mean"] + alpha * (a["mean"] - b["mean"])
    se_zero = math.hypot((1 - alpha) * b["se"], alpha * a["se"])
    se_noise = math.hypot(o["se"], se_zero)
    return {
        "alpha": alpha, "gap_s": a["t"] - b["t"], "se_noise": se_noise,
        "unit": unit, "n_on": o["n"], "n_off_before": b["n"], "n_off_after": a["n"],
        "off_before_mean": b["mean"], "on_mean": o["mean"], "off_after_mean": a["mean"],
        "zero_drift": a["mean"] - b["mean"], "zero": zero, "delta": o["mean"] - zero,
        "sd": o["sd"], "se": se_noise,          # drift term added later in reduce_rows
        "min_blocks": min(b["blocks"], o["blocks"], a["blocks"]),
        "off_dropped_rpm": before.dropped_rpm + after.dropped_rpm,
        "t_on_start_s": o["t0"], "t_on_end_s": o["t1"],
    }


def drift_noise_rate(off_segments, unit, block_s=DEFAULT_BLOCK_S):
    """Random-walk rate D [unit^2/s] of the zero, from a chain of off segments (or None).

    Linear interpolation between two off segments is exact for linear drift, but a zero that
    wanders randomly (creep, temperature) departs from the straight line by a Brownian-bridge
    error of variance D * G * alpha * (1 - alpha) (G = gap between the two off segments,
    alpha = relative position). That error is invisible inside one bracket. It is measured
    here on the OFF segments themselves: each interior off segment k is predicted from its
    neighbours k-1 and k+1; the miss r_k has variance
        D * G_k * beta_k * (1 - beta_k)  +  noise variance of the three segment means
    so D = sum(r_k^2 - noise_k) / sum(G_k beta_k (1 - beta_k)), clamped at >= 0.
    Needs >= 3 off segments in a run (= at least 2 bracketed steps in a row).
    """
    stats = []
    for s in off_segments:
        st = _seg_stats(s.usable, unit)
        if st["n"]:
            stats.append((s.run, st))
    num = den = 0.0
    used = 0
    for (r0, s0), (r1, s1), (r2, s2) in zip(stats, stats[1:], stats[2:]):
        if not (r0 == r1 == r2) or s2["t"] <= s0["t"]:
            continue
        g = s2["t"] - s0["t"]
        _add_block_se((s0, s1, s2), block_s, (s2["mean"] - s0["mean"]) / g)
        beta = (s1["t"] - s0["t"]) / g
        miss = s1["mean"] - (s0["mean"] + beta * (s2["mean"] - s0["mean"]))
        noise = s1["se"] ** 2 + ((1 - beta) * s0["se"]) ** 2 + (beta * s2["se"]) ** 2
        num += miss * miss - noise
        den += g * beta * (1 - beta)
        used += 1
    if used == 0 or den <= 0:
        return None, 0
    return max(0.0, num / den), used


def bracket_dp(before: Segment, on: Segment, after: Segment):
    """Airspeed pressure step [Pa]: mean dp_Pa of the ON segment minus the mean of the two OFF
    segments, so any zero error left in the firmware's dp is removed the same way as the load-cell
    zero. None if a segment has no dp values (R3.1 firmware, second BMP280 missing)."""
    means = []
    for seg in (before, on, after):
        vals = [r.get("dp_Pa") for r in seg.usable if r.get("dp_Pa") is not None]
        if not vals:
            return None
        means.append(sum(vals) / len(vals))
    return means[1] - 0.5 * (means[0] + means[2])


def reduce_rows(rows, settle_s=DEFAULT_SETTLE_S, duty_tol=DEFAULT_DUTY_TOL, min_n=DEFAULT_MIN_N,
                zero_mode="interp", quantity="auto", speed_cal=None,
                off_rpm0_s=DEFAULT_OFF_RPM0_S, block_s=DEFAULT_BLOCK_S):
    """Returns (steps, skipped): steps = list of result dicts (OUTPUT_COLUMNS), skipped = messages."""
    segments = split_segments(rows, duty_tol, settle_s, off_rpm0_s)
    usable = [s for s in segments if len(s.usable) >= min_n]
    steps, skipped = [], []

    def rpm_hint(seg, direction):
        """Explain if the neighbouring off segment was lost to the rpm-0 rule."""
        k = segments.index(seg) + direction
        while 0 <= k < len(segments) and segments[k].run == seg.run and not segments[k].off:
            k += direction
        if 0 <= k < len(segments) and segments[k].off and segments[k].dropped_rpm \
                and len(segments[k].usable) < min_n:
            return (f" (the off segment there was dropped: rpm not 0 for {off_rpm0_s:g} s - fan "
                    f"still coasting, or a fixed tach signal; see --off-rpm0-s)")
        return ""

    for i, seg in enumerate(usable):
        if seg.off:
            continue
        before = usable[i - 1] if i > 0 else None
        after = usable[i + 1] if i + 1 < len(usable) else None
        where = f"run {seg.run}, duty {seg.duty:.1f} % at t = {seg.t_start:.1f} s"
        if before is None or not before.off or before.run != seg.run:
            skipped.append(f"{where}: no fan-off segment before it{rpm_hint(seg, -1)}")
            continue
        if after is None or not after.off or after.run != seg.run:
            skipped.append(f"{where}: no fan-off segment after it{rpm_hint(seg, +1)}")
            continue
        used = before.usable + seg.usable + after.usable
        if quantity == "auto":
            unit = "N" if all(wl.is_calibrated(r) for r in used) else "counts"
        else:
            unit = "N" if quantity == "force" else "counts"
        res = bracket_step(before, seg, after, unit, zero_mode, block_s)
        if res is None or min(res["n_on"], res["n_off_before"], res["n_off_after"]) < min_n:
            skipped.append(f"{where}: fewer than {min_n} valid {unit} samples in a segment")
            continue
        on_rows = seg.usable
        rpm = _mean(r["rpm"] for r in on_rows)
        rho = _mean(r["rho"] for r in on_rows)
        dp = bracket_dp(before, seg, after)
        res.update({
            "step": len(steps) + 1, "run": seg.run,
            "duty_pct": _mean(r["duty_cmd_pct"] for r in on_rows), "rpm": rpm,
            "fan_mW": _mean(r["fan_mW"] for r in on_rows), "rho": rho,
            "v_mps": speed_cal(rpm) if (speed_cal is not None and rpm is not None) else None,
            "dp_Pa": dp, "v_dp_mps": wl.airspeed_from_dp(dp, rho),
        })
        steps.append(res)

    # random-walk part of the zero drift (see drift_noise_rate), one rate per unit and file
    off_chain = [s for s in usable if s.off]
    rates = {}
    for res in steps:
        unit = res["unit"]
        if unit not in rates:
            rates[unit] = drift_noise_rate(off_chain, unit, block_s)
        d_rate, n_used = rates[unit]
        res["drift_rate"] = d_rate
        res["drift_segments"] = n_used
        if d_rate is None:
            res["se_drift"] = None                 # not estimable: se = se_noise only
        else:
            res["se_drift"] = math.sqrt(d_rate * res["gap_s"] * res["alpha"] * (1 - res["alpha"]))
            res["se"] = math.hypot(res["se_noise"], res["se_drift"])
    return steps, skipped


# --------------------------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------------------------
_FORCE_KEYS = {"off_before_mean", "on_mean", "off_after_mean", "zero_drift", "zero", "delta", "sd",
               "se_noise", "se_drift", "se"}


def format_value(key, value, unit="N") -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if key in _FORCE_KEYS:
        return f"{value:.6f}" if unit == "N" else f"{value:.2f}"
    if key in ("t_on_start_s", "t_on_end_s"):
        return f"{value:.1f}"
    if key in ("duty_pct", "rpm"):
        return f"{value:.1f}"
    if key == "fan_mW":
        return f"{value:.0f}"
    if key == "rho":
        return f"{value:.4f}"
    if key in ("v_mps", "v_dp_mps", "dp_Pa"):
        return f"{value:.2f}"
    return str(value)


def write_csv(steps, path):
    path = Path(path)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(OUTPUT_COLUMNS)
        for s in steps:
            w.writerow([format_value(k, s.get(k), s["unit"]) for k in OUTPUT_COLUMNS])
    return path


def format_table(steps) -> str:
    head = (f"{'step':>4} {'run':>3} {'t_on [s]':>13} {'duty%':>6} {'rpm':>7} {'v_dp':>6} {'v_cal':>6} "
            f"{'fan_mW':>7} {'rho':>7} {'n_on':>5} {'n_off':>9} {'delta':>12} {'SD':>11} "
            f"{'SE':>11} {'SE_drift':>11} {'blk':>3} {'rpm_drop':>8}  unit")
    lines = [head, "-" * len(head)]
    for s in steps:
        u = s["unit"]
        fv = lambda k: format_value(k, s.get(k), u) or "NA"   # noqa: E731
        t_span = f"{s['t_on_start_s']:.1f}-{s['t_on_end_s']:.1f}"
        lines.append(
            f"{s['step']:>4} {s['run']:>3} {t_span:>13} {fv('duty_pct'):>6} {fv('rpm'):>7} "
            f"{fv('v_dp_mps'):>6} {fv('v_mps'):>6} {fv('fan_mW'):>7} {fv('rho'):>7} {s['n_on']:>5} "
            f"{str(s['n_off_before']) + '/' + str(s['n_off_after']):>9} {fv('delta'):>12} "
            f"{fv('sd'):>11} {fv('se'):>11} {fv('se_drift'):>11} {s['min_blocks']:>3} "
            f"{s['off_dropped_rpm']:>8}  {u}")
    return "\n".join(lines)


def drift_summary(steps) -> list[str]:
    """One line per unit about the random-walk drift rate used for se_drift."""
    out, seen = [], set()
    for s in steps:
        if s["unit"] in seen:
            continue
        seen.add(s["unit"])
        if s.get("drift_rate") is None:
            out.append(f"zero random-walk rate ({s['unit']}): not estimable (needs >= 3 usable off "
                       f"segments in a run) - se = se_noise only, likely too small if the zero wanders")
        else:
            d = s["drift_rate"]
            txt = f"{d:.3e} N^2/s" if s["unit"] == "N" else f"{d:.3f} counts^2/s"
            out.append(f"zero random-walk rate ({s['unit']}): D = {txt} "
                       f"(from {s['drift_segments']} interior off segment(s))")
    return out


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Drag steps from a wind tunnel log by off/on/off bracketing (removes linear "
                    "zero drift). See the module docstring for the method and output columns.")
    ap.add_argument("raw_csv", type=Path, help="raw_*.csv / replay_*.csv from wind_tunnel_logger.py "
                                               "(or a plain firmware serial capture)")
    ap.add_argument("--out", type=Path, help="output CSV (default: <input>_steps.csv next to the input)")
    ap.add_argument("--settle-s", type=float, default=DEFAULT_SETTLE_S, metavar="S",
                    help="seconds discarded at the start of every segment after a duty change (default 3)")
    ap.add_argument("--duty-tol", type=float, default=DEFAULT_DUTY_TOL, metavar="PCT",
                    help="duty may wander this many %% points within one plateau (default 0.5)")
    ap.add_argument("--min-n", type=int, default=DEFAULT_MIN_N, metavar="N",
                    help="minimum samples left in a segment after settling (default 10 = 1 s)")
    ap.add_argument("--zero", choices=["interp", "mean"], default="interp",
                    help="zero = off means interpolated to the ON segment's mean time (default; "
                         "exact for linear drift) or the plain mean of the two off means")
    ap.add_argument("--quantity", choices=["auto", "force", "counts"], default="auto",
                    help="average force [N] or HX711 counts; auto = force if calibrated (default)")
    ap.add_argument("--off-rpm0-s", type=float, default=DEFAULT_OFF_RPM0_S, metavar="S",
                    help="use an OFF row only after rpm has been 0 for S seconds (fan coasting; "
                         "default 2). rpm all NA -> settling time only. Negative = rule off "
                         "(Wokwi: fixed tach clock)")
    ap.add_argument("--block-s", type=float, default=DEFAULT_BLOCK_S, metavar="S",
                    help="block length for the block-mean standard error (default 3 s)")
    ap.add_argument("--speed-cal", type=Path, metavar="FILE",
                    help="rpm -> airspeed table (same format as wind_tunnel_logger.py --speed-cal)")
    return ap


def main(argv=None) -> int:
    ap = build_arg_parser()
    args = ap.parse_args(argv)
    if args.settle_s < 0 or args.duty_tol < 0 or args.min_n < 2 or args.block_s <= 0:
        ap.error("--settle-s and --duty-tol must be >= 0, --block-s > 0, --min-n >= 2")
    speed_cal = None
    if args.speed_cal is not None:
        try:
            speed_cal = wl.load_speed_cal(args.speed_cal)
        except (OSError, ValueError) as exc:
            print(f"Could not read the speed calibration: {exc}")
            return 1
    try:
        rows = read_rows(args.raw_csv)
    except OSError as exc:
        print(f"Could not read {args.raw_csv}: {exc}")
        return 1
    if not rows:
        print(f"No valid data rows in {args.raw_csv}")
        return 1
    steps, skipped = reduce_rows(rows, args.settle_s, args.duty_tol, args.min_n, args.zero,
                                 args.quantity, speed_cal, args.off_rpm0_s, args.block_s)
    out = args.out or args.raw_csv.with_name(args.raw_csv.stem + "_steps.csv")
    write_csv(steps, out)
    rpm_rule = (f"off rows need rpm = 0 for {args.off_rpm0_s:g} s" if args.off_rpm0_s >= 0
                else "rpm rule off")
    print(f"{args.raw_csv}: {len(rows)} data rows, {len(steps)} bracketed step(s) "
          f"(settle {args.settle_s:g} s, {rpm_rule}, duty tol {args.duty_tol:g} %, "
          f"zero = {args.zero}, SE blocks {args.block_s:g} s)")
    if steps:
        print(format_table(steps))
        dropped = sum(s["off_dropped_rpm"] for s in steps)
        print(f"off rows dropped because the fan was still turning (summed over the steps' "
              f"off segments; a shared off segment counts for both its steps): {dropped}")
        for line in drift_summary(steps):
            print(line)
    elif not skipped:
        print(f"No fan-on plateau with >= {args.min_n} samples after the {args.settle_s:g} s settling "
              f"time (hold each duty longer, or check --duty-tol).")
    for msg in skipped:
        print(f"skipped: {msg}")
    print(f"Saved {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
