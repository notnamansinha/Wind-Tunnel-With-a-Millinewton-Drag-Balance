"""ENR206 wind tunnel R3.1 - design calculations that follow the KTH thesis step by step.

Reference: D. Baydono, S. Sleiman, "Portable wind tunnel design", KTH, Stockholm 2024
(equation numbers below are the thesis's). Order: the test section is sized from the
buyable 120 mm fan (eq. 20-21 inverted, on the fan's real Ø117 bore), then the thesis
chapter-4 order: contraction (eq. 1-3) -> settling chamber (eq. 31) -> honeycomb (eq. 4,
14-16) -> diffuser (eq. 18-19) -> fan section (eq. 20-21) -> flow (eq. 22-26).
Added: a check that the chosen fan really delivers the flow (fan curve vs. system losses,
low / nominal / high loss cases, leakage and fan-inlet penalty), after an independent review
(Holds_and_Validation/Independent_Paper_and_Fan_Check.md).

Run:  python paper_design.py   -> paper_design.json + paper_design_report.md + plots/
"""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT_PLOTS = HERE.parent / "Simulation" / "Airflow_and_Fan" / "plots"
CFM = 0.000471947   # m3/s per cfm

# ----------------------------------------------------------------------------- inputs
RHO = 1.20          # kg/m3, air at ~20 C (thesis uses 293.15 K)
NU = 1.52e-5        # m2/s, the value used in the thesis Appendix A
MU = RHO * NU
V3 = 5.0            # m/s, test-section design speed (thesis 4.7)
CR = 4.0            # contraction ratio (thesis 4.2: 4 chosen for portability, range 4-6)
ALPHA = 12.0        # deg, contraction wall angle (thesis 3.3, Hernandez 2013)
AR = 2.0            # diffuser area ratio (thesis 4.5, < 2.5)
THETA_RANGE = (5.0, 6.0, 7.0)   # deg, diffuser half angle (thesis 3.6: 5-7)
THETA = 5.0         # chosen: best pressure recovery inside the thesis range
DELTA = 2.0         # fan-to-test-section area ratio (thesis 4.6 uses 2; range 2-3)
LD_RATIO = 7.0      # honeycomb cell length / hydraulic diameter (thesis 4.4 uses 7; range 7-10)
MODEL_W = 12.0      # mm, widest model (cube 12 / sphere 13.54)
FAN_FRAME = 120.0   # mm, nominal size of the Arctic P12 Pro (frame)
FAN_BORE = 117.0    # mm, the fan's air opening = Arctic's recommended panel cut-out
FAN_HUB = 42.0      # mm, motor hub
STRAW_OD, STRAW_ID = 6.0, 5.4   # mm, paper straws (wall 0.3 assumed - MEASURE before cutting)
STRAW_LEN = 200.0   # mm, bought: paper straws 6 x 200 mm, 200 pcs
STRAW_WALL_ACCEPT = 0.5         # mm, R3.1 team decision: keep the 6 mm straws up to a 0.5 mm wall
T_WALL = 3.0        # mm, acrylic / MDF wall
# screens (inlet + turbulence screen): bought 120 GSM fibreglass net, 18 x 16 mesh per inch, ~0.3 mm strand
MESH_PER_IN = (18, 16)
MESH_STRAND = {"low": 0.25, "nominal": 0.30, "high": 0.36}   # mm; 0.36 is where the open area falls to the 0.57 limit
MESH_OPEN_MIN = 0.57


def r(x, n=2):
    return round(float(x), n)


def disc(d_mm):
    return math.pi * (d_mm / 1000) ** 2 / 4


def straw_beta(od, idd, n, side):
    """eq. 14-16 for round cells on the whole settling-chamber section (thesis Appendix B basis)."""
    return 1 - n * math.pi / 4 * (od ** 2 - idd ** 2) / side ** 2


def mesh_open_area(d_mm, per_in=MESH_PER_IN):
    """open-area ratio of a square-weave screen with strand diameter d and the given mesh counts per inch."""
    pa, pb = 25.4 / per_in[0], 25.4 / per_in[1]
    return (1 - d_mm / pa) * (1 - d_mm / pb)


