"""ENR206 wind tunnel R3.2 - measurement chain: can every sensor see the change it is meant to see?

For every fan duty 0-100 % (10 % steps) and the low / nominal / high loss cases this chains:
  fan model (paper_design.py: P12 Pro curve, fan laws, PWM map, system losses) -> test-section speed V
  -> drag on the 12 mm cube (Cd 1.05), the 13.54 mm sphere (Cd 0.45) and the Ø2 mm sting alone
  -> owned 1 kg bar cell (rated mV/V from its label, else 1.0) at ~4.3 V HX711 excitation
  -> HX711 counts (gain 128, 10 SPS) + noise (50 nV datasheet + bridge Johnson + fan vibration) + zero drift
  -> 30 s off / on / off bracketing (Monte Carlo of exactly the reduction in Logger/reduce_bracketed.py)
and checks rpm (tach), INA219 mA / mW, ambient NTC (MF58, B 3950), BMP280 density, MPU6050 vibration and
(R3.2) the BMP280 airspeed pair: U5 (0x76) in the sealed P10 pod over the Ø2 mm settling-chamber tap, U10 (0x77) in
the sealed balance box; dp = p_U5 - p_U10 = DP_K q (numbers and noise model from airspeed_pair.py, imported here)
step by step. Pass rule (change request 3b): each quantity's change between adjacent duty steps must be
at least 3 x its resolution or noise; anything else is FLAGGED with the reason.

Every number that is not from a datasheet or the design files is in ASSUMPTIONS with its basis, and the bench
tests in 99_Source_Files/Calibration_and_Data/Calibration_and_Uncertainty.md measure the uncertain ones.

Run:  python measurement_chain.py   -> measurement_chain.json, measurement_chain.md, plots/measurement_chain_*.png
      then python airspeed_pair.py (it reads the speeds per duty step and the Cd budget from measurement_chain.json).
The air-path comparison uses air_path_reference_R3.1.json (made once with
      python measurement_chain.py --make-air-path-reference <R3.1 package>/99_Source_Files/design/tunnel_spec.json).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "design"))
sys.path.insert(0, str(HERE))
import paper_design as pdz  # noqa: E402  (fan curve, loss model, operating point solver)
import airspeed_pair as ap  # noqa: E402  (R3.2 BMP280 pair: DP_K, dp, noise model, u(v))

SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
SZ, CELLS = SPEC["summary"]["sizes"], SPEC["summary"]["cell"]
OUT_PLOTS = HERE / "plots"
G = 9.80665

# ----------------------------------------------------------------------------------------------- inputs
DUTIES = list(range(0, 101, 10))
FAN_STOP_PCT = 6.0                      # firmware FAN_STOP_PCT (duty below this = fan stopped)
RHO_LAB = 1.16                          # kg/m3 for drag: ~1006 hPa, 28 C (Ahmedabad lab); BMP280 measures the real value
NU_LAB = 1.6e-5                         # m2/s at 28 C
MODELS = {"cube 12": {"A": 144e-6, "Cd": 1.05, "D": 0.012}, "sphere 13.54": {"A": 144e-6, "Cd": 0.45, "D": 0.01354}}
MV_PER_V = CELLS.get("rated_mV_per_V") or 1.0
CAP_N = CELLS["capacity_kg"] * G
AVDD = 4.3                              # V: green HX711 module regulator (VBG 1.25 V x (20k + 8.2k) / 8.2k); bridge excitation = AVDD
GAIN = 128
CSV_DT = 0.1                            # s: one HX711 sample per CSV row (10 SPS)
SEG_S, SETTLE_S = 30.0, 3.0             # off / on / off segment length, settling discarded at each start
A_TS = (SZ["A"] / 1000) ** 2

ASSUMPTIONS = {
    "hx711_noise_nV": (50.0, "HX711 datasheet: input noise 50 nV rms at gain 128, 10 SPS"),
    "hx711_noise_80sps_nV": (90.0, "HX711 datasheet: 90 nV rms at 80 SPS"),
    "bridge_ohm": (1000.0, "typical 1 kg bar cell, input / output 1000 Ω (label: measure with a multimeter)"),
    "johnson_bw_hz": (5.0, "noise bandwidth of the 10 SPS output, ~half the data rate"),
    "moving_mass_g": (15.0, "cube ~1 g + sting 1.2 g + P08 ~4 g + effective free-end mass of the cell ~9 g"),
    "vib_x_at_balance_mg_at_3000rpm": (3.0, "ASSUMED drag-direction (X) base vibration at the balance at full speed; the fan imbalance "
                                            "acts mainly in Y/Z (fan axis = X). Measured in bench test B1 (fan-on vs fan-off noise)"),
    "hx711_filter": ("sinc envelope min(1, 10/(pi f))", "10 SPS digital filter, worst case between its 10 Hz-spaced nulls; fan rotation 10-50 Hz"),
    "unsteady_drag_frac": (0.10, "rms unsteady drag / mean drag at the shedding frequency St 0.13 (cube) - filtered like the vibration"),
    "random_walk_counts_per_min": (10.0, "ASSUMED zero wander after a 15 min warm-up: 10 counts rms per minute (random walk); bench test B1 measures it"),
    "thermal_zero_drift_counts_per_s": (0.06, "cell zero TC 0.1 % FS / 10 C (cheap bar cells) x 1 C/h room drift = 215 counts/C x 1/3600 C/s"),
    "sting_tare_interference": (0.05, "1-sigma uncertainty of the sting-alone tare (interference + the 5 mm hidden in the model), as a fraction of the sting drag"),
    "u_V_rel": (0.015, "1-sigma speed uncertainty from the rpm -> m/s calibration against a GOOD reference (hot-wire / pitot + micromanometer, assumed; not in the frozen BOM)"),
    "handheld_anemometer_spec": ("+/-(3 % + 0.1 m/s)", "typical thin-probe handheld anemometer, treated as rectangular (/sqrt 3) - comparison case only (R3.2: no anemometer is bought)"),
    "pair_sigma_p_Pa": (ap.SIGMA_P_PA, "ASSUMED rms noise of one BMP280 reading (x16, IIR 16) for the airspeed pair (airspeed_pair.py); bench test B6 measures it"),
    "pair_n_eff_30s": (ap.N_EFF_30S, "independent dp values in a 30 s mean (IIR 16 at ~9.4 Hz -> ~1.7 s correlation time; airspeed_pair.py)"),
    "pair_zero_drift_Pa": (ap.ZERO_DRIFT_PA, "ASSUMED dp zero change between the two off segments of one bracket (airspeed_pair.py); B6 measures it"),
    "pair_floor_tap_bias": (ap.FLOOR_TAP_BIAS, "ASSUMED +/-3 % of q: the model's own pressure field at the Ø8 mm sting hole 35 mm under it (airspeed_pair.py)"),
    "pair_DP_K_firmware": (1.05, "dp = DP_K q in the firmware and the logger (filled in below from the 1-D loss model)"),
    "blockage_u_rel": (0.012, "solid + wake blockage of the cube (~0.45 % + ~0.8 % velocity -> Cd ~2.4 % high if uncorrected): apply the correction and keep half of it as 1-sigma uncertainty"),
    "fan_bus_V": (11.5, "INA219 bus voltage at the fan, after the 1N5822 (SPICE deck 11 nominal)"),
    "u_area_rel": (0.0096, "printed cube 12 +/- 0.1 mm (rectangular): 2 x 0.1 / 12 / sqrt 3"),
    "u_force_cal_rel": (0.007, "force calibration slope: masses +/- 1 mg on >= 1 g, pulley friction residual after up/down averaging"),
    "bmp280_abs_Pa": (100.0, "BMP280 datasheet absolute accuracy +/- 1 hPa"),
    "bmp280_abs_K": (1.0, "BMP280 datasheet temperature accuracy +/- 1 C (0-65 C)"),
    "bmp280_noise_Pa": (0.2, "BMP280 datasheet rms noise, x16 oversampling + IIR 16 (firmware setting)"),
    "fan_current_A_at_3000": (0.30, "P12 Pro rating 0.33 A; ~0.30 A at the throttled operating point; I ~ I0 + k rpm^3"),
    "fan_current_I0_A": (0.015, "fan electronics / bearing friction share at low speed"),
    "fan_current_stopped_A": (0.008, "fan powered, PWM 0 % (0 rpm mode)"),
    "fan_current_ripple_rel": (0.10, "commutation ripple seen by one 532 us INA219 conversion (rms / mean)"),
    "ina219_lsb_mA": (0.1, "Adafruit 32 V / 2 A calibration: current LSB 0.1 mA"),
    "ina219_power_lsb_mW": (2.0, "power LSB = 20 x current LSB"),
    "fan_rpm_jitter_rel": (0.002, "fan speed jitter, rms of the 1 s tach values"),
    "esp32_adc_noise_mV": (4.0, "ESP32 ADC rms noise per reading (WiFi off); the firmware averages 8 readings per row"),
    "esp32_adc_lsb_mV": (0.76, "12 bit over ~3.1 V (11 dB attenuation)"),
    "ntc_delta_still_mW_per_K": (2.0, "MF58 dissipation constant in still air (datasheet >= 2 mW/C)"),
    "ntc_body_mm": ((1.9, 3.8), "MF58 glass body Ø1.9 x 3.8 mm (DO-35)"),
    "ntc_leads_mW_per_K": (1.5, "heat lost through the two leads (part of the still-air 2 mW/K)"),
    "ntc_recovery": (0.85, "recovery factor of the bead (reads static + 0.85 V^2/2cp)"),
    "mpu_noise_ug_per_rtHz": (400.0, "MPU6050 datasheet accelerometer noise density"),
    "mpu_bw_hz": (113.0, "firmware DLPF 94 Hz -> ~1.2 x equivalent noise bandwidth"),
    "vib_fan_saddle_mg_at_3000rpm": (30.0, "ASSUMED 3-axis rms at the fan saddle at full speed (~1.6 mm/s at 50 Hz); bench test B3 measures it"),
    "room_T_C": (28.0, "lab air temperature"),
}
A_ = {k: v[0] for k, v in ASSUMPTIONS.items()}


def r(x, n=3):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), n)


# ----------------------------------------------------------------------------------------------- fan model
S_PD, _, _ = pdz.design()
QF, PF, _, _ = pdz.fan_curve()
DPK_AT_5 = {c: ap.dp_k(S_PD, 5.0, c)[0] for c in pdz.CASES}
DP_K_FW = round(ap.dp_k(S_PD, 4.0, "nominal")[0], 2)                  # = airspeed_pair.json DP_K_firmware = firmware / logger DP_K
ASSUMPTIONS["pair_DP_K_firmware"] = (DP_K_FW, "dp = DP_K q in the firmware and the logger; the 1-D loss model gives %.3f / %.3f / %.3f at 5 m/s "
                                              "(low / nominal / high)" % (DPK_AT_5["low"], DPK_AT_5["nominal"], DPK_AT_5["high"]))
A_["pair_DP_K_firmware"] = DP_K_FW


def rpm_of(duty):
    """firmware stop band + Arctic PWM map (600 rpm at 5 %, 3000 rpm at 100 %, linear) from paper_design.pwm_of."""
    return 0.0 if duty < FAN_STOP_PCT else 600.0 + (duty - 5.0) * 2400.0 / 95.0


def speed_of(rpm, case):
    return 0.0 if rpm <= 0 else pdz.solve_Q(S_PD, QF, PF, rpm / 3000.0, case) / A_TS


# ----------------------------------------------------------------------------------------------- force chain
COUNTS_PER_V = 2 ** 23 / (0.5 * AVDD / GAIN)                 # HX711 input full scale +/- 0.5 AVDD / gain
SENS_V_PER_N = MV_PER_V * 1e-3 * AVDD / CAP_N                 # bridge output per newton
COUNTS_PER_N = SENS_V_PER_N * COUNTS_PER_V                    # ratiometric: AVDD cancels
STING_IN = CELLS["sting_exposed_in_flow_mm"] / 1000          # with a model on it
STING_ALONE = CELLS["sting_alone_exposed_mm"] / 1000         # sting-alone tare run


def drag(V, A, Cd):
    return 0.5 * RHO_LAB * V * V * Cd * A


def cd_cyl(Re):
    """circular cylinder, 10 < Re < 2e5 (White 2006 curve fit)."""
    return 1.0 + 10.0 / Re ** (2.0 / 3.0) if Re > 1 else 10.0


def sting_drag(V, L):
    return 0.0 if V <= 0 else drag(V, 0.002 * L, cd_cyl(V * 0.002 / NU_LAB))


def hx_filter(f):
    return 1.0 if f <= 0 else min(1.0, 10.0 / (math.pi * f))


def sigma_counts(rpm, F_mean=0.0, shed_f=0.0, nV=None):
    """per-sample noise (counts) at this fan speed: HX711 + Johnson + filtered vibration + filtered unsteady drag."""
    nV = A_["hx711_noise_nV"] if nV is None else nV
    s_hx = nV * 1e-9 * COUNTS_PER_V
    e_j = math.sqrt(4 * 1.380649e-23 * (273.15 + A_["room_T_C"]) * A_["bridge_ohm"] * A_["johnson_bw_hz"])
    s_j = e_j * COUNTS_PER_V
    a = A_["vib_x_at_balance_mg_at_3000rpm"] * 1e-3 * G * (rpm / 3000.0) ** 2
    s_v = A_["moving_mass_g"] * 1e-3 * a * hx_filter(rpm / 60.0) * COUNTS_PER_N
    s_u = A_["unsteady_drag_frac"] * F_mean * hx_filter(shed_f) * COUNTS_PER_N
    return math.sqrt(s_hx ** 2 + s_j ** 2 + s_v ** 2 + s_u ** 2), {"hx711": s_hx, "johnson": s_j, "vibration": s_v, "unsteady": s_u}


RNG = np.random.default_rng(206)


def bracket_mc(step_counts, sig_on, sig_off, n_trials=4000):
    """Monte Carlo of one off / on / off step, reduced exactly as Logger/reduce_bracketed.py (--zero interp, 3 s settle).
    Returns (mean error, standard error) in counts."""
    n = int(SEG_S / CSV_DT)
    k = int(SETTLE_S / CSV_DT)
    t = np.arange(3 * n) * CSV_DT
    q = (A_["random_walk_counts_per_min"] ** 2) / 60.0                 # counts^2 / s
    walk = np.cumsum(RNG.normal(0, math.sqrt(q * CSV_DT), (n_trials, 3 * n)), axis=1)
    drift = A_["thermal_zero_drift_counts_per_s"] * t
    sig = np.r_[np.full(n, sig_off), np.full(n, sig_on), np.full(n, sig_off)]
    x = walk + drift + RNG.normal(0, 1, (n_trials, 3 * n)) * sig
    x[:, n:2 * n] += step_counts
    seg = [slice(k, n), slice(n + k, 2 * n), slice(2 * n + k, 3 * n)]
    m = [x[:, s].mean(axis=1) for s in seg]
    tm = [t[s].mean() for s in seg]
    zero = m[0] + (m[2] - m[0]) * (tm[1] - tm[0]) / (tm[2] - tm[0])     # linear interpolation at the on-segment time
    est = m[1] - zero
    return float(est.mean() - step_counts), float(est.std(ddof=1))


def force_row(V, rpm, model):
    m = MODELS[model]
    F = drag(V, m["A"], m["Cd"])
    shed = 0.13 * V / m["D"]
    s_on, parts = sigma_counts(rpm, F, shed)
    s_off, _ = sigma_counts(0.0)
    _, se = bracket_mc(F * COUNTS_PER_N, s_on, s_off) if V > 0 else (0.0, float("nan"))
    return F, s_on, s_off, se, parts


# ----------------------------------------------------------------------------------------------- other sensors
def fan_current(rpm):
    if rpm <= 0:
        return A_["fan_current_stopped_A"]
    return A_["fan_current_I0_A"] + (A_["fan_current_A_at_3000"] - A_["fan_current_I0_A"]) * (rpm / 3000.0) ** 3


def ntc_reading_offset(V):
    """bead temperature minus room temperature (K): self-heating in the R6 / NTC divider + recovery of the dynamic temperature."""
    Tk = 273.15 + A_["room_T_C"]
    R = 10000.0 * math.exp(3950.0 * (1 / Tk - 1 / 298.15))
    P = (3.3 * R / (10000.0 + R)) ** 2 / R                              # W in the bead
    d, l = A_["ntc_body_mm"]
    area = math.pi * d * l * 1e-6 + 2 * math.pi * (d / 2) ** 2 * 1e-6
    k_air, Pr = 0.0263, 0.71
    h_nat = (A_["ntc_delta_still_mW_per_K"] - A_["ntc_leads_mW_per_K"]) * 1e-3 / area
    h_forced = k_air / (d * 1e-3) * (0.3 + 0.62 * math.sqrt(V * d * 1e-3 / NU_LAB) * Pr ** (1 / 3)) if V > 0 else 0.0
    delta = A_["ntc_leads_mW_per_K"] * 1e-3 + max(h_nat, h_forced) * area
    return P / delta - (1 - A_["ntc_recovery"]) * V * V / (2 * 1005.0), P, delta


def ntc_sens_mV_per_K():
    Tk = 273.15 + A_["room_T_C"]
    R = 10000.0 * math.exp(3950.0 * (1 / Tk - 1 / 298.15))
    return 3300.0 * 10000.0 * R / (10000.0 + R) ** 2 * 3950.0 / Tk ** 2


def mpu_floor_mg():
    return math.sqrt(3) * A_["mpu_noise_ug_per_rtHz"] * 1e-3 * math.sqrt(A_["mpu_bw_hz"])


def mpu_reading_mg(rpm):
    sig = A_["vib_fan_saddle_mg_at_3000rpm"] * (rpm / 3000.0) ** 2
    return math.sqrt(mpu_floor_mg() ** 2 + sig ** 2), sig


def pair_row(V, case):
    """R3.2 BMP280 airspeed pair at test-section speed V for one loss case (airspeed_pair.point: same DP_K, q, noise model)."""
    if V <= 0:
        return {"DP_K": None, "dp_Pa": 0.0, "v_dp_mps": 0.0, "u_v_1sigma_pct": None, "u5_below_room_Pa": 0.0}
    pt = ap.point(S_PD, V, case)
    losses, _ = pdz.system_losses(S_PD, A_TS * V, case)
    up = losses["inlet edge"] + losses["inlet mesh"] + losses["straw honeycomb"] + losses["corner stops"]
    q_settle = 0.5 * pdz.RHO * (V * ap.AREA_RATIO) ** 2
    return {"DP_K": r(pt["k"], 4), "dp_Pa": r(pt["dp"], 3),
            "v_dp_mps": r(math.sqrt(2 * pt["dp"] / (pdz.RHO * DP_K_FW)), 3),     # what the firmware prints with DP_K_FW
            "u_v_1sigma_pct": r(100 * pt["total"], 2), "u_v_bracket_noise_pct": r(100 * pt["rand_bracket"], 2),
            "u5_below_room_Pa": r(up + q_settle, 2)}


# ----------------------------------------------------------------------------------------------- run
N_ROWS = int((SEG_S - SETTLE_S) / CSV_DT)                              # rows in one 30 s segment after settling
N_WIN = int(SEG_S - SETTLE_S)                                           # 1 s windows (rpm, vibration)


def build_steps(case):
    steps = []
    for d in DUTIES:
        rpm = rpm_of(d)
        V = {c: speed_of(rpm, c) for c in pdz.CASES}
        row = {"duty_pct": d, "rpm": r(rpm, 1), "V_mps": {c: r(v, 3) for c, v in V.items()}, "case": case}
        Vn = V[case]
        for mdl in MODELS:
            F, s_on, s_off, se, parts = force_row(Vn, rpm, mdl)
            cnt = F * COUNTS_PER_N
            row[mdl] = {"F_N": r(F, 7), "F_gf": r(F / G * 1000, 4), "counts": r(cnt, 1), "sigma_on_counts": r(s_on, 2),
                        "sigma_parts_counts": {k: r(v, 2) for k, v in parts.items()}, "se_bracket_counts": r(se, 2),
                        "snr_single": r(cnt / s_on, 2) if F > 0 else None, "snr_rolling_2p5s": r(cnt / (s_on / math.sqrt(25)), 1) if F > 0 else None,
                        "snr_bracket": r(cnt / se, 1) if F > 0 else None,
                        "min_detectable_N_3se": r(3 * se / COUNTS_PER_N, 7) if F > 0 else None}
        Fs = sting_drag(Vn, STING_ALONE)
        s_on, _ = sigma_counts(rpm, Fs, 0.2 * Vn / 0.002)
        _, se_s = bracket_mc(Fs * COUNTS_PER_N, s_on, sigma_counts(0)[0]) if Vn > 0 else (0, float("nan"))
        row["sting alone"] = {"F_N": r(Fs, 7), "counts": r(Fs * COUNTS_PER_N, 1), "se_bracket_counts": r(se_s, 2),
                              "snr_bracket": r(Fs * COUNTS_PER_N / se_s, 1) if Fs > 0 else None,
                              "Cd_cyl": r(cd_cyl(Vn * 0.002 / NU_LAB), 3) if Vn > 0 else None}
        I = fan_current(rpm)
        row["ina219"] = {"I_mA": r(I * 1000, 2), "P_mW": r(I * A_["fan_bus_V"] * 1000, 1),
                         "ripple_noise_mean_mA": r(A_["fan_current_ripple_rel"] * I * 1000 / math.sqrt(N_ROWS), 4)}
        off, Pb, dl = ntc_reading_offset(Vn)
        row["ntc"] = {"bead_minus_room_K": r(off, 4), "self_heat_mW": r(Pb * 1000, 3), "dissipation_mW_per_K": r(dl * 1000, 2)}
        acc, sig = mpu_reading_mg(rpm)
        row["mpu6050"] = {"acc_rms_mg": r(acc, 3), "fan_signal_mg": r(sig, 3), "floor_mg": r(mpu_floor_mg(), 3),
                          "signal_above_floor": bool(sig >= mpu_floor_mg()),
                          "se_30s_mg": r(acc / math.sqrt(2 * 100) / math.sqrt(N_WIN), 4)}
        row["airspeed_pair"] = pair_row(Vn, case)
        steps.append(row)
    return steps


def build_checks(steps):
    """change between adjacent steps vs the resolution / noise of that CHANGE: noise terms of the two 30 s results add in
    quadrature (sqrt 2 for equal noise); quantisation steps (LSB, print step) count once."""
    sens = ntc_sens_mV_per_K()
    ntc_row_noise_K = A_["esp32_adc_noise_mV"] / math.sqrt(8) / sens
    ntc_res_K = max(0.01, math.sqrt(2) * ntc_row_noise_K / math.sqrt(N_ROWS))   # CSV prints 0.01 C
    bmp_res_Pa = A_["bmp280_noise_Pa"] / math.sqrt(N_ROWS / 6.3)
    q = lambda x, y: math.hypot(x or 0.0, y or 0.0)
    fin = lambda x: x if x is not None and math.isfinite(x) else 0.0
    checks = []
    for a, b in zip(steps[:-1], steps[1:]):
        c = {"from_to": "%d->%d %%" % (a["duty_pct"], b["duty_pct"])}
        jit = lambda st: A_["fan_rpm_jitter_rel"] * st["rpm"] / math.sqrt(N_WIN)
        c["rpm"] = (r(b["rpm"] - a["rpm"], 1), r(max(1.0, q(jit(a), jit(b))), 2))
        resI = max(A_["ina219_lsb_mA"], q(a["ina219"]["ripple_noise_mean_mA"], b["ina219"]["ripple_noise_mean_mA"]))
        c["ina219_mA"] = (r(b["ina219"]["I_mA"] - a["ina219"]["I_mA"], 3), r(resI, 3))
        c["ina219_mW"] = (r(b["ina219"]["P_mW"] - a["ina219"]["P_mW"], 2), r(max(A_["ina219_power_lsb_mW"], A_["fan_bus_V"] * resI), 2))
        c["ntc_K"] = (r(b["ntc"]["bead_minus_room_K"] - a["ntc"]["bead_minus_room_K"], 4), r(ntc_res_K, 4))
        c["bmp280_Pa"] = (0.0, r(bmp_res_Pa, 3))
        c["dp_pair_Pa"] = (r(b["airspeed_pair"]["dp_Pa"] - a["airspeed_pair"]["dp_Pa"], 3), r(q(ap.SIGMA_BRACKET, ap.SIGMA_BRACKET), 3))
        c["mpu_mg"] = (r(b["mpu6050"]["acc_rms_mg"] - a["mpu6050"]["acc_rms_mg"], 3),
                       r(max(0.122, q(a["mpu6050"]["se_30s_mg"], b["mpu6050"]["se_30s_mg"])), 3))
        for mdl in MODELS:
            c["force_" + mdl] = (r(b[mdl]["counts"] - a[mdl]["counts"], 1),
                                 r(q(fin(a[mdl]["se_bracket_counts"]), fin(b[mdl]["se_bracket_counts"])), 2))
        verdict, why = {}, {}
        for k, val in c.items():
            if k == "from_to":
                continue
            chg, res = val
            if k == "bmp280_Pa":
                verdict[k] = "N/A (U5 absolute p and T: density, not speed; the speed is the pair dp)"
                continue
            verdict[k] = "PASS" if abs(chg) >= 3 * res else "FLAG"
            if k == "mpu_mg" and not b["mpu6050"]["signal_above_floor"]:
                verdict[k], why[k] = "FLAG", "fan vibration below the sensor noise floor"
        c["verdict"], c["why"] = verdict, why
        checks.append(c)
    return checks, {"ntc_row_noise_K": ntc_row_noise_K, "ntc_res_K": ntc_res_K, "bmp_res_Pa": bmp_res_Pa, "sens": sens}


def run():
    steps_by_case = {c: build_steps(c) for c in pdz.CASES}
    checks_by_case, aux = {}, None
    for c, st in steps_by_case.items():
        checks_by_case[c], aux = build_checks(st)
    steps, checks = steps_by_case["nominal"], checks_by_case["nominal"]
    sens, ntc_row_noise_K, ntc_res_K, bmp_res_Pa = aux["sens"], aux["ntc_row_noise_K"], aux["ntc_res_K"], aux["bmp_res_Pa"]

    # speed sweep for SNR / Cd uncertainty vs speed (nominal fan case: speed is the input here)
    vs = np.round(np.arange(1.25, 6.61, 0.05), 3)                     # 1.21 m/s = slowest running speed (6 % duty, nominal)
    sweep = {}
    for mdl, m in MODELS.items():
        rows = []
        for V in vs:
            rpm = pdz.speed_for(S_PD, QF, PF, V * A_TS, "nominal") * 3000.0
            F = drag(V, m["A"], m["Cd"])
            s_on, _ = sigma_counts(rpm, F, 0.13 * V / m["D"])
            s_off, _ = sigma_counts(0.0)
            se_with = math.sqrt(s_on ** 2 / 270 + s_off ** 2 / 2 / 270 + (A_["random_walk_counts_per_min"] ** 2 / 60.0) * 9.0) / COUNTS_PER_N
            Fs = sting_drag(V, STING_ALONE) * CELLS["sting_exposed_in_flow_mm"] / CELLS["sting_alone_exposed_mm"]
            se_model = math.sqrt(2) * se_with                          # model+sting run and sting-alone run, each bracketed
            u_prec = se_model / F
            u_tare = A_["sting_tare_interference"] * Fs / F
            common = u_prec ** 2 + u_tare ** 2 + A_["u_force_cal_rel"] ** 2 + A_["u_area_rel"] ** 2 + 0.002 ** 2 + A_["blockage_u_rel"] ** 2
            u_full = math.sqrt(common + (2 * A_["u_V_rel"]) ** 2)
            u_hand = math.sqrt(common + (2 * (0.03 * V + 0.1) / math.sqrt(3) / V) ** 2)
            u_v_pair = ap.point(S_PD, float(V), "nominal")["total"]        # R3.2: BMP280 pair as the speed reference
            u_pair = math.sqrt(common + (2 * u_v_pair) ** 2)
            rows.append({"V": float(V), "rpm": rpm, "F": F, "snr_single": F * COUNTS_PER_N / s_on, "snr_bracket": F / se_with,
                         "U2_prec": 2 * u_prec, "U2_tare": 2 * math.hypot(u_prec, u_tare), "U2_full": 2 * u_full, "U2_full_handheld": 2 * u_hand,
                         "u_v_pair": u_v_pair, "U2_full_pair": 2 * u_pair})
        sweep[mdl] = rows

    def lowest(rows, key, lim):
        ok = [x["V"] for x in rows if x[key] <= lim]
        return r(min(ok), 2) if ok else None

    def first_ok(rows, key, lim):
        for x in rows:
            if x[key] >= lim:
                return r(x["V"], 2)
        return None
    summary = {}
    for mdl, rows in sweep.items():
        summary[mdl] = {"Cd_within_10pct_precision_only_V": lowest(rows, "U2_prec", 0.10), "Cd_within_25pct_precision_only_V": lowest(rows, "U2_prec", 0.25),
                        "Cd_within_10pct_with_sting_tare_V": lowest(rows, "U2_tare", 0.10), "Cd_within_25pct_with_sting_tare_V": lowest(rows, "U2_tare", 0.25),
                        "Cd_within_10pct_full_budget_V": lowest(rows, "U2_full", 0.10), "Cd_within_25pct_full_budget_V": lowest(rows, "U2_full", 0.25),
                        "snr5_single_sample_from_V": first_ok(rows, "snr_single", 5.0), "snr5_bracket_from_V": first_ok(rows, "snr_bracket", 5.0),
                        "full_budget_floor_pct": r(100 * min(x["U2_full"] for x in rows), 2),
                        "Cd_within_10pct_handheld_anemometer_V": lowest(rows, "U2_full_handheld", 0.10),
                        "Cd_within_25pct_handheld_anemometer_V": lowest(rows, "U2_full_handheld", 0.25),
                        "handheld_floor_pct": r(100 * min(x["U2_full_handheld"] for x in rows), 2),
                        "Cd_within_10pct_pair_V": lowest(rows, "U2_full_pair", 0.10),
                        "Cd_within_25pct_pair_V": lowest(rows, "U2_full_pair", 0.25),
                        "pair_floor_pct": r(100 * min(x["U2_full_pair"] for x in rows), 2),
                        "pair_U2_at_4_to_6p3_pct": r(100 * max(x["U2_full_pair"] for x in rows if 4.0 <= x["V"] <= 6.3), 2)}
    at4 = next(x for x in sweep["cube 12"] if abs(x["V"] - 4.0) < 1e-6)
    s_off_counts = sigma_counts(0.0)[0]
    target = {"cube_V_mps": 4.0, "cube_F_N": r(at4["F"], 7), "snr_single": r(at4["snr_single"], 2), "snr_rolling_2p5s": r(at4["snr_single"] * 5, 1),
              "snr_bracket": r(at4["snr_bracket"], 1), "rpm": r(at4["rpm"], 0),
              "pass": at4["snr_single"] >= 5.0,
              "basis": "single 10 Hz sample; the 2.5 s rolling mean and the 30 s bracket only add margin",
              "noise_margin_x": r(at4["snr_single"] / 5.0, 2),
              "max_sigma_counts_for_pass": r(at4["F"] * COUNTS_PER_N / 5.0, 1)}
    # design options the change request allows if the force misses its target (evaluated even though it passes)
    options = []
    for nm, Afac, Cdo in (("13.7 mm cube (blockage with sting 5.0 %)", (13.7 / 12) ** 2, 1.05), ("flat plate 13.7 x 13.7 mm normal to flow", (13.7 / 12) ** 2, 1.17 / 1.05)):
        options.append({"option": nm, "force_gain_x": r(Afac * (Cdo if "plate" in nm else 1.0), 2)})
    options.append({"option": "60 s instead of 30 s segments", "bracket_se_gain_x": r(math.sqrt(2), 2)})
    options.append({"option": "firmware 2.5 s moving average (display only; CSV keeps raw samples)", "snr_gain_x": 5.0})
    per_s_10 = A_["hx711_noise_nV"] / math.sqrt(10)
    per_s_80 = A_["hx711_noise_80sps_nV"] / math.sqrt(80)
    options.append({"option": "HX711 80 SPS (lift RATE pin 15 from GND)", "white_noise_per_second_nV": [r(per_s_10, 2), r(per_s_80, 2)],
                    "note": "better on white noise, but loses the 10 Hz-spaced filter nulls that suppress fan vibration (10-50 Hz) and mains; needs a "
                            "hardware change on the module"})
    blk = {"cube 12 + sting": (144 + 2 * CELLS["sting_exposed_in_flow_mm"]) / (SZ["A"] ** 2),
           "sphere 13.54 + sting": (144 + 2 * (SZ["A"] / 2 - 13.541 / 2)) / (SZ["A"] ** 2),
           "13.7 mm cube + sting": (13.7 ** 2 + 2 * (SZ["A"] / 2 - 6.85)) / (SZ["A"] ** 2)}
    return {"inputs": {"duty_steps_pct": DUTIES, "fan_stop_pct": FAN_STOP_PCT, "rho_lab": RHO_LAB, "mV_per_V": MV_PER_V,
                       "mV_per_V_source": "label" if CELLS.get("rated_mV_per_V") else "label not read yet -> 1.0 mV/V used",
                       "capacity_N": r(CAP_N, 4), "AVDD_V": AVDD, "gain": GAIN, "counts_per_N": r(COUNTS_PER_N, 0), "uV_per_N": r(SENS_V_PER_N * 1e6, 2),
                       "N_per_count": r(1 / COUNTS_PER_N, 9), "sigma_off_counts": r(s_off_counts, 2),
                       "sigma_off_N": r(s_off_counts / COUNTS_PER_N, 8), "sigma_off_gf": r(s_off_counts / COUNTS_PER_N / G * 1000, 4),
                       "segment_s": SEG_S, "settle_s": SETTLE_S, "sting_with_model_mm": CELLS["sting_exposed_in_flow_mm"],
                       "sting_alone_mm": CELLS["sting_alone_exposed_mm"]},
            "assumptions": {k: {"value": v[0], "basis": v[1]} for k, v in ASSUMPTIONS.items()},
            "steps": steps, "checks": checks, "steps_by_case": steps_by_case, "checks_by_case": checks_by_case,
            "flags_by_case": {c: {k: [x["from_to"] for x in ch if x["verdict"].get(k) == "FLAG"] for k in ch[0]["verdict"]} for c, ch in checks_by_case.items()},
            "speed_summary": summary, "target": target, "options_if_force_missed": options,
            "blockage": {k: r(100 * v, 2) for k, v in blk.items()},
            "ntc": {"sensitivity_mV_per_K_at_room": r(sens, 2), "lsb_K": r(A_["esp32_adc_lsb_mV"] / sens, 4), "row_noise_K": r(ntc_row_noise_K, 4),
                    "resolution_used_K": r(ntc_res_K, 4)},
            "bmp280": {"u_rho_rel_pct": r(100 * math.hypot(A_["bmp280_abs_Pa"] / math.sqrt(3) / 100600.0, A_["bmp280_abs_K"] / math.sqrt(3) / (273.15 + A_["room_T_C"])), 3),
                       "resolution_used_Pa": r(bmp_res_Pa, 3),
                       "dp_at_sensor_Pa": "U5 (0x76) is in the sealed P10 pod on the settling-chamber tap: it reads the settling-chamber static, "
                                          "%.1f Pa below room at 100 %% duty (nominal) - %.4f %% of p, negligible for rho; its job is absolute p and T for rho"
                                          % (steps[-1]["airspeed_pair"]["u5_below_room_Pa"], 100 * steps[-1]["airspeed_pair"]["u5_below_room_Pa"] / 100600.0)},
            "airspeed_pair": {"DP_K_firmware": DP_K_FW, "DP_K_at_5mps": {c: r(v, 4) for c, v in DPK_AT_5.items()},
                              "sigma_dp_per_reading_Pa": r(ap.SIGMA_DP_READING, 3), "sigma_dp_30s_bracket_Pa": r(ap.SIGMA_BRACKET, 3),
                              "step_check_resolution_Pa": r(math.sqrt(2) * ap.SIGMA_BRACKET, 3),
                              "source": "airspeed_pair.py (imported: dp_k, point, noise constants)"},
            "sweep": {m: [{k: r(v, 6) for k, v in x.items()} for x in rows[::4]] for m, rows in sweep.items()}}


# ----------------------------------------------------------------------------------------------- outputs
def plots(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    OUT_PLOTS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
    for mdl, ls in (("cube 12", "-"), ("sphere 13.54", "--")):
        rows = res["sweep"][mdl]
        V = [x["V"] for x in rows]
        ax[0].semilogy(V, [x["snr_single"] for x in rows], ls, color="#1f6f8b", label="%s, one 10 Hz sample" % mdl)
        ax[0].semilogy(V, [x["snr_bracket"] for x in rows], ls, color="#b0102b", label="%s, 30 s off/on/off" % mdl)
        ax[1].plot(V, [100 * x["U2_full_pair"] for x in rows], ls, color="#2e7d32", lw=1.8, label="%s: full budget, BMP280 pair (R3.2)" % mdl)
        ax[1].plot(V, [100 * x["U2_full"] for x in rows], ls, color="#b0102b", label="%s: full budget, good reference" % mdl)
        ax[1].plot(V, [100 * x["U2_prec"] for x in rows], ls, color="#1f6f8b", label="%s: force precision only" % mdl)
    ax[0].axhline(5, color="0.4", lw=0.8)
    ax[0].axvline(4, color="0.4", lw=0.8, ls=":")
    ax[0].text(4.05, 5.6, "target: cube SNR >= 5 at >= 4 m/s", fontsize=7.5, color="0.3")
    ax[0].set_xlabel("test-section speed (m/s)")
    ax[0].set_ylabel("signal / noise")
    ax[0].set_title("Drag signal / noise, 1 kg cell + HX711 (model)", fontsize=9)
    ax[0].grid(alpha=0.3, which="both")
    ax[0].legend(fontsize=6.8)
    for y in (10, 25):
        ax[1].axhline(y, color="0.4", lw=0.8, ls=":")
    ax[1].set_ylim(0, 60)
    ax[1].set_xlabel("test-section speed (m/s)")
    ax[1].set_ylabel("Cd expanded uncertainty, k = 2 (%)")
    ax[1].set_title("How well Cd is known (sting tare subtracted)", fontsize=9)
    ax[1].grid(alpha=0.3)
    ax[1].legend(fontsize=6.8)
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "measurement_chain_force.png", dpi=170)
    plt.close(fig)
    # per-sensor change between adjacent steps / resolution
    keys = [("force_cube 12", "drag, cube (counts)"), ("dp_pair_Pa", "BMP280 pair dp (airspeed, R3.2)"), ("rpm", "rpm (tach)"),
            ("ina219_mA", "INA219 current"), ("mpu_mg", "MPU6050 vibration"), ("ntc_K", "ambient NTC")]
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    x = np.arange(len(res["checks"]))
    for i, (k, lab) in enumerate(keys):
        ratio = [abs(c[k][0]) / c[k][1] if c[k][1] else 0 for c in res["checks"]]
        ax.semilogy(x + (i - 2.5) * 0.07, np.maximum(ratio, 1e-2), "o-", ms=3.5, lw=1.2, label=lab)
    ax.axhline(3, color="#b0102b", lw=1)
    ax.text(len(res["checks"]) - 1, 2.6, "pass line: change >= 3 x resolution / noise", fontsize=7.5, color="#b0102b", ha="right", va="top")
    ax.set_xticks(x)
    ax.set_xticklabels([c["from_to"] for c in res["checks"]], fontsize=7)
    ax.set_ylabel("change / (resolution or noise)")
    ax.set_title("Can each sensor see the step to the next duty? (nominal loss case, 30 s averages)", fontsize=9)
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "measurement_chain_steps.png", dpi=170)
    plt.close(fig)


def report(res):
    i, t = res["inputs"], res["target"]
    L = []
    w = L.append
    w("# Measurement chain (R3.2): can each sensor see the change?\n")
    w("Generated by `measurement_chain.py` from `design/paper_design.py` (fan + losses), `design/tunnel_spec.json` (sting, cell) and "
      "`airspeed_pair.py` (R3.2: the BMP280 pair that replaces the anemometer). "
      "These are model predictions, not measurements. Assumptions with their basis are listed at the end; the bench tests in "
      "`Calibration_and_Uncertainty.md` measure the uncertain ones.\n")
    w("## Force chain")
    w("- Cell: owned 1 kg bar, %s (%s); HX711 gain %d, excitation = AVDD %.1f V -> **%.0f counts per N** (%.1f uV/N; one count = %.2f uN)." % (
        "%.1f mV/V" % i["mV_per_V"], i["mV_per_V_source"], i["gain"], i["AVDD_V"], i["counts_per_N"], i["uV_per_N"], i["N_per_count"] * 1e6))
    w("- Noise with the fan off: %.1f counts rms per 10 Hz sample = %.2e N = %.4f gram-force (HX711 50 nV + bridge Johnson noise)." % (
        i["sigma_off_counts"], i["sigma_off_N"], i["sigma_off_gf"]))
    w("- **Target (cube resolved with SNR >= 5 at >= 4 m/s): %s.** At 4 m/s the cube drag is %.3f mN = %.0f counts; SNR %.1f for one 10 Hz sample, "
      "%.0f for the 2.5 s rolling mean of the live plot, %.0f for a 30 s off / on / off step. The single-sample target holds while the fan-on noise stays "
      "below %.0f counts rms (bench test B1)." % ("PASS" if t["pass"] else "FAIL", t["cube_F_N"] * 1000, t["cube_F_N"] * i["counts_per_N"], t["snr_single"],
                                                t["snr_rolling_2p5s"], t["snr_bracket"], t["max_sigma_counts_for_pass"]))
    w("- Design change needed: **none** - the force meets its target with the frozen parts, so the model stays the 12 mm cube, 30 s segments, "
      "10 SPS. The allowed fall-backs, evaluated for the case the bench noise test (B1) fails, are listed below." if t["pass"] else
      "- Design change needed: see options below.")
    w("\n| Model | lowest V with SNR >= 5, one sample | lowest V, 30 s bracket | Cd +/-10 %: force precision only | +/-10 %: + sting tare | +/-10 %: full budget | +/-25 %: full budget | best full-budget U (k=2) |")
    w("|---|---|---|---|---|---|---|---|")
    for mdl, s in res["speed_summary"].items():
        f = lambda v: "%.2f m/s" % v if v is not None else "not reached"
        w("| %s | %s | %s | %s | %s | %s | %s | %.1f %% |" % (mdl, f(s["snr5_single_sample_from_V"]), f(s["snr5_bracket_from_V"]), f(s["Cd_within_10pct_precision_only_V"]),
                                                       f(s["Cd_within_10pct_with_sting_tare_V"]), f(s["Cd_within_10pct_full_budget_V"]),
                                                       f(s["Cd_within_25pct_full_budget_V"]), s["full_budget_floor_pct"]))
    w("\nCd uncertainty is the expanded (k = 2) value. *Force precision only* = noise and drift of the two bracketed runs (model + sting, sting alone). "
      "*+ sting tare* adds a 5 %% uncertainty of the subtracted sting drag. *Full budget* adds speed (1.5 %%, counts twice), area (1 %%), force calibration "
      "(0.7 %%), density (0.2 %%) and blockage (1.2 %%, after correcting Cd ~2.4 %% down). **The +/-10 %% rows need a good speed reference** "
      "(hot-wire or pitot + micromanometer, ~1.5 %% 1-sigma), which R3.2 does not have. For comparison only, a typical handheld anemometer, "
      "+/-(3 %% + 0.1 m/s): cube +/-10 %% %s, +/-25 %% from %s m/s, best %.1f %%; sphere +/-10 %% %s, best %.1f %%.\n" % (
          ("from %.2f m/s" % res["speed_summary"]["cube 12"]["Cd_within_10pct_handheld_anemometer_V"]) if res["speed_summary"]["cube 12"]["Cd_within_10pct_handheld_anemometer_V"] else "not reached",
          res["speed_summary"]["cube 12"]["Cd_within_25pct_handheld_anemometer_V"], res["speed_summary"]["cube 12"]["handheld_floor_pct"],
          ("from %.2f m/s" % res["speed_summary"]["sphere 13.54"]["Cd_within_10pct_handheld_anemometer_V"]) if res["speed_summary"]["sphere 13.54"]["Cd_within_10pct_handheld_anemometer_V"] else "not reached",
          res["speed_summary"]["sphere 13.54"]["handheld_floor_pct"]))
    w("**R3.2 - the BMP280 pair is the speed reference (no anemometer).** u(v) from `airspeed_pair.py` (DP_K spread of the loss cases, "
      "floor-tap bias, bracket noise; about 4.5 % 1-sigma at 4-6.3 m/s), counted twice in Cd, plus the same force, area, calibration, density and "
      "blockage terms:\n")
    w("| Model | Cd +/-10 %: BMP280 pair | Cd +/-25 %: BMP280 pair | U (k=2) at 4-6.3 m/s, worst | best U (k=2) |")
    w("|---|---|---|---|---|")
    for mdl, s in res["speed_summary"].items():
        f = lambda v: "from %.2f m/s" % v if v is not None else "not reached"
        w("| %s | %s | %s | +/-%.1f %% | %.1f %% |" % (mdl, f(s["Cd_within_10pct_pair_V"]), f(s["Cd_within_25pct_pair_V"]), s["pair_U2_at_4_to_6p3_pct"],
                                                     s["pair_floor_pct"]))
    w("\nSo with the pair the cube's Cd is known to about +/-%.0f %% (k = 2) at 4-6.3 m/s, dominated by DP_K. Cube-vs-sphere ratios at the same "
      "duty do not depend on DP_K (same speed), so they keep the force-only uncertainty. Borrowing a hot-wire / Pitot once to fit DP_K "
      "(bench test B6) brings back the *full budget* column above.\n" % res["speed_summary"]["cube 12"]["pair_U2_at_4_to_6p3_pct"])
    w("### Per duty step (nominal loss case; V for all three cases)")
    w("| Duty | rpm | V low / nom / high (m/s) | Cube F (mN) | counts | noise on (counts) | SNR 1 sample | SNR 30 s | min. detectable (mN, 3 SE) | Sphere F (mN) | Sting alone F (mN) |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for s in res["steps"]:
        c, sp, st = s["cube 12"], s["sphere 13.54"], s["sting alone"]
        f = lambda v, fm="%.1f": (fm % v) if v is not None else "-"
        w("| %d | %.0f | %.2f / %.2f / %.2f | %.3f | %.0f | %.1f | %s | %s | %s | %.3f | %.3f |" % (
            s["duty_pct"], s["rpm"], s["V_mps"]["low"], s["V_mps"]["nominal"], s["V_mps"]["high"], c["F_N"] * 1000, c["counts"], c["sigma_on_counts"],
            f(c["snr_single"]), f(c["snr_bracket"], "%.0f"), f(c["min_detectable_N_3se"] * 1000 if c["min_detectable_N_3se"] else None, "%.4f"),
            sp["F_N"] * 1000, st["F_N"] * 1000))
    ap_ = res["airspeed_pair"]
    w("\n## Airspeed from the BMP280 pair (R3.2, no anemometer)")
    w("- U5 (0x76) in the sealed P10 pod over the Ø2 mm settling-chamber tap (X 57 mm, Z 120 mm; pod X 32-66 mm); U10 (0x77) in the sealed balance "
      "box, which sees the test-section static pressure through the Ø8 mm sting hole. `dp = p_U5 - p_U10 = DP_K q`; the firmware prints "
      "`v_dp_mps = sqrt(2 dp / (rho DP_K))` with **DP_K = %.2f** (1-D loss model at 5 m/s: %.3f low / %.3f nominal / %.3f high)." % (
          ap_["DP_K_firmware"], ap_["DP_K_at_5mps"]["low"], ap_["DP_K_at_5mps"]["nominal"], ap_["DP_K_at_5mps"]["high"]))
    w("- Noise (ASSUMED until bench test B6): dp %.2f Pa rms per reading, %.2f Pa for a 30 s off / on / off bracket; the step check below uses "
      "the difference of two brackets, %.2f Pa. Numbers per step come from `airspeed_pair.py` (same functions), so they match `airspeed_pair.md`." % (
          ap_["sigma_dp_per_reading_Pa"], ap_["sigma_dp_30s_bracket_Pa"], ap_["step_check_resolution_Pa"]))
    w("\n| Duty | V low / nom / high (m/s) | dp low / nom / high (Pa) | v_dp shown, nominal case (m/s) | u(v) 1 sigma, nominal | U5 below room (Pa) |")
    w("|---|---|---|---|---|---|")
    sbc = res["steps_by_case"]
    for i, s in enumerate(res["steps"]):
        if s["duty_pct"] == 0:
            continue
        pr = {c: sbc[c][i]["airspeed_pair"] for c in ("low", "nominal", "high")}
        w("| %d | %.2f / %.2f / %.2f | %.2f / %.2f / %.2f | %.2f | %.1f %% | %.1f |" % (
            s["duty_pct"], s["V_mps"]["low"], s["V_mps"]["nominal"], s["V_mps"]["high"], pr["low"]["dp_Pa"], pr["nominal"]["dp_Pa"], pr["high"]["dp_Pa"],
            pr["nominal"]["v_dp_mps"], pr["nominal"]["u_v_1sigma_pct"], pr["nominal"]["u5_below_room_Pa"]))
    w("\nv_dp is what the firmware shows with DP_K %.2f when the true speed is the nominal V: it reads %.1f %% %s in the nominal case. "
      "*U5 below room* = inlet edge + inlet mesh + straws + corner stops + the settling-chamber dynamic pressure: the pod's absolute pressure "
      "is that much under the room's, which does not matter for density (< 0.01 %%)." % (
          ap_["DP_K_firmware"], abs(100 * (res["steps"][-1]["airspeed_pair"]["v_dp_mps"] / res["steps"][-1]["V_mps"]["nominal"] - 1)),
          "low" if res["steps"][-1]["airspeed_pair"]["v_dp_mps"] < res["steps"][-1]["V_mps"]["nominal"] else "high"))
    w("\n## Every sensor, step to step (pass = change >= 3 x resolution or noise of a 30 s average)")
    w("| Step | rpm | INA219 mA | INA219 mW | MPU6050 mg | NTC K | BMP280 pair dp (Pa) | Cube drag counts | Sphere drag counts |")
    w("|---|---|---|---|---|---|---|---|---|")
    for c in res["checks"]:
        v = c["verdict"]
        cell = lambda k, fm: "%s / %s %s" % (fm % c[k][0], fm % c[k][1], v[k])
        w("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (c["from_to"], cell("rpm", "%.0f"), cell("ina219_mA", "%.2f"), cell("ina219_mW", "%.1f"),
                                                      cell("mpu_mg", "%.2f"), cell("ntc_K", "%.4f"), cell("dp_pair_Pa", "%.2f"), cell("force_cube 12", "%.0f"),
                                                      cell("force_sphere 13.54", "%.1f")))
    w("\nEach cell: change / resolution-or-noise of the change (noise of two 30 s results in quadrature), verdict. Nominal loss case.")
    w("\nFlags in every loss case (the same checks run on the low and high cases):\n")
    w("| Quantity | low | nominal | high |")
    w("|---|---|---|---|")
    for k in res["flags_by_case"]["nominal"]:
        if k == "bmp280_Pa":
            continue
        w("| %s | %s |" % (k, " | ".join(", ".join(res["flags_by_case"][c][k]) or "none" for c in ("low", "nominal", "high"))))
    flags = sorted({k for c in res["checks"] for k, vv in c["verdict"].items() if vv == "FLAG"})
    w("\n### Flags and what they mean")
    n, b = res["ntc"], res["bmp280"]
    notes = {
        "ntc_K": "Ambient NTC: the air temperature does not change with duty - that is correct, it is the density / temperature sensor, not a speed "
                 "sensor. What it sees is its own self-heating falling as the air speeds up (a weak hot-wire effect, %.3f K from still air to the first "
                 "step, then millikelvins) and a small dynamic-temperature term. MF58 B 3950 gives %.1f mV/K at %g C; one ADC step is %.3f K; a row is "
                 "+/- %.3f K; the CSV prints 0.01 K, used as its resolution. **Not a defect; the NTC is checked by its 2-point calibration (bench test B5).**" % (
                     res["steps"][0]["ntc"]["bead_minus_room_K"] - res["steps"][1]["ntc"]["bead_minus_room_K"], n["sensitivity_mV_per_K_at_room"],
                     A_["room_T_C"], n["lsb_K"], n["row_noise_K"]),
        "mpu_mg": "MPU6050: below ~%d rpm the fan vibration (assumed %g mg rms at full speed, ~rpm^2) is under the sensor's %.1f mg noise floor; "
                  "those steps are flagged even where the RMS reading still moves, because that change rests on a stable floor. The firmware samples "
                  "at 100 Hz, so the fan's 1x frequency (50 Hz at 3000 rpm) sits at Nyquist and the 1 s RMS can scatter. It is a vibration "
                  "monitor; bench test B3 measures the real level. Flagged steps: %s." % (int(3000 * math.sqrt(mpu_floor_mg() / A_["vib_fan_saddle_mg_at_3000rpm"])), A_["vib_fan_saddle_mg_at_3000rpm"],
                                                 mpu_floor_mg(), ", ".join(c["from_to"] for c in res["checks"] if c["verdict"]["mpu_mg"] == "FLAG") or "none"),
    }
    notes["force_sphere 13.54"] = ("Sphere drag: at the slowest steps (about 2 m/s and below; up to 40 %% duty in the high-loss case) the change between "
                                  "two steps is under 3 x the noise of the difference of two 30 s brackets. The sphere has ~0.43 x the cube's drag. "
                                  "Use 60 s segments there or report the sphere only from ~2.5 m/s. Flagged: %s (nominal), %s (high)." % (
                                      ", ".join(res["flags_by_case"]["nominal"]["force_sphere 13.54"]) or "none",
                                      ", ".join(res["flags_by_case"]["high"]["force_sphere 13.54"]) or "none"))
    notes["dp_pair_Pa"] = ("BMP280 pair dp: at the slowest steps of a loss case the dp change is under 3 x the noise of the difference of two "
                           "30 s brackets (%.2f Pa; the noise is ASSUMED until B6). Use 60 s segments there or take the speed of those steps from "
                           "the rpm (speed is proportional to rpm, B6 step 3). Flagged: %s (low), %s (nominal), %s (high)." % (
                               res["airspeed_pair"]["step_check_resolution_Pa"],
                               *(", ".join(res["flags_by_case"][cs]["dp_pair_Pa"]) or "none" for cs in ("low", "nominal", "high"))))
    flags = sorted(set(flags) | {k for c in res["flags_by_case"].values() for k, v in c.items() if v})
    for k in flags:
        w("- " + notes.get(k, "%s: flagged at %s." % (k, ", ".join(c["from_to"] for c in res["checks"] if c["verdict"].get(k) == "FLAG"))))
    if "dp_pair_Pa" not in flags:
        w("- BMP280 pair dp (airspeed, R3.2): **every 10 %% step passes in all three loss cases** (change >= 3 x %.2f Pa, the noise of the "
          "difference of two 30 s brackets; ASSUMED until B6)." % res["airspeed_pair"]["step_check_resolution_Pa"])
    w("- BMP280 absolute (U5, 0x76): in R3.2 it sits in the sealed pod on the settling-chamber tap, so it reads the settling-chamber static "
      "pressure, %.1f Pa below the room's at 100 %% duty - it is not a speed sensor on its own, so no step check (N/A); the speed is the pair "
      "dp above. Its job is density: u(rho)/rho = %.2f %% (1 sigma) from +/- 1 hPa and +/- 1 C, which enters Cd directly." % (
          res["steps"][-1]["airspeed_pair"]["u5_below_room_Pa"], b["u_rho_rel_pct"]))
    if not flags:
        w("- No flags.")
    w("\n## If the force had missed (allowed changes, not needed now)")
    for o in res["options_if_force_missed"]:
        w("- %s: %s" % (o["option"], ", ".join("%s %s" % (k, v) for k, v in o.items() if k != "option")))
    w("\n## Flow quality (R3.1 balance box, R3.2 static tap)")
    w("- Blockage, model + exposed sting / test-section area: " + "; ".join("%s %.2f %%" % (k, v) for k, v in res["blockage"].items()) + " (limit 5 %).")
    w("- " + res.get("air_path_check", "air-path check not run"))
    w("\n## Assumptions")
    w("| Name | Value | Basis |")
    w("|---|---|---|")
    for k, v in res["assumptions"].items():
        w("| %s | %s | %s |" % (k, v["value"], v["basis"]))
    (HERE / "measurement_chain.md").write_text("\n".join(L) + "\n", encoding="utf-8")


AIR_PARTS = ["M05", "M06", "M07", "M08", "M09", "M10", "M11", "M12", "M13", "M14", "M15", "M16", "M17", "M18", "M25", "R19", "R01", "R02",
             "P04", "P06", "P12", "R17", "R18"]
GEO_KEYS = ("outline", "holes", "features", "thickness")
AIR_REF = HERE / "air_path_reference_R3.1.json"          # geometry snapshot of the R3.1 air path (see make_air_path_reference)
R3_SPEC = ROOT.parent / "ENR206_Wind_Tunnel_R3_FINAL" / "99_Source_Files" / "design" / "tunnel_spec.json"   # original layout: R3 next to this folder


def _geo(v):
    """geometry only, not the notes"""
    if not isinstance(v, list):
        return json.dumps(v, sort_keys=True, default=str)
    return json.dumps([{k: x for k, x in e.items() if k != "note"} if isinstance(e, dict) else e for e in v], sort_keys=True)


def _placements(instances, pid):
    return sorted(json.dumps([i["origin"], i["u"], i["v"]]) for i in instances if i["part"] == pid)


def make_air_path_reference(src):
    """one-off: store the air-path geometry of a reference tunnel_spec.json (the R3.1 package's) next to this script, together with
    the R3.1-vs-R3 verdict of the last R3.1 run of this check (it compared against the R3 spec, which is not in the R3.2 package)."""
    src = Path(src)
    ref = json.loads(src.read_text(encoding="utf-8"))
    prev = ""
    if (HERE / "measurement_chain.json").exists():
        prev = json.loads((HERE / "measurement_chain.json").read_text(encoding="utf-8")).get("air_path_check", "")
    if not prev.startswith("Air path vs R3 (") and AIR_REF.exists():           # keep the R3.1-vs-R3 verdict of an earlier reference
        prev = json.loads(AIR_REF.read_text(encoding="utf-8")).get("r31_vs_r3") or ""
    out = {"about": "Air-path geometry of ENR206 R3.1 (outline, holes, features, thickness and placements of the %d air-path / model / probe "
                    "parts) for the air-path check in measurement_chain.py. Made by measurement_chain.py --make-air-path-reference from the "
                    "R3.1 package's tunnel_spec.json; do not edit by hand." % len(AIR_PARTS),
           "source": "ENR206_Wind_Tunnel_R3.1_FINAL/99_Source_Files/design/tunnel_spec.json (%d bytes)" % src.stat().st_size,
           "r31_vs_r3": prev if prev.startswith("Air path vs R3 (") else None,
           "parts": {pid: {k: ref["parts"][pid].get(k) for k in GEO_KEYS} for pid in AIR_PARTS if pid in ref["parts"]},
           "placements": {pid: _placements(ref["instances"], pid) for pid in AIR_PARTS if pid in ref["parts"]}}
    AIR_REF.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return AIR_REF


def _compare(ref_parts, ref_placements):
    diffs, removed = [], []
    for pid in AIR_PARTS:
        if pid not in ref_parts:
            continue
        if pid not in SPEC["parts"]:
            removed.append(pid)
            continue
        a, b = ref_parts[pid], SPEC["parts"][pid]
        for key in GEO_KEYS:
            if _geo(a.get(key)) != _geo(b.get(key)):
                diffs.append("%s.%s" % (pid, key))
        if ref_placements[pid] != _placements(SPEC["instances"], pid):
            diffs.append("%s placement" % pid)
    return diffs, removed


def _tap_only(ref_parts):
    """R3.2 M08 change must be exactly one added Ø2 mm hole (the static tap), nothing else moved or removed."""
    a = [_geo([h]) for h in ref_parts["M08"]["holes"]]
    b = [_geo([h]) for h in SPEC["parts"]["M08"]["holes"]]
    added = [h for h, g in zip(SPEC["parts"]["M08"]["holes"], b) if g not in a]
    gone = [g for g in a if g not in b]
    return not gone and len(added) == 1 and added[0].get("type") == "circle" and abs(added[0].get("d", 0) - 2.0) < 1e-9, added


def air_path_check():
    """the duct, the Ø8 mm sting hole and the air-path parts must be as in R3.1 (= R3), apart from the intended R3.2 changes."""
    hole = [h for h in SPEC["parts"]["M13"]["holes"] if "sting" in h.get("note", "")]
    what = ("outlines, holes, features, thickness and placement of %d air-path / model / probe parts, incl. the Ø%g mm sting hole in M13"
            % (len(AIR_PARTS), hole[0]["d"] if hole else float("nan")))
    tail = (" So the 3-D CFD of R3 still applies (the lid sits on the wall tops as before; R3.2 flanges are bolted dry with M3 x 12 and their "
            "outside seams taped - no gasket tape, nothing inside the section changes): core non-uniformity 0.80 %% at the model, laminar wall "
            "boundary layer ~2-3 mm at the model (thesis eq. 26: %.2f mm at 5 m/s), test-section speed 6.19 m/s at 100 %% PWM (CFD, 1.0 mm grid)."
            % pdz.design()[0]["flow"]["delta95_at_model_mm"])
    if not AIR_REF.exists():
        return ("Air-path comparison NOT run: %s is missing (make it with --make-air-path-reference <R3.1 tunnel_spec.json>)." % AIR_REF.name) + tail
    ref = json.loads(AIR_REF.read_text(encoding="utf-8"))
    diffs, removed = _compare(ref["parts"], ref["placements"])
    tap_ok, added = _tap_only(ref["parts"]) if "M08.holes" in diffs else (True, [])
    intended = {}
    if "M08.holes" in diffs and tap_ok:
        h = added[0]
        m08 = next(i for i in SPEC["instances"] if i["part"] == "M08" and i["origin"][1] > 0)
        intended["M08.holes"] = ("one Ø%g mm static-pressure tap added at X %.0f mm, Z %.0f mm (both copies; the P10 pod is glued airtight over it on +Y, "
                                 "the -Y one is taped over outside, so no air path is added)" % (h["d"], m08["origin"][0] + h["c"][0], m08["origin"][2] + h["c"][1]))
    if "R02" in removed:
        intended["R02 removed"] = ("exhaust wire guard dropped (budget); it is downstream of the fan, and the 1-D model still counts its "
                                   "~1.3 Pa loss, so the speed estimates are slightly conservative")
    unexpected = [d for d in diffs if d not in intended] + [p + " removed" for p in removed if p + " removed" not in intended]
    st = ("IDENTICAL" if not diffs and not removed else
          "IDENTICAL apart from the intended R3.2 changes" if not unexpected else "CHANGED (not intended): " + ", ".join(unexpected))
    out = "Air path vs R3.1 (`%s`: %s): **%s**." % (AIR_REF.name, what, st)
    if intended:
        out += " Intended R3.2 changes: " + "; ".join("%s - %s" % kv for kv in intended.items()) + "."
    if R3_SPEC.exists():                                    # original layout: compare with R3 directly as well
        r3 = json.loads(R3_SPEC.read_text(encoding="utf-8"))
        d3, rm3 = _compare({p: {k: r3["parts"][p].get(k) for k in GEO_KEYS} for p in AIR_PARTS if p in r3["parts"]},
                           {p: _placements(r3["instances"], p) for p in AIR_PARTS if p in r3["parts"]})
        out += " Air path vs R3 (live): %s." % (", ".join(d3 + [p + " removed" for p in rm3]) or "IDENTICAL")
    elif ref.get("r31_vs_r3"):
        head, _, rest = ref["r31_vs_r3"].partition(". Changed on purpose: ")
        rest = rest.split(" So the 3-D CFD")[0].rstrip(".").replace("top still at Z 119,", "top still at Z 119 mm,")
        out += (" R3.1 vs R3 (last R3.1 run of this check, 31 Oct 2026; the R3 spec is not in this package): %s; changed on purpose then: %s."
                % ("**IDENTICAL**" if "**IDENTICAL**" in head else head, rest))
    return out + tail


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--make-air-path-reference":
        print("written", make_air_path_reference(sys.argv[2]))
        sys.exit(0)
    res = run()
    res["air_path_check"] = air_path_check()
    (HERE / "measurement_chain.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    plots(res)
    report(res)
    t = res["target"]
    print("counts/N %.0f, sigma_off %.1f counts; cube @4 m/s: %.3f mN, SNR single %.1f, bracket %.0f -> %s" % (
        res["inputs"]["counts_per_N"], res["inputs"]["sigma_off_counts"], t["cube_F_N"] * 1000, t["snr_single"], t["snr_bracket"], "PASS" if t["pass"] else "FAIL"))
    for mdl, s in res["speed_summary"].items():
        print(mdl, s)
    for c in res["checks"]:
        print(c["from_to"], {k: v for k, v in c["verdict"].items()})
    print(res["air_path_check"])
