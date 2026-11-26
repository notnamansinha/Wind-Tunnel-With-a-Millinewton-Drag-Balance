"""Find fan-off / fan-on segments in a long_log.py file and compute bracketed drag and airspeed.
python brackets.py <tag> [K_counts_per_N] [settle_s]
Uses raw hx_raw counts (independent of any tare the firmware did) and raw p1 - p2."""
import glob, math, statistics as st, sys

HDR = "millis,duty_cmd_pct,rpm,tach_hz,hx_raw,force_N_or_NA,p_Pa,T_bmp_C,T_ntc_C,v_heat_mV,fan_V,fan_mA,fan_mW,rho,acc_rms_g,status_flags,p_test_Pa,dp_Pa,v_dp_mps".split(",")
I = {n: i for i, n in enumerate(HDR)}


def load(tag):
    f = sorted(glob.glob("logs/*_final_%s.txt" % tag))[-1]
    R, notes = [], []
    for l in open(f, encoding="utf-8", errors="replace"):
        l = l.rstrip("\n")
        if l.startswith("# PC"):
            notes.append(l)
            continue
        if "|" not in l:
            continue
        t, c = l.split("|", 1)
        if c.startswith("#"):
            notes.append("%s %s" % (t, c))
            continue
        p = c.split(",")
        if len(p) != len(HDR) or not p[0].isdigit():
            continue
        try:
            R.append((float(t), float(p[I["rpm"]]), float(p[I["hx_raw"]]) if p[I["hx_raw"]] != "NA" else math.nan,
                      float(p[I["p_Pa"]]), float(p[I["p_test_Pa"]]), float(p[I["T_bmp_C"]]), float(p[I["acc_rms_g"]]) if p[I["acc_rms_g"]] != "NA" else math.nan))
        except ValueError:
            pass
    return f, R, notes


def segments(R, settle):
    segs, cur = [], None
    for r in R:
        st_ = "on" if r[1] > 2500 else ("off" if r[1] < 1 else "trans")
        if cur is None or st_ != cur["state"]:
            cur = {"state": st_, "rows": []}
            segs.append(cur)
        cur["rows"].append(r)
    out = []
    for s in segs:
        if s["state"] == "trans":
            continue
        t0 = s["rows"][0][0]
        use = [r for r in s["rows"] if r[0] - t0 >= settle and not math.isnan(r[2])]
        if len(use) < 50:
            continue
        hx = [r[2] for r in use]
        out.append({"state": s["state"], "t0": t0, "t1": s["rows"][-1][0], "n": len(use),
                    "hx": st.fmean(hx), "hx_sd": st.stdev(hx), "p1": st.fmean(r[3] for r in use),
                    "p2": st.fmean(r[4] for r in use), "dp": st.fmean(r[3] - r[4] for r in use),
                    "T": st.fmean(r[5] for r in use), "rpm": st.fmean(r[1] for r in use),
                    "acc": st.fmean(r[6] for r in use if not math.isnan(r[6])) * 1000})
    return out


def main():
    tag = sys.argv[1]
    K = float(sys.argv[2]) if len(sys.argv) > 2 else -293800.0
    settle = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
    f, R, notes = load(tag)
    print(f, "%d rows" % len(R))
    for n in notes:
        if "DROP" in n or "tare" in n or "port open" in n or "SAFE" in n:
            print("  note:", n)
    S = segments(R, settle)
    for s in S:
        print("  %-3s %6.0f-%6.0f s  n %4d  rpm %5.0f  hx %9.0f (sd %4.0f)  p1 %9.1f  p2 %9.1f  p1-p2 %8.1f  acc %5.1f mg" % (
            s["state"], s["t0"], s["t1"], s["n"], s["rpm"], s["hx"], s["hx_sd"], s["p1"], s["p2"], s["dp"], s["acc"]))
    drags, dps, p2s = [], [], []
    for i, s in enumerate(S):
        if s["state"] != "on" or i == 0 or i == len(S) - 1:
            continue
        a, b = S[i - 1], S[i + 1]
        if a["state"] != "off" or b["state"] != "off":
            continue
        off_hx = (a["hx"] + b["hx"]) / 2
        F = (s["hx"] - off_hx) / K * 1000
        ddp = s["dp"] - (a["dp"] + b["dp"]) / 2
        dp2 = s["p2"] - (a["p2"] + b["p2"]) / 2
        rho = s["p1"] / (287.05 * (s["T"] + 273.15))
        v = math.sqrt(2 * ddp / (rho * 1.05)) if ddp > 0 else float("nan")
        drags.append(F); dps.append(ddp); p2s.append(dp2)
        print("  bracket %d: drag %.2f mN  | dp %+.1f Pa -> v %.2f m/s (rho %.3f) | p2 change %+.1f Pa | off-zero step %.0f counts" % (
            len(drags), F, ddp, v, rho, dp2, b["hx"] - a["hx"]))
    if drags:
        m = st.fmean(drags); sd = st.stdev(drags) if len(drags) > 1 else 0
        mdp = st.fmean(dps)
        rho = S[0]["p1"] / (287.05 * (S[0]["T"] + 273.15))
        v = math.sqrt(2 * mdp / (rho * 1.05)) if mdp > 0 else float("nan")
        q = 0.5 * rho * v * v
        print("SUMMARY: %d brackets  drag %.2f +- %.2f mN (sd %.1f %%)  dp %.1f +- %.1f Pa  v %.2f m/s  q %.1f Pa  p2 drop %.1f Pa" % (
            len(drags), m, sd, 100 * sd / m if m else 0, mdp, st.stdev(dps) if len(dps) > 1 else 0, v, q, st.fmean(p2s)))


if __name__ == "__main__":
    main()
