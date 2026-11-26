#!/usr/bin/env python3
"""Airspeed from the BMP280 pair (R3.2): what each fan step gives and how well it is resolved.

U5 (0x76) sits in the sealed P10 pod (X 32-66 mm) over a Ø2 mm static tap in the settling-chamber +Y wall (X 57 mm, Z 120 mm:
after the straws, before the J1 screen); U10 (0x77) sits in the sealed balance box, which sees the test-section static
pressure through the Ø8 mm sting hole.

    dp = p_U5 - p_U10 = q_test * (1 - (A_test/A_settle)^2) + losses between the taps = DP_K * q_test
    losses between the taps = J1 turbulence screen + contraction + test-section walls up to the model station (half)

DP_K comes from the 1-D loss model (paper_design.system_losses; the R3.1 air path, which R3.2 keeps apart from the sealed tap and
the dropped exhaust guard - the guard is downstream of both taps, so it does not enter DP_K) for the low / nominal / high cases. The noise model is
an ASSUMPTION until bench test B6: per-reading RMS noise of one BMP280 in the firmware setting (pressure x16, IIR 16,
standby 63 ms) taken as 0.3 Pa; readings are correlated by the IIR filter, so a 30 s mean holds about 9 independent values.
Outputs: airspeed_pair.json / airspeed_pair.md next to this file. Reads measurement_chain.json for the speed per duty step.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "design"))
import paper_design as pd  # noqa: E402

SIGMA_P_PA = 0.3          # ASSUMED RMS noise of one BMP280 reading (datasheet-class figure for x16 + IIR 16); B6 measures it
N_EFF_30S = 9             # independent values in a 30 s mean (IIR 16 at ~9.4 Hz output -> ~1.7 s correlation time)
ZERO_DRIFT_PA = 0.1       # ASSUMED residual zero change between the off segments of one bracket (both sensors at room T)
FLOOR_TAP_BIAS = 0.03     # ASSUMED +-3 % of q: the model's own pressure field at the floor tap 35 mm under it (empty tunnel: 0)
AREA_RATIO = 0.25         # A_test / A_settle = (70 / 140)^2


SIGMA_DP_READING = math.sqrt(2) * SIGMA_P_PA                                       # dp = difference of two sensors
SIGMA_DP_30S = SIGMA_DP_READING / math.sqrt(N_EFF_30S)
SIGMA_BRACKET = math.sqrt(SIGMA_DP_30S ** 2 * 1.5 + ZERO_DRIFT_PA ** 2)           # on mean - mean of two off means + drift


def dp_k(S, v, case):
    """DP_K at test-section speed v for one loss case."""
    a = (S["test_section"]["side_mm"] / 1000) ** 2
    losses, _ = pd.system_losses(S, a * v, case)
    q = 0.5 * pd.RHO * v ** 2
    between = losses["turbulence screen"] + losses["contraction"] + 0.5 * losses["test-section walls"]
    return 1 - AREA_RATIO ** 2 + between / q, between


def point(S, v, case="nominal"):
    """dp and the speed uncertainty of the pair at test-section speed v (m/s); also used by measurement_chain.py."""
    k, between = dp_k(S, v, case)
    q = 0.5 * pd.RHO * v ** 2
    dp = k * q
    k_lo, k_hi = dp_k(S, v, "low")[0], dp_k(S, v, "high")[0]
    k_nom = dp_k(S, v, "nominal")[0]
    sys_k = 0.5 * max(abs(k_lo / k_nom - 1), abs(k_hi / k_nom - 1))   # v ~ 1/sqrt(K): half the relative K spread
    rand_reading = 0.5 * SIGMA_DP_READING / dp
    rand_bracket = 0.5 * SIGMA_BRACKET / dp
    sys_tap = 0.5 * FLOOR_TAP_BIAS
    return {"k": k, "q": q, "dp": dp, "rand_reading": rand_reading, "rand_bracket": rand_bracket, "sys_k": sys_k, "sys_tap": sys_tap,
            "total": math.sqrt(rand_bracket ** 2 + sys_k ** 2 + sys_tap ** 2)}


def cd_line(chain):
    """the full Cd budget with the pair as the speed reference, if measurement_chain.py (R3.2) has already computed it."""
    s = chain.get("speed_summary", {}).get("cube 12", {})
    if s.get("pair_U2_at_4_to_6p3_pct") is None:
        return ""
    return (" With the force, area, density, blockage and calibration terms added (`measurement_chain.md`), the cube's Cd is known to "
            "about +-%.0f %% (k = 2) at 4-6.3 m/s (+-25 %% from %.2f m/s) with the pair as the speed reference." % (
                s["pair_U2_at_4_to_6p3_pct"], s["Cd_within_25pct_pair_V"]))


def main():
    S = pd.design()[0]
    chain = json.loads((HERE / "measurement_chain.json").read_text(encoding="utf-8"))
    rho = pd.RHO
    k_at_5 = {c: dp_k(S, 5.0, c)[0] for c in ("low", "nominal", "high")}
    sigma_dp_reading, sigma_bracket = SIGMA_DP_READING, SIGMA_BRACKET
    rows = []
    for st in chain["steps_by_case"]["nominal"]:
        v = st["V_mps"]["nominal"]
        if v <= 0:
            continue
        pt = point(S, v, "nominal")
        k, q, dp = pt["k"], pt["q"], pt["dp"]
        rand_reading, rand_bracket, sys_k, sys_tap, total = pt["rand_reading"], pt["rand_bracket"], pt["sys_k"], pt["sys_tap"], pt["total"]
        rows.append({"duty_pct": st["duty_pct"], "v_mps": round(v, 3), "q_Pa": round(q, 2), "DP_K": round(k, 4),
                     "dp_Pa": round(dp, 2), "dp_change_vs_prev_Pa": None,
                     "u_v_rand_per_reading_pct": round(100 * rand_reading, 2), "u_v_rand_30s_bracket_pct": round(100 * rand_bracket, 2),
                     "u_v_sys_K_pct": round(100 * sys_k, 2), "u_v_sys_floor_tap_pct": round(100 * sys_tap, 2),
                     "u_v_total_1sigma_pct": round(100 * total, 2)})
    for a, b in zip(rows, rows[1:]):
        b["dp_change_vs_prev_Pa"] = round(b["dp_Pa"] - a["dp_Pa"], 2)
    rows[0]["dp_change_vs_prev_Pa"] = rows[0]["dp_Pa"]
    k_nom_mid = round(dp_k(S, 4.0, "nominal")[0], 2)
    out = {"assumptions": {"sigma_p_one_bmp280_Pa": SIGMA_P_PA, "n_eff_30s": N_EFF_30S, "zero_drift_per_bracket_Pa": ZERO_DRIFT_PA,
                           "floor_tap_bias_of_q": FLOOR_TAP_BIAS, "rho": rho},
           "DP_K_at_5mps": {c: round(x, 4) for c, x in k_at_5.items()}, "DP_K_firmware": k_nom_mid,
           "sigma_dp_per_reading_Pa": round(sigma_dp_reading, 3), "sigma_dp_30s_bracket_Pa": round(sigma_bracket, 3),
           "steps_nominal": rows,
           "sees_every_step": all(r["dp_change_vs_prev_Pa"] >= 3 * sigma_bracket for r in rows)}
    (HERE / "airspeed_pair.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

    L = ["# Airspeed from the BMP280 pair (R3.2) - predicted", "",
         "Generated by `Calibration_and_Data/airspeed_pair.py`. No measured data: the noise figures are ASSUMED until bench test B6.", "",
         "U5 (0x76) in the sealed P10 pod over the Ø2 mm static tap in the settling-chamber +Y wall (tap at X 57 mm, Z 120 mm; pod",
         "X 32-66 mm, its downstream end 7 mm short of the J1 flange); U10 (0x77) in the sealed balance box = test-section static pressure",
         "through the Ø8 mm sting hole. `dp = p_U5 - p_U10 = DP_K * 0.5 rho v^2`.", "",
         "**DP_K** = 1 - (A_test/A_settle)^2 + (J1 screen + contraction + half the test-section wall friction) / q, from the 1-D loss",
         "model (air path as R3.1; the dropped exhaust guard is downstream of both taps):",
         "at 5 m/s %.3f (low) / **%.3f (nominal)** / %.3f (high). The firmware and logger use **DP_K = %.2f**" % (
             k_at_5["low"], k_at_5["nominal"], k_at_5["high"], k_nom_mid),
         "(nominal case, mid-range speed). The high-loss case would read the speed %.1f %% high; the low case %.1f %% low." % (
             100 * (math.sqrt(k_at_5["high"] / k_nom_mid) - 1), 100 * (1 - math.sqrt(k_at_5["low"] / k_nom_mid))), "",
         "Noise (ASSUMED): one BMP280 reading %.1f Pa RMS -> dp %.2f Pa per reading; a 30 s off / on / off bracket %.2f Pa "
         "(incl. %.1f Pa zero drift)." % (SIGMA_P_PA, sigma_dp_reading, sigma_bracket, ZERO_DRIFT_PA), "",
         "| duty % | v [m/s] | dp [Pa] | step change [Pa] | u(v) per reading | u(v) 30 s bracket | u(v) from DP_K | u(v) floor tap | **u(v) total (1 sigma)** |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %d | %.2f | %.2f | %.2f | %.1f %% | %.2f %% | %.1f %% | %.1f %% | **%.1f %%** |" % (
            r["duty_pct"], r["v_mps"], r["dp_Pa"], r["dp_change_vs_prev_Pa"], r["u_v_rand_per_reading_pct"],
            r["u_v_rand_30s_bracket_pct"], r["u_v_sys_K_pct"], r["u_v_sys_floor_tap_pct"], r["u_v_total_1sigma_pct"]))
    L += ["", "Sees every 10 %% duty step (change >= 3 x the 30 s bracket noise): **%s**." % ("yes" if out["sees_every_step"] else "NO"),
          "", "What this means for Cd: u(Cd) from speed = 2 x u(v). At 4-6.3 m/s the pair gives v to about +-%.1f %% (1 sigma), "
          "so Cd to about +-%.0f %% from speed - comparable to or better than a handheld vane anemometer, without one.%s" % (
              max(r["u_v_total_1sigma_pct"] for r in rows if 4 <= r["v_mps"] <= 6.3), 2 * max(r["u_v_total_1sigma_pct"] for r in rows if 4 <= r["v_mps"] <= 6.3),
              cd_line(chain)),
          "", "Checks on the bench (B6 in `Calibration_and_Uncertainty.md`): both sensors side by side with the fan off for 5 min "
          "(noise, offset); fan on/off at 100 %% (dp step ~%.0f Pa); leak check of the pod and the box (squeeze test)." % rows[-1]["dp_Pa"]]
    (HERE / "airspeed_pair.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("DP_K at 5 m/s:", out["DP_K_at_5mps"], "-> firmware", k_nom_mid)
    print("sees every step:", out["sees_every_step"], "; u(v) total at 100 %%: %.1f %%" % rows[-1]["u_v_total_1sigma_pct"])


if __name__ == "__main__":
    main()
