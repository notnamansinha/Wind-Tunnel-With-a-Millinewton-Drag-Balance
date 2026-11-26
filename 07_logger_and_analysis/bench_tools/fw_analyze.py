"""Analyse a final-firmware log: python fw_analyze.py <tag> [block_s]"""
import glob, statistics as st, sys
HDR = "millis,duty_cmd_pct,rpm,tach_hz,hx_raw,force_N_or_NA,p_Pa,T_bmp_C,T_ntc_C,v_heat_mV,fan_V,fan_mA,fan_mW,rho,acc_rms_g,status_flags,p_test_Pa,dp_Pa,v_dp_mps".split(",")
I = {n: i for i, n in enumerate(HDR)}
def rows(tag):
    f = sorted(glob.glob("logs/*_final_%s.txt" % tag))[-1]
    return f, [l.strip().split(",") for l in open(f, errors="replace") if l[:1].isdigit() and l.count(",") == 18]
def col(R, n, k=1.0):
    return [float(r[I[n]]) * k for r in R if r[I[n]] not in ("NA", "")]
if __name__ == "__main__":
    tag = sys.argv[1]; blk = int(float(sys.argv[2]) * 10) if len(sys.argv) > 2 else 600
    f, R = rows(tag)
    print(f, len(R), "rows, %.0f s; status last %s" % (len(R) / 10, R[-1][I["status_flags"]]))
    print(" block   rpm    force_mN  sd     p1-p2     dp_fw   v_fw   acc_mg  T_ntc  T_bmp")
    for k in range(0, len(R), blk):
        S = R[k:k + blk]
        if len(S) < 20: break
        fo = col(S, "force_N_or_NA", 1000)
        p12 = [a - b for a, b in zip(col(S, "p_Pa"), col(S, "p_test_Pa"))]
        dpf = col(S, "dp_Pa"); vf = col(S, "v_dp_mps")
        print("%5.0f s %6.0f  %7.2f  %5.2f  %8.1f  %6.2f  %5.2f  %6.1f  %5.2f  %5.2f" % (
            k / 10, st.fmean(col(S, "rpm")), st.fmean(fo) if fo else float("nan"), st.stdev(fo) if len(fo) > 1 else 0,
            st.fmean(p12), st.fmean(dpf) if dpf else float("nan"), st.fmean(vf) if vf else float("nan"),
            st.fmean(col(S, "acc_rms_g", 1000)), st.fmean(col(S, "T_ntc_C")), st.fmean(col(S, "T_bmp_C"))))
    fo = col(R, "force_N_or_NA", 1000)
    print("ALL: force mean %.2f mN sd %.2f | rpm %.0f sd %.0f | v_fw %.2f" % (st.fmean(fo), st.stdev(fo), st.fmean(col(R, "rpm")), st.stdev(col(R, "rpm")), st.fmean(col(R, "v_dp_mps"))))