def design():
    S = {}
    # ---------------- 3.2 / 4.1 test section (sized from the fan, eq. 20-21 inverted) -------
    A_bore = disc(FAN_BORE)
    a_max = math.sqrt(A_bore / DELTA) * 1000          # largest square that keeps delta >= 2 on the real bore
    a = 5 * math.floor(a_max / 5)                     # rounded down to a whole 5 mm -> 70
    A_ts = (a / 1000) ** 2
    S["test_section"] = {"a_max_for_delta2_mm": r(a_max), "side_mm": a, "area_m2": r(A_ts, 6),
                         "rule": "largest side with A_fan / A_ts >= 2 on the Ø%g fan bore (eq. 20-21), rounded down to 5 mm" % FAN_BORE,
                         "length_mm": 2 * a, "length_rule": "L = 2 x side (thesis 4.1: 400 mm for a 200 mm section)",
                         "min_width_for_model_mm": r(MODEL_W / 0.8), "model_width_ratio": r(MODEL_W / a, 3),
                         "check_model_le_0.8": MODEL_W <= 0.8 * a}
    # ---------------- 3.3 / 4.2 contraction -----------------------------------------
    Ai = A_ts * CR                                                # eq. 1
    h_tot = math.sqrt(Ai)
    h1 = (h_tot - math.sqrt(A_ts)) / 2                            # eq. 2
    L_c = h1 / math.tan(math.radians(ALPHA))                      # eq. 3
    S["contraction"] = {"CR": CR, "Ai_m2": r(Ai, 6), "h_tot_mm": r(h_tot * 1000, 2), "h1_mm": r(h1 * 1000, 2),
                        "alpha_deg": ALPHA, "L_mm": r(L_c * 1000, 2),
                        "all_CR": {str(c): r(math.sqrt(A_ts * c) * 1000, 1) for c in (4, 5, 6)}}
    # ---------------- 3.4 / 4.3 settling chamber ------------------------------------
    L_s = h_tot / 2                                               # eq. 31 (half the inlet hydraulic diameter)
    S["settling"] = {"side_mm": r(h_tot * 1000, 2), "L_mm": r(L_s * 1000, 2)}
    # ---------------- 3.5 / 4.4 honeycomb: paper straws filling the whole section ----
    H = h_tot * 1000
    D_h = STRAW_ID                                                # hydraulic diameter of a round cell = its bore
    L_h = LD_RATIO * D_h                                          # eq. 4
    n_side = int(H // STRAW_OD)                                   # 23 straws per row, square packing
    n_cells = n_side ** 2
    beta = straw_beta(STRAW_OD, STRAW_ID, n_cells, H)             # eq. 14-16, whole section (Appendix B basis)
    bores = n_cells * math.pi / 4 * STRAW_ID ** 2 / H ** 2
    id_min = math.sqrt(STRAW_OD ** 2 - 0.2 * H ** 2 / n_cells * 4 / math.pi)
    walls = []
    for w in (0.25, 0.30, 0.35, 0.40, 0.45, 0.50):
        idd = STRAW_OD - 2 * w
        walls.append({"wall_mm": w, "ID_mm": r(idd, 2), "beta": r(straw_beta(STRAW_OD, idd, n_cells, H), 3),
                      "L_cut_for_LD7_mm": math.ceil(LD_RATIO * idd)})
    fallback = []      # only if the wall is thicker than the accepted 0.5 mm: 8 mm straws (10 mm would leave ~7 mm before the screen)
    for od in (8.0,):
        idd = od - 2 * 0.5
        n = int(H // od) ** 2
        fallback.append({"OD_mm": od, "wall_mm": 0.5, "ID_mm": idd, "per_row": int(H // od), "cells": n,
                         "L_cut_mm": math.ceil(LD_RATIO * idd), "beta": r(straw_beta(od, idd, n, H), 3)})
    pieces = int(STRAW_LEN // math.ceil(L_h))
    id_acc = STRAW_OD - 2 * STRAW_WALL_ACCEPT
    S["honeycomb"] = {"cell": "paper straw OD %.1f / ID %.1f mm (wall 0.3 assumed), bought 6 x %g mm" % (STRAW_OD, STRAW_ID, STRAW_LEN), "D_h_mm": D_h,
                      "L_over_D": LD_RATIO, "L_mm": r(L_h, 2), "L_cut_mm": math.ceil(L_h),
                      "fills": "the whole %.0f x %.0f settling-chamber section (no frame inside the duct)" % (H, H),
                      "cells_square_packing": n_cells, "cells_per_side": n_side, "pack_width_mm": n_side * STRAW_OD,
                      "sigma_solidity": r(1 - beta, 3), "beta_porosity": r(beta, 3), "beta_basis": "whole settling-chamber section (thesis Appendix B)",
                      "bore_fraction": r(bores, 3), "check_beta_ge_0.8": beta >= 0.8,
                      "max_wall_for_beta_0.8_mm": r((STRAW_OD - id_min) / 2, 2), "wall_table": walls,
                      "accept_wall_max_mm": STRAW_WALL_ACCEPT, "beta_at_accept_wall": r(straw_beta(STRAW_OD, id_acc, n_cells, H), 3),
                      "bore_fraction_at_accept_wall": r(n_cells * math.pi / 4 * id_acc ** 2 / H ** 2, 3),
                      "L_over_D_at_accept_wall": r(math.ceil(L_h) / id_acc, 2),
                      "accept_rule": ("6 mm straws are kept up to a %.1f mm wall (team decision R3.1): porosity %.3f there, below the thesis 0.8 by %.0f %%; "
                                      "L/D %.1f stays inside 7-10; the fan check's high-loss case uses this wall." % (
                                          STRAW_WALL_ACCEPT, straw_beta(STRAW_OD, id_acc, n_cells, H), 100 * (0.8 - straw_beta(STRAW_OD, id_acc, n_cells, H)) / 0.8,
                                          math.ceil(L_h) / id_acc)),
                      "fallback_if_walls_thicker": fallback,
                      "straw_length_bought_mm": STRAW_LEN, "pieces_per_straw": pieces, "straws_needed": math.ceil(n_cells / pieces),
                      "position": "start of the settling chamber, fine screen at its end (thesis 5.4); held by 4 corner stops"}
    S["screen"] = {"material": "120 GSM fibreglass net (bought), %d x %d mesh per inch" % MESH_PER_IN,
                   "strand_mm": MESH_STRAND, "open_area": r(mesh_open_area(MESH_STRAND["nominal"]), 3),
                   "open_area_by_case": {k: r(mesh_open_area(v), 3) for k, v in MESH_STRAND.items()},
                   "required_min": MESH_OPEN_MIN, "check_open_ge_min": mesh_open_area(MESH_STRAND["nominal"]) >= MESH_OPEN_MIN,
                   "strand_at_limit_mm": r(next(d / 1000 for d in range(200, 600) if mesh_open_area(d / 1000) < MESH_OPEN_MIN), 3),
                   "gsm_check": "120 g/m2 over %.0f m of strand per m2 -> %.3f g/m of strand -> Ø%.2f mm solid-equivalent at 1.9 g/cm3; a coated yarn of ~0.3 mm (listing) is consistent" % (
                       1000 / (25.4 / MESH_PER_IN[0]) + 1000 / (25.4 / MESH_PER_IN[1]), 120 / (1000 / (25.4 / MESH_PER_IN[0]) + 1000 / (25.4 / MESH_PER_IN[1])),
                       math.sqrt(4 * 120 / (1000 / (25.4 / MESH_PER_IN[0]) + 1000 / (25.4 / MESH_PER_IN[1])) / 1.9 / math.pi))}
    # ---------------- 3.6 / 4.5 diffuser --------------------------------------------
    Dh1 = a / 1000
    L_d = {str(t): r(Dh1 * (math.sqrt(AR) - 1) / (2 * math.tan(math.radians(t))) * 1000, 2) for t in THETA_RANGE}   # eq. 18
    h_out = math.sqrt(Dh1 ** 2 * AR)                              # eq. 19
    R1, R2 = math.sqrt(A_ts / math.pi), math.sqrt(AR * A_ts / math.pi)
    th_eq = math.degrees(math.atan((R2 - R1) / (L_d[str(THETA)] / 1000)))
    S["diffuser"] = {"AR": AR, "theta_e_deg": THETA, "L_by_theta_mm": L_d, "L_mm": L_d[str(THETA)],
                     "h_out_mm": r(h_out * 1000, 2), "equivalent_cone_half_angle_deg": r(th_eq, 2),
                     "why_5deg": "lowest separation risk inside the thesis range; still compact"}
    # ---------------- 3.7 / 4.6 fan section -----------------------------------------
    A_fan = DELTA * A_ts                                          # eq. 20
    D_fan = 2 * math.sqrt(A_fan / math.pi)                        # eq. 21
    A_ann = disc(FAN_BORE) - disc(FAN_HUB)
    S["fan_section"] = {"delta": DELTA, "A_fan_m2": r(A_fan, 6), "D_fan_mm": r(D_fan * 1000, 2),
                        "chosen_fan": "Arctic P12 Pro, %g mm frame, Ø%g bore, Ø%g hub" % (FAN_FRAME, FAN_BORE, FAN_HUB),
                        "delta_on_bore": r(disc(FAN_BORE) / A_ts, 3), "delta_on_frame": r(disc(FAN_FRAME) / A_ts, 3),
                        "delta_on_blade_annulus_info": r(A_ann / A_ts, 3),
                        "check_delta_2_to_3_on_bore": 2 <= disc(FAN_BORE) / A_ts <= 3,
                        "note": "the fan sits on its own plate (M25, Ø%g opening) bolted to the diffuser exit flange (thesis 4.6)" % FAN_BORE}
    # ---------------- 3.8 / 4.7 flow calculations -----------------------------------
    A2 = Ai
    A4 = h_out ** 2
    v2 = A_ts * V3 / A2                                           # eq. 23
    v4 = A_ts * V3 / A4                                           # eq. 24
    v1 = A2 * v2 / Ai                                             # eq. 25 (A1 = A2)
    Q = A_ts * V3                                                 # eq. 22
    xs = np.linspace(1e-6, 2 * a / 1000, 400)
    d95 = 5 * xs / np.sqrt(V3 * xs / NU)                          # eq. 26
    S["flow"] = {"v3_mps": V3, "v1_mps": r(v1, 3), "v2_mps": r(v2, 3), "v4_mps": r(v4, 3),
                 "Q_m3s": r(Q, 5), "Q_cfm": r(Q / CFM, 1),
                 "delta95_max_mm": r(d95[-1] * 1000, 2), "delta95_at_model_mm": r(5 * (a / 1000) / math.sqrt(V3 * (a / 1000) / NU) * 1000, 2),
                 "Re_test_Dh": r(V3 * Dh1 / NU, 0), "Re_model": r(V3 * MODEL_W / 1000 / NU, 0)}
    # the thesis's own value, recomputed: its MATLAB code mixes cm for x with SI for U and nu
    x_cm = 40.0
    S["flow"]["thesis_check"] = {"thesis_reported_cm": 0.055, "same_code_value_cm": r(5 * x_cm / math.sqrt(5 * x_cm / 1.52e-5), 4),
                                 "consistent_SI_mm": r(5 * 0.4 / math.sqrt(5 * 0.4 / 1.52e-5) * 1000, 2)}
    return S, d95, xs


# ----------------------------------------------------------------------------- fan check
def fan_curve():
    """Arctic P12 Pro P/Q curve, extracted from the vector graph in Arctic's own spec sheet
    (Spec_Sheet_P12_Pro_EN.pdf page 2). Returns (Q m3/s, p Pa) at 3000 rpm (100 % PWM)."""
    raw = json.loads((HERE.parent / "build" / "fan" / "pq_raw.json").read_text())
    pts = np.array(raw["curve_pt"])
    cfm = (pts[:, 0] - 594.8) / 2.2143          # x calibrated from the 20...90 cfm tick labels
    mmh2o = (235.3 - pts[:, 1]) / 17.0          # y calibrated from the 0...8 mmH2O tick labels
    order = np.argsort(cfm)
    cfm, mmh2o = cfm[order], np.clip(mmh2o[order], 0, None)
    return cfm * CFM, mmh2o * 9.80665, cfm, mmh2o


# loss-model cases (sources in system_losses); "nominal" is the best estimate
CASES = {   # R3.1: screens = bought fibreglass net (open area from its strand), high case = straws with the accepted 0.5 mm wall
    "low": dict(K_in=0.3, K_mesh=1.0, d_w=MESH_STRAND["low"], beta_s=mesh_open_area(MESH_STRAND["low"]), hc="open", hc_x=1.0, diff="barlow",
                diff_x=1.0, con="barlow", walls="laminar", K_guard=0.2, leak=0.0, penalty=0.0),
    "nominal": dict(K_in=0.5, K_mesh=1.3, d_w=MESH_STRAND["nominal"], beta_s=mesh_open_area(MESH_STRAND["nominal"]), hc="open", hc_x=1.0,
                    diff="idelchik", diff_x=1.0, con="barlow", walls="laminar", K_guard=0.3, leak=0.02, penalty=0.05),
    "high": dict(K_in=0.5, K_mesh=2.1, d_w=MESH_STRAND["high"], beta_s=mesh_open_area(MESH_STRAND["high"]), hc="bores_thick_wall", hc_x=1.25,
                 diff="idelchik", diff_x=1.5, con="idelchik", walls="turbulent", K_guard=0.5, leak=0.05, penalty=0.15),
}


def overlap_square_circle(s, R):
    """area of a square (half side s) inside a circle (radius R), for s < R < s*sqrt(2)."""
    seg = R * R * math.acos(s / R) - s * math.sqrt(R * R - s * s)
    return math.pi * R * R - 4 * seg


def shah_fapp_re(x_plus):
    """Shah (1978) apparent Fanning friction for developing laminar flow in a round tube, x+ = L/(D Re)."""
    return 3.44 / math.sqrt(x_plus) + (16 + 1.25 / (4 * x_plus) - 3.44 / math.sqrt(x_plus)) / (1 + 0.00021 / x_plus ** 2)


def system_losses(S, Q, case="nominal"):
    """Total-pressure loss (Pa) from the inlet to the fan + guard at test-section flow Q (m3/s).
    Sources: Barlow, Rae & Pope (1999, cited by the thesis) for screens, contraction, diffuser;
    Idelchik (Handbook of Hydraulic Resistance) for inlet, pyramidal diffuser, contraction, grille;
    Shah & London (1978) for laminar flow in the straws. Leakage enters downstream of the test section."""
    c = CASES[case]
    a = S["test_section"]["side_mm"] / 1000
    H = S["settling"]["side_mm"] / 1000
    b = S["diffuser"]["h_out_mm"] / 1000
    A1, A3, A4 = H * H, a * a, b * b
    Qd = Q * (1 + c["leak"])                                 # flow downstream of the (sealed) test section
    A_ov = overlap_square_circle(b / 2, FAN_BORE / 2000)     # diffuser-exit square seen through the Ø117 plate opening
    A_ann = disc(FAN_BORE) - disc(FAN_HUB)
    v1, v3 = Q / A1, Q / A3
    q = lambda v: 0.5 * RHO * v * v
    out = {}
    out["inlet edge"] = c["K_in"] * q(v1)
    # wire / insect screens (Barlow eq. 3.43): K = K_mesh K_Rn sigma + sigma^2 / beta^2
    d_w, beta_s = c["d_w"] / 1000, c["beta_s"]
    sig_s = 1 - beta_s
    Re_w = v1 * d_w / (NU * beta_s)
    K_Rn = 0.785 * (Re_w / 241 + 1) ** -4 + 1.01
    K_scr = c["K_mesh"] * K_Rn * sig_s + sig_s ** 2 / beta_s ** 2
    out["inlet mesh"] = K_scr * q(v1)
    # straws: developing laminar flow (Shah), entry contraction, mixed-out exit (Borda-Carnot)
    hc = S["honeycomb"]
    D, L = hc["D_h_mm"] / 1000, hc["L_cut_mm"] / 1000
    if c["hc"] == "open":
        open_frac = hc["beta_porosity"]
    elif c["hc"] == "bores_thick_wall":                       # accepted worst straw: 0.5 mm wall -> ID 5.0, flow through the bores only
        D = (STRAW_OD - 2 * hc["accept_wall_max_mm"]) / 1000
        open_frac = hc["bore_fraction_at_accept_wall"]
    else:
        open_frac = hc["bore_fraction"]
    vc = v1 / open_frac
    Re_c = vc * D / NU
    f_app = 4 * shah_fapp_re(L / (D * Re_c)) / Re_c           # Darcy
    b_h = open_frac
    out["straw honeycomb"] = c["hc_x"] * (f_app * L / D + 0.5 * (1 - b_h) ** 0.75 + (1 - b_h) ** 2) * q(vc)
    out["corner stops"] = 0.03 * (v1 / 1.25) ** 2              # ~1 % blockage step
    out["turbulence screen"] = K_scr * q(v1)
    Re3 = v3 * a / NU
    f3 = 0.316 * Re3 ** -0.25
    if c["con"] == "barlow":
        out["contraction"] = 0.32 * f3 * (S["contraction"]["L_mm"] / 1000) / a * q(v3)
    else:
        out["contraction"] = 0.048 * q(v3)                    # Idelchik straight-wall confuser, 24 deg included
    L_ts = S["test_section"]["length_mm"] / 1000
    Re_L = v3 * L_ts / NU
    Cf = 1.328 / math.sqrt(Re_L) if c["walls"] == "laminar" else 0.074 * Re_L ** -0.2
    out["test-section walls"] = Cf * 4 * L_ts / a * q(v3)
    sting = 2e-3 * ((a / 2) - 6e-3) * 1.0                     # Ø2 rod from the floor to the cube
    out["model + sting"] = 1.05 * 1.05 * (144e-6 + sting) / A3 * q(v3)
    th = math.radians(S["diffuser"]["theta_e_deg"])
    vd = Qd / A3
    f_d = 0.316 * (vd * a / NU) ** -0.25
    K_f = f_d / (8 * math.sin(th)) * (1 - 1 / AR ** 2)
    if c["diff"] == "idelchik":
        K_ex = 4.0 * math.tan(th) ** 1.25 * (1 - 1 / AR) ** 2     # pyramidal diffuser, half angle
    else:
        t = S["diffuser"]["equivalent_cone_half_angle_deg"]
        K_e = (-0.09661 + 0.04672 * t) if t >= 1.5 else (0.1222 - 0.0459 * t + 0.02203 * t ** 2 + 0.003269 * t ** 3
                                                         - 0.0006145 * t ** 4 - 0.000028 * t ** 5 + 0.00002337 * t ** 6)
        K_ex = K_e * (1 - 1 / AR) ** 2
    out["diffuser"] = c["diff_x"] * (K_ex + K_f) * q(vd)
    # fan plate: the 99 sq exit is cut by the Ø117 opening (corners blocked) -> sudden contraction
    out["fan plate"] = 0.5 * (1 - A_ov / A4) ** 0.75 * q(Qd / A_ov)
    out["exhaust finger guard"] = c["K_guard"] * q(Qd / A_ann)
    return out, {"v1": v1, "v3": v3, "v_cell": vc, "v_fan_annulus": Qd / A_ann, "Re_cell": Re_c, "Re_test": Re3,
                 "A_plate_overlap_mm2": A_ov * 1e6}


def fan_p(Qf, pf, Qfan, speed):
    """fan static pressure at fan flow Qfan for a speed fraction (fan laws Q ~ N, p ~ N^2)."""
    return speed ** 2 * float(np.interp(Qfan / speed, Qf, pf, right=0.0))


def solve_Q(S, Qf, pf, speed, case="nominal", loss_x=1.0):
    """test-section flow where the fan (derated by the inlet penalty) meets the system loss."""
    c = CASES[case]
    lo, hi = 1e-6, Qf.max() * speed / (1 + c["leak"]) * 0.9999
    g = lambda Q: fan_p(Qf, pf, Q * (1 + c["leak"]), speed) * (1 - c["penalty"]) - loss_x * sum(system_losses(S, Q, case)[0].values())
    for _ in range(80):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if g(m) > 0 else (lo, m)
    return 0.5 * (lo + hi)


def speed_for(S, Qf, pf, Q_need, case="nominal"):
    """fan speed fraction that gives exactly Q_need in the test section."""
    lo, hi = 0.05, 1.5
    for _ in range(80):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if solve_Q(S, Qf, pf, m, case) < Q_need else (lo, m)
    return 0.5 * (lo + hi)


def pwm_of(rpm):
    return 5 + (rpm - 600) / (3000 - 600) * 95                # Arctic PWM curve: 600 rpm @ 5 %, 3000 @ 100 %


def fan_check(S):
    Qf, pf, cfm, mm = fan_curve()
    a2 = (S["test_section"]["side_mm"] / 1000) ** 2
    Q_need = S["flow"]["Q_m3s"]
    cases = {}
    for k in CASES:
        losses, vel = system_losses(S, Q_need, k)
        Qop = solve_Q(S, Qf, pf, 1.0, k)
        s5 = speed_for(S, Qf, pf, Q_need, k)
        c = CASES[k]
        cases[k] = {"loss_at_need_Pa": r(sum(losses.values()), 2), "loss_breakdown_Pa": {n: r(v, 3) for n, v in losses.items()},
                    "leakage": c["leak"], "fan_inlet_penalty": c["penalty"],
                    "fan_pressure_at_need_Pa": r(fan_p(Qf, pf, Q_need * (1 + c["leak"]), 1.0) * (1 - c["penalty"]), 2),
                    "v_test_100pct_mps": r(Qop / a2, 2), "Q_test_100pct_cfm": r(Qop / CFM, 1),
                    "Q_fan_100pct_cfm": r(Qop * (1 + c["leak"]) / CFM, 1),
                    "p_fan_100pct_Pa": r(fan_p(Qf, pf, Qop * (1 + c["leak"]), 1.0), 2),
                    "speed_margin_pct": r(100 * (Qop / a2 / V3 - 1), 1),
                    "v_test_if_fan_10pct_slow_mps": r(solve_Q(S, Qf, pf, 0.9, k) / a2, 2),
                    "rpm_for_5mps": r(3000 * s5, 0) if s5 <= 1.0 else None,
                    "pwm_for_5mps_pct": r(pwm_of(3000 * s5), 1) if s5 <= 1.0 else None,
                    "v_test_at_600rpm_mps": r(solve_Q(S, Qf, pf, 0.2, k) / a2, 2),
                    "velocities": {n: r(v, 3) for n, v in vel.items()}}
    N = cases["nominal"]
    p_need_raw = fan_p(Qf, pf, Q_need, 1.0)
    res = {"fan": "Arctic P12 Pro ACFAN00305A, 120 x 120 x 25, Ø117 bore, 12 V 0.33 A, 600-3000 rpm (PWM 5-100 %)",
           "fan_curve_source": "vector P/Q curve in Arctic spec sheet p.2 (6.86 mmH2O at 0 cfm ... 0 at 77.8 cfm), re-digitised independently",
           "Q_needed_m3s": r(Q_need, 5), "Q_needed_cfm": r(Q_need / CFM, 1),
           "system_loss_at_need_Pa": N["loss_at_need_Pa"], "system_loss_range_Pa": [cases["low"]["loss_at_need_Pa"], cases["high"]["loss_at_need_Pa"]],
           "fan_pressure_at_need_Pa": r(p_need_raw, 2), "pressure_ratio_at_need": r(p_need_raw / N["loss_at_need_Pa"], 2),
           "operating_point_100pct": {"Q_cfm": N["Q_test_100pct_cfm"], "Q_fan_cfm": N["Q_fan_100pct_cfm"], "p_Pa": N["p_fan_100pct_Pa"],
                                      "v_test_mps": N["v_test_100pct_mps"]},
           "rpm_for_design_speed": N["rpm_for_5mps"], "pwm_for_design_speed_pct": N["pwm_for_5mps_pct"],
           "v_test_at_600rpm_mps": N["v_test_at_600rpm_mps"], "speed_margin_pct": N["speed_margin_pct"],
           "loss_breakdown_at_need_Pa": N["loss_breakdown_Pa"], "velocities_at_need": N["velocities"], "cases": cases}
    sens = {}
    for k in (1.5, 2.0, 3.0):
        q_k = solve_Q(S, Qf, pf, 1.0, "nominal", k)
        sens["losses_x%g" % k] = {"Q_cfm": r(q_k / CFM, 1), "v_test_mps": r(q_k / a2, 2)}
    res["sensitivity_if_losses_are_higher"] = sens
    worst = solve_Q(S, Qf, pf, 0.9, "high") / a2
    res["worst_case_high_losses_fan_10pct_slow_mps"] = r(worst, 2)
    res["acceptance_test"] = ("assemble the air path (straws, both screens, fan plate; R3.2 has no fan guard - its loss stays in the model "
                              "as margin); at 100 % PWM read rpm (tach) and v_dp from the BMP280 pair (no anemometer); PASS if v >= 5.25 m/s")
    ok = all(cases[k]["v_test_100pct_mps"] >= V3 for k in cases)
    res["verdict"] = ("PREDICTED PASS (model, all three loss cases): full speed gives %.2f m/s (best estimate; range %.2f-%.2f), "
                      "+%.0f %% speed margin; 5 m/s needs ~%d rpm (~%.0f %% PWM). Confirm with the acceptance test."
                      % (N["v_test_100pct_mps"], cases["high"]["v_test_100pct_mps"], cases["low"]["v_test_100pct_mps"], N["speed_margin_pct"],
                         N["rpm_for_5mps"], N["pwm_for_5mps_pct"])) if ok else "CHECK: at least one loss case does not reach 5 m/s"
    return res, (Qf, pf, cfm, mm)


# ----------------------------------------------------------------------------- plots
def plots(S, F, d95, xs, curves):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    OUT_PLOTS.mkdir(parents=True, exist_ok=True)
    Qf, pf, cfm, mm = curves
    a = S["test_section"]["side_mm"]
    a2 = (a / 1000) ** 2
    Qn = S["flow"]["Q_m3s"]
    # 01 fan curve vs. required fan pressure (system loss seen by the fan: leakage + inlet penalty included)
    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    for s, ls in ((1.0, "-"), (0.8, "--"), (0.6, ":"), (0.4, "-.")):
        ax.plot(Qf * s / CFM, pf * s * s, ls, color="#1f6f8b", lw=1.6, label="fan @ %d rpm (Arctic curve)" % (3000 * s))
    grid = np.linspace(0.002, 0.040, 120)
    req = {}
    for k in CASES:
        c = CASES[k]
        req[k] = (grid * (1 + c["leak"]) / CFM, np.array([sum(system_losses(S, x, k)[0].values()) for x in grid]) / (1 - c["penalty"]))
    ax.fill_between(req["low"][0], req["low"][1], np.interp(req["low"][0], req["high"][0], req["high"][1]), color="#b0102b", alpha=0.13,
                    label="tunnel: low ... high estimate")
    ax.plot(*req["nominal"], color="#b0102b", lw=2, label="tunnel: best estimate")
    N = F["cases"]["nominal"]
    xo, yo = N["Q_fan_100pct_cfm"], N["p_fan_100pct_Pa"]
    ax.plot([xo], [yo], "o", color="k")
    ax.annotate("full speed (best estimate)\n%.1f cfm at the fan, %.1f Pa\n-> %.2f m/s in the test section" % (xo, yo, N["v_test_100pct_mps"]),
                (xo, yo), (18, 52), arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.axvline(S["flow"]["Q_cfm"], color="0.5", lw=1)
    ax.text(S["flow"]["Q_cfm"] + 0.8, 46, "needed for 5 m/s:\n%.1f cfm through\nthe test section" % S["flow"]["Q_cfm"], fontsize=7.5, color="0.25", ha="left", va="top")
    ax.set_xlabel("Airflow (cfm)")
    ax.set_ylabel("Static pressure (Pa)")
    ax.set_title("Arctic P12 Pro fan curve vs. tunnel system curve (%d x %d mm test section)" % (a, a), fontsize=9)
    ax.set_xlim(0, 85)
    ax.set_ylim(0, 72)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.2, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "01_fan_vs_system_curve.png", dpi=180)
    plt.close(fig)
    # 02 speed vs PWM (exact operating points at each speed)
    sp = np.linspace(0.2, 1.0, 33)
    fig, ax = plt.subplots(figsize=(6.4, 3.7))
    vv = {k: np.array([solve_Q(S, Qf, pf, s, k) / a2 for s in sp]) for k in CASES}
    pw = pwm_of(3000 * sp)
    ax.fill_between(pw, vv["high"], vv["low"], color="#1f6f8b", alpha=0.18, label="low ... high loss estimate")
    ax.plot(pw, vv["nominal"], color="#1f6f8b", lw=2, label="best estimate")
    ax.axhline(5.0, color="#b0102b", lw=1, ls="--")
    ax.text(7, 4.72, "design speed 5 m/s (thesis)", color="#b0102b", fontsize=8)
    ax.axhline(5.25, color="0.4", lw=0.8, ls=":")
    ax.text(7, 5.42, "acceptance test: >= 5.25 m/s at 100 % PWM", color="0.3", fontsize=7)
    ax.set_xlabel("PWM duty (%)  [600 rpm at 5 % ... 3000 rpm at 100 %]")
    ax.set_ylabel("Predicted test-section speed (m/s)")
    ax.set_title("Predicted speed vs. fan PWM (fan laws + system curve; measure v_dp with the BMP280 pair)", fontsize=9)
    ax.set_xlim(0, 100)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "02_speed_vs_pwm.png", dpi=180)
    plt.close(fig)
    # 03 boundary layer (eq. 26)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(xs * 1000, d95 * 1000, color="#1f6f8b", lw=2)
    ax.axvline(a, color="0.5", lw=1)
    ax.text(a + 2, d95.max() * 1000 * 0.3, "model station", fontsize=8, color="0.3")
    ax.set_xlabel("Distance along the test-section floor (mm)")
    ax.set_ylabel("Boundary layer thickness (mm)")
    ax.set_title("Thesis eq. (26): laminar boundary layer at 5 m/s (%d mm section)" % a, fontsize=9)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "03_boundary_layer_eq26.png", dpi=180)
    plt.close(fig)
    # 04 loss breakdown with low / high range
    lb = {k: F["cases"][k]["loss_breakdown_Pa"] for k in CASES}
    ks = list(lb["nominal"].keys())
    nom = np.array([lb["nominal"][k] for k in ks])
    lo = np.array([lb["low"][k] for k in ks])
    hi = np.array([lb["high"][k] for k in ks])
    fig, ax = plt.subplots(figsize=(6.6, 4.0))
    ax.barh(ks, nom, color="#1f6f8b", xerr=[np.clip(nom - lo, 0, None), np.clip(hi - nom, 0, None)], ecolor="0.3", capsize=3)
    ax.invert_yaxis()
    ax.set_xlabel("Pressure loss at 5 m/s (Pa)   bar = best estimate, whisker = low ... high")
    ax.set_title("Where the pressure goes: best estimate %.1f Pa (range %.1f-%.1f Pa)"
                 % (F["system_loss_at_need_Pa"], *F["system_loss_range_Pa"]), fontsize=9)
    ax.grid(alpha=0.3, axis="x")
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "04_loss_breakdown.png", dpi=180)
    plt.close(fig)
    # 05 honeycomb porosity vs straw wall thickness (eq. 14-16, whole-section basis)
    hc = S["honeycomb"]
    H = S["settling"]["side_mm"]
    w = np.linspace(0.15, 0.6, 50)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(w, [straw_beta(STRAW_OD, STRAW_OD - 2 * x, hc["cells_square_packing"], H) for x in w], color="#1f6f8b", lw=2,
            label="6 mm straws, %d cells" % hc["cells_square_packing"])
    for fb, ls in zip(hc["fallback_if_walls_thicker"], ("--", ":")):
        ax.plot(w, [straw_beta(fb["OD_mm"], fb["OD_mm"] - 2 * x, fb["cells"], H) for x in w], ls, color="#555555", lw=1.4,
                label="%g mm straws, %d cells (fallback)" % (fb["OD_mm"], fb["cells"]))
    ax.axhline(0.8, color="#b0102b", ls="--", lw=1)
    ax.text(0.16, 0.805, "thesis: porosity >= 0.8", color="#b0102b", fontsize=8)
    ax.axvline(hc["max_wall_for_beta_0.8_mm"], color="0.5", lw=0.8)
    ax.text(hc["max_wall_for_beta_0.8_mm"] + 0.005, 0.72, "6 mm straws OK up to\n%.2f mm wall" % hc["max_wall_for_beta_0.8_mm"], fontsize=7.5, color="0.3")
    ax.set_xlabel("Measured straw wall thickness (mm)")
    ax.set_ylabel("Porosity beta (whole %d x %d section)" % (H, H))
    ax.set_title("Honeycomb porosity, thesis eq. (14)-(16) - measure your straws", fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "05_straw_porosity_vs_wall.png", dpi=180)
    plt.close(fig)
    # 06 delta (eq. 20) vs test-section side: why 70 mm
    sides = np.linspace(55, 90, 200)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(sides, disc(FAN_BORE) / (sides / 1000) ** 2, color="#1f6f8b", lw=2, label="on the Ø%g fan bore (used)" % FAN_BORE)
    ax.plot(sides, disc(FAN_FRAME) / (sides / 1000) ** 2, "--", color="#555555", lw=1.3, label="on the %g mm frame size" % FAN_FRAME)
    ax.axhspan(2, 3, color="#2e8b57", alpha=0.12, label="thesis range 2 ... 3 (eq. 20)")
    ax.axvline(a, color="#b0102b", lw=1.2)
    ax.text(a + 0.6, 3.25, "chosen a = %d mm\ndelta = %.2f" % (a, S["fan_section"]["delta_on_bore"]), color="#b0102b", fontsize=8)
    ax.set_xlabel("Test-section side a (mm)")
    ax.set_ylabel("A_fan / A_test  (delta)")
    ax.set_title("Thesis eq. (20)-(21): test section that suits the 120 mm fan", fontsize=9)
    ax.set_ylim(1.3, 4.0)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(OUT_PLOTS / "06_delta_vs_test_side.png", dpi=180)
    plt.close(fig)


# ----------------------------------------------------------------------------- report
def report(S, F):
    t, c, s, h, d, f, fl = (S[k] for k in ("test_section", "contraction", "settling", "honeycomb", "diffuser", "fan_section", "flow"))
    L = []
    w = L.append
    w("# Design calculations (R3.2; air path unchanged since R3.1) - following the KTH thesis step by step\n")
    w("Source: Baydono & Sleiman, *Portable wind tunnel design*, KTH 2024. Equation numbers are the thesis's. "
      "The test section is sized from the 120 mm fan (eq. 20-21 inverted), then the thesis chapter-4 order is followed.\n")
    w("## 1. Test section (thesis 3.2 / 4.1, eq. 20-21)")
    w("- Purpose: drag on 12 mm models + flow visualisation. Model width <= 0.8 x tunnel width -> width >= %.0f mm." % t["min_width_for_model_mm"])
    w("- Fan rule A_fan / A_ts >= 2, with A_fan on the fan's real Ø%g bore (Arctic's cut-out): largest square = %.1f mm -> rounded down to 5 mm: **side a = %d mm**." % (FAN_BORE, t["a_max_for_delta2_mm"], t["side_mm"]))
    w("- Length = 2 x side (thesis ratio 400/200) -> **%d mm**. Model width ratio %.2f (limit 0.8)." % (t["length_mm"], t["model_width_ratio"]))
    w("\n## 2. Contraction (thesis 3.3 / 4.2, eq. 1-3)")
    w("- eq. 1: A_i = A_c x CR = %.6f m2 (CR = %g) -> h_tot = %.1f mm.  (CR 5 / 6 would give %s / %s mm.)" % (c["Ai_m2"], c["CR"], c["h_tot_mm"], c["all_CR"]["5"], c["all_CR"]["6"]))
    w("- eq. 2: h1 = (h_tot - sqrt(A_c)) / 2 = %.2f mm." % c["h1_mm"])
    w("- eq. 3: L = h1 / tan(alpha), alpha = %g deg -> **L = %.2f mm**." % (c["alpha_deg"], c["L_mm"]))
    w("\n## 3. Settling chamber (thesis 3.4 / 4.3, eq. 31)")
    w("- Side = h_tot = **%.0f mm**. Length L_s = h_tot / 2 = **%.1f mm** (honeycomb at its start, screen at its end, thesis 5.4)." % (s["side_mm"], s["L_mm"]))
    w("\n## 4. Honeycomb with paper straws (thesis 3.5 / 4.4, eq. 4, 14-16)")
    w("- Cell = %s; hydraulic diameter of a round cell = its bore = %.1f mm." % (h["cell"], h["D_h_mm"]))
    w("- eq. 4: L / D = %g -> L = %.1f mm -> **cut straws to %d mm** (%d pieces per %g mm straw)." % (h["L_over_D"], h["L_mm"], h["L_cut_mm"], h["pieces_per_straw"], h["straw_length_bought_mm"]))
    w("- The straws fill %s: %d x %d = **%d straws** (pack %.0f mm wide) -> %d straws needed (the 200-piece pack gives spares)." % (h["fills"], h["cells_per_side"], h["cells_per_side"], h["cells_square_packing"], h["pack_width_mm"], h["straws_needed"]))
    w("- eq. 14-16 on the %s: solidity %.3f -> **porosity beta = %.3f** (thesis >= 0.8: %s). Straw bores alone are %.0f %% of the section." % (h["beta_basis"], h["sigma_solidity"], h["beta_porosity"], "PASS" if h["check_beta_ge_0.8"] else "FAIL", 100 * h["bore_fraction"]))
    w("- **Measure the straw wall first.** Porosity 0.8 holds up to a %.2f mm wall. %s Only above %.1f mm: use %s "
      "(set STRAW_OD / STRAW_ID above and regenerate: the straw length, corner stops and drawings follow)." % (
        h["max_wall_for_beta_0.8_mm"], h["accept_rule"], h["accept_wall_max_mm"],
        " or ".join("%g mm straws (%d cells, cut %d mm, beta %.2f)" % (x["OD_mm"], x["cells"], x["L_cut_mm"], x["beta"]) for x in h["fallback_if_walls_thicker"])))
    w("- Position: %s." % h["position"])
    sc = S["screen"]
    w("- Screens: %s, strand ~%.2f mm -> open area **%.3f** (needed >= %.2f: %s; %.2f / %.2f for the %.2f / %.2f mm strands of the low / high loss cases; "
      "the open area reaches %.2f at a %.3f mm strand). %s." % (sc["material"], sc["strand_mm"]["nominal"], sc["open_area"], sc["required_min"],
                                                                 "PASS" if sc["check_open_ge_min"] else "FAIL", sc["open_area_by_case"]["low"],
                                                                 sc["open_area_by_case"]["high"], sc["strand_mm"]["low"], sc["strand_mm"]["high"],
                                                                 sc["required_min"], sc["strand_at_limit_mm"], sc["gsm_check"]))
    w("\n## 5. Diffuser (thesis 3.6 / 4.5, eq. 18-19)")
    w("- AR = %g. eq. 18 rearranged, L = D_h1 (sqrt(AR) - 1) / (2 tan theta_e): 5 deg -> %s mm, 6 deg -> %s mm, 7 deg -> %s mm." % (d["AR"], d["L_by_theta_mm"]["5.0"], d["L_by_theta_mm"]["6.0"], d["L_by_theta_mm"]["7.0"]))
    w("- Chosen theta_e = %g deg (%s) -> **L = %.2f mm**. Equivalent-cone half angle %.2f deg." % (d["theta_e_deg"], d["why_5deg"], d["L_mm"], d["equivalent_cone_half_angle_deg"]))
    w("- eq. 19: h = sqrt(D_h1^2 x AR) = **%.2f mm** exit side." % d["h_out_mm"])
    w("\n## 6. Fan section (thesis 3.7 / 4.6, eq. 20-21)")
    w("- eq. 20: A_fan = delta x A_ts = %g x %.6f = %.6f m2; eq. 21: D_fan = %.1f mm -> a 120 mm PC fan." % (f["delta"], t["area_m2"], f["A_fan_m2"], f["D_fan_mm"]))
    w("- Chosen: %s. delta = **%.2f on the bore** (%.2f on the frame size) -> inside the thesis range 2-3. "
      "(On the blade annulus only, bore minus hub: %.2f - for information.)" % (f["chosen_fan"], f["delta_on_bore"], f["delta_on_frame"], f["delta_on_blade_annulus_info"]))
    w("- %s." % f["note"])
    w("\n## 7. Flow (thesis 3.8 / 4.7, eq. 22-26)")
    w("- v3 = %g m/s (thesis). eq. 23: v2 = %.3f m/s; eq. 25: v1 = %.3f m/s; eq. 24: v4 = %.3f m/s." % (fl["v3_mps"], fl["v2_mps"], fl["v1_mps"], fl["v4_mps"]))
    w("- eq. 22: flow needed Q = A3 v3 = %.5f m3/s = **%.1f cfm**." % (fl["Q_m3s"], fl["Q_cfm"]))
    w("- eq. 26 boundary layer: %.2f mm at the model, %.2f mm at the end of the test section (%.1f %% of the height) - small." % (fl["delta95_at_model_mm"], fl["delta95_max_mm"], 100 * fl["delta95_max_mm"] / t["side_mm"]))
    tc = fl["thesis_check"]
    w("- Note on the thesis's own value: its Appendix A code returns %.4f, which the thesis reports as cm, because x is entered in cm while U and nu are SI; "
      "in consistent SI units the same formula gives %.2f mm for its 40 cm section." % (tc["same_code_value_cm"], tc["consistent_SI_mm"]))
    w("- Duct Reynolds number (test section, D_h) %d; model Reynolds number %d." % (fl["Re_test_Dh"], fl["Re_model"]))
    w("\n## 8. Does the chosen fan really work? (added check)")
    w("- Fan: %s. Curve: %s." % (F["fan"], F["fan_curve_source"]))
    w("- Needed: %.1f cfm. Tunnel loss at that flow: **%.1f Pa best estimate (range %.1f-%.1f Pa)**; the fan gives %.1f Pa there (pressure ratio %.1f)." % (
        F["Q_needed_cfm"], F["system_loss_at_need_Pa"], F["system_loss_range_Pa"][0], F["system_loss_range_Pa"][1], F["fan_pressure_at_need_Pa"], F["pressure_ratio_at_need"]))
    w("\n| Loss case | Loss at 5 m/s (Pa) | Leakage / fan-inlet penalty | Full speed -> test speed | Speed margin | 5 m/s needs | Fan 10 % slow |")
    w("|---|---|---|---|---|---|---|")
    for k, v in F["cases"].items():
        w("| %s | %.1f | %.0f %% / %.0f %% | %.2f m/s | %+.0f %% | %s | %.2f m/s |" % (k, v["loss_at_need_Pa"], 100 * v["leakage"], 100 * v["fan_inlet_penalty"], v["v_test_100pct_mps"],
                                                                               v["speed_margin_pct"], ("%d rpm, %.0f %% PWM" % (v["rpm_for_5mps"], v["pwm_for_5mps_pct"])) if v["rpm_for_5mps"] else "cannot",
                                                                               v["v_test_if_fan_10pct_slow_mps"]))
    w("\n- Slowest stable speed (600 rpm, 5 %% PWM) gives about %.2f m/s." % F["v_test_at_600rpm_mps"])
    w("- Loss breakdown, best estimate (Pa): " + "; ".join("%s %.2f" % (k, v) for k, v in F["loss_breakdown_at_need_Pa"].items()) + ".")
    w("- Robustness: if the real losses were 1.5 / 2 / 3 x the best estimate, full speed would still give " + " / ".join("%.2f" % v["v_test_mps"] for v in F["sensitivity_if_losses_are_higher"].values()) + " m/s.")
    w("- Worst stack-up (high losses + 5 %% leakage + 15 %% inlet penalty + fan 10 %% slow): %.2f m/s." % F["worst_case_high_losses_fan_10pct_slow_mps"])
    w("- **%s**" % F["verdict"])
    w("- Acceptance test (first thing after the air path is glued): %s." % F["acceptance_test"])
    (HERE / "paper_design_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    S, d95, xs = design()
    F, curves = fan_check(S)
    S["fan_check"] = F
    (HERE / "paper_design.json").write_text(json.dumps(S, indent=1), encoding="utf-8")
    plots(S, F, d95, xs, curves)
    report(S, F)
    print(json.dumps({k: S[k] for k in ("test_section", "settling", "contraction", "diffuser", "fan_section")}, indent=1))
    print(json.dumps({k: v for k, v in S["honeycomb"].items() if k not in ("wall_table",)}, indent=1))
    print(json.dumps(S["flow"], indent=1))
    print(json.dumps({k: v for k, v in F.items() if k not in ("velocities_at_need", "cases")}, indent=1))
    for k, v in F["cases"].items():
        print(k, {x: y for x, y in v.items() if x not in ("loss_breakdown_Pa", "velocities")})
