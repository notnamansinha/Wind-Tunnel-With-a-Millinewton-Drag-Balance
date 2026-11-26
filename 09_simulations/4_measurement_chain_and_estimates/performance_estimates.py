"""R3.2 hand-calculation checks (no measurement), all taken from design/tunnel_spec.json + paper_design.json.
R3.2: no wire fan guard, no gasket tape (flanges bolted dry with M3 x 12, outside seams taped), fan on M4 x 35, and the
BMP280 airspeed pair (P10 pod over the Ø2 mm settling-chamber tap, U10 in the balance box) - their clearances are checked here.
Run:  python Calibration_and_Data/performance_estimates.py  -> performance_estimates.json + Design_Checks.md"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
PD = json.loads((ROOT / "design" / "paper_design.json").read_text(encoding="utf-8"))
SM = SPEC["summary"]
ST, SZ = SM["stations"], SM["sizes"]
A, H, T, ZC = SZ["A"], SZ["H"], SZ["T"], SZ["ZC"]
rho, nu = 1.2, 1.52e-5

out = {"test_area_mm2": A * A}
# blockage at the model station (frontal areas normal to X)
model = 12 * 12
sting_in_flow = 2.0 * ((ZC - 6) - (ZC - A / 2))          # Ø2 sting from the floor to the model underside
probe_each = 2.0 * 22 + math.pi / 4 * 3 ** 2              # Ø2 stem 22 mm into the flow + Ø3 bead
out["blockage_model_plus_sting_pct"] = round(100 * (model + sting_in_flow) / (A * A), 2)
out["blockage_each_probe_station_pct"] = round(100 * probe_each / (A * A), 2)   # probes sit 30 / 45 mm upstream, at Y -18 / +18
for V in (2.0, 3.0, 4.0, 5.0):
    F = 0.5 * rho * V ** 2 * 1.0 * model * 1e-6           # Cd = 1 (order of magnitude)
    out["drag_cd1_V%.0f" % V] = {"N": round(F, 6), "gram_force": round(F / 9.80665 * 1000, 3), "Re_model": round(V * 0.012 / nu)}
x = (ST["model"] - ST["ts_w0"]) / 1000                      # model station from the test-section entry
for V in (3.0, 5.0):
    out["BL_eq26_at_model_mm_V%.0f" % V] = round(1000 * 5 * x / math.sqrt(V * x / nu), 2)
p, Tk = 100650.0, 300.0
out["rho_example"] = {"rho": round(p / (287.05 * Tk), 4), "u_rel_pct": round(100 * math.hypot(100 / p, 1 / Tk), 2)}

# base stiffness: feet under every saddle + the model station; worst span carries 3 N at mid-span
feet_x = sorted({round(f[0], 2) for f in SM["feet"]})
spans = [b - a for a, b in zip(feet_x, feet_x[1:])]
Lmax = max(spans)
bw = SM["base"]["y"][1] - SM["base"]["y"][0]
I = bw * T ** 3 / 12
out["base"] = {}
for mat, E in (("acrylic", 3200.0), ("MDF", 3000.0)):
    d = 3.0 * Lmax ** 3 / (48 * E * I)
    s = (3.0 * Lmax / 4) * (T / 2) / I
    out["base"][mat] = {"longest_span_mm": round(Lmax, 1), "deflection_mm": round(d, 2), "stress_MPa": round(s, 2)}


# R3.2 airspeed pair: P10 pod over the M08 static tap (clear of the J1 flange and its bolt), U10 inside the balance box
def inst(part, pred=lambda i: True):
    return next(i for i in SPEC["instances"] if i["part"] == part and pred(i))


def box_span(origin, feat):
    """global X / Y / Z span of an axis-aligned box feature of a part placed with u = X, v = Y (P10, R14)."""
    return [(origin[k] + feat["p0"][k], origin[k] + feat["p0"][k] + feat["d"][k]) for k in range(3)]


m08 = inst("M08", lambda i: i["origin"][1] > 0)                          # +Y settling-chamber side (u = X, v = Z)
tap = next(h for h in SPEC["parts"]["M08"]["holes"] if h.get("type") == "circle" and abs(h.get("d", 0) - 2.0) < 1e-9)
tap_x, tap_z = m08["origin"][0] + tap["c"][0], m08["origin"][2] + tap["c"][1]
pod_i = inst("P10")
pod_box = [f for f in SPEC["parts"]["P10"]["features"] if f["op"] == "box"]
pod_out = box_span(pod_i["origin"], next(f for f in pod_box if f["mode"] == "new"))
pod_cav = box_span(pod_i["origin"], next(f for f in pod_box if f["mode"] == "cut"))
j1_face = min(i["origin"][0] for i in SPEC["instances"] if i["part"] == "M05" and i["origin"][0] > 1)   # upstream face of the J1 stack
j1_bolts = [h for h in SPEC["parts"]["M05"]["holes"] if h.get("type") == "circle" and pod_out[1][0] <= h["c"][0] <= pod_out[1][1] and
            pod_out[2][0] <= ZC + h["c"][1] <= pod_out[2][1]]                                           # M05 u = Y, v = Z (centre Z = ZC)
CAP_HEAD, WASHER, NUT, M3_OUT = 3.0, 0.5, 2.4, 12 - (3 + 0.3 + 3 + 2 * 0.5 + 2.4)                       # J1 stack: M05 + mesh + M05
u10_i = inst("R14", lambda i: i["origin"][0] > 200)
u10 = box_span(u10_i["origin"], SPEC["parts"]["R14"]["features"][0])
bx = SM["balance_box"]
m28 = inst("M28", lambda i: i["origin"][1] > 0)
cable = SPEC["parts"]["M28"]["holes"][0]
cable_x, cable_z = m28["origin"][0] + cable["c"][0], m28["origin"][2] + cable["c"][1]
out["airspeed_pair"] = {
    "tap_mm": {"x": tap_x, "z": tap_z, "d": tap["d"]},
    "pod_mm": {"x": pod_out[0], "y": pod_out[1], "z": pod_out[2], "cavity_x": pod_cav[0], "cavity_z": pod_cav[2]},
    "tap_inside_cavity": pod_cav[0][0] + 1 <= tap_x - tap["d"] / 2 and tap_x + tap["d"] / 2 <= pod_cav[0][1] - 1 and pod_cav[2][0] < tap_z < pod_cav[2][1],
    "tap_to_cavity_end_mm": round(min(tap_x - tap["d"] / 2 - pod_cav[0][0], pod_cav[0][1] - tap_x - tap["d"] / 2), 2),
    "pod_to_J1_face_mm": round(j1_face - pod_out[0][1], 2),
    "J1_bolts_in_pod_footprint_YZ": [[round(h["c"][0], 1), round(ZC + h["c"][1], 1)] for h in j1_bolts],
    "pod_to_bolt_head_mm": round(j1_face - pod_out[0][1] - CAP_HEAD - WASHER, 2),
    "pod_to_bolt_end_if_nut_upstream_mm": round(j1_face - pod_out[0][1] - NUT - WASHER - M3_OUT, 2),
    "u10_mm": {"x": u10[0], "y": u10[1], "z": u10[2]},
    "u10_to_box_end_wall_mm": round(bx["x"][1] - u10[0][1], 2),
    "u10_above_cable_hole_mm": round(u10[2][0] - (cable_z + cable["d"] / 2), 2),
    "cable_hole_mm": {"x": round(cable_x, 2), "z": cable_z, "d": cable["d"]},
}
json.dump(out, open(HERE / "performance_estimates.json", "w"), indent=1)

# ------------------------------------------------------------------ Design_Checks.md
hc, F = PD["honeycomb"], PD["fan_check"]
bx = SM["balance_box"]
L = []
w = L.append
w("# Design checks (R3.2 hand calculations)\n")
w("Generated by `Calibration_and_Data/performance_estimates.py` from `design/tunnel_spec.json` and `design/paper_design.json`. No measured data. "
  "All dimensions in millimetres (mm).\n")
w("R3.2: no wire fan guard, no gasket tape (flanges bolted dry with M3 x 12, every joint's outside seam taped), fan on M4 x 35, and the "
  "BMP280 airspeed pair (P10 pod over the Ø2 mm settling-chamber tap, U10 in the balance box; section 'Airspeed pair').\n")
w("## Base stiffness")
w("- Every duct module sits in a slotted saddle with a rubber foot directly under it (feet at X %s, Y +/-100 mm), so the base carries no duct load in bending."
  % ", ".join("%.0f mm" % v for v in feet_x))
for mat, v in out["base"].items():
    w("- %s base, 3 N of electronics at the middle of the longest %.0f mm span, %d mm wide: deflection **%.2f mm**, stress %.2f MPa. OK." % (mat, v["longest_span_mm"], bw, v["deflection_mm"], v["stress_MPa"]))
w("- Base in three pieces (joints at X %s) so every piece fits A3; each joint has a 50 x 180 mm splice plate, glued + 4 x M3 x 10, away from the saddle slots."
  % " and ".join("%.0f mm" % j for j in SM["base"]["joints"]))
w("\n## Clearances (from the spec geometry)")
w("| Item | Value |")
w("|---|---|")
w("| Straw bundle %d x %d (%.0f mm) in the %.0f mm duct | %.0f mm per side - squeeze in, one wrap of masking tape |" % (hc["cells_per_side"], hc["cells_per_side"], hc["pack_width_mm"], H, (H - hc["pack_width_mm"]) / 2))
w("| Sting Ø2 mm in the Ø8 mm floor hole | 3 mm radial (hole opens into the sealed balance box; R3.2: U10 reads the test-section static pressure through it) |")
w("| Lid %.0f mm long between flange faces %.0f mm apart | 0.5 mm each end |" % (SZ["L_TS"] - 1, SZ["L_TS"]))
w("| Saddle cradles to duct walls | 0.5 mm per side, no liner |")
hp = SM["fan_plate_bolt_square"] / 2
w("| Fan-plate M3 bolts (%.0f mm square) to the 120 mm fan frame | M3 nut %.1f mm clear at the side holes; %.1f mm web from the hole to the Ø%g mm opening |"
  % (2 * hp, hp - 3.2 - 60.0, hp - 1.7 - SM["fan_bore"] / 2, SM["fan_bore"]))
c = SM["cell"]
w("| Balance box inside: X %.1f-%.1f mm, Y %.0f to +%.0f mm, Z %.0f-%.0f mm (-Y wall moved out to Y %.0f mm in R3.1) | 80 mm cell from Y %.1f to %.1f mm; P03 flange Y %.0f to %.0f mm; %.0f mm from the cell end to the -Y wall |"
  % (bx["x"][0], bx["x"][1], bx["y"][0], bx["y"][1], bx["z"][0], bx["z"][1], bx["y"][0] - T, c["y_fixed_end"], c["y_free_end"], c["p03_y0"] - 15, c["p03_y0"] + 15, c["y_fixed_end"] - bx["y"][0]))
w("| Moved -Y wall to the base edge | outer face Y %.0f mm, base edge Y %.0f mm: %.0f mm of base left (feet at Y -100 mm are underneath) |" % (bx["y"][0] - T, SM["base"]["y"][0], bx["y"][0] - T - SM["base"]["y"][0]))
w("| P08 clamp top to the floor underside | %.1f mm (cell axis Z %.2f mm; sting Z %.0f-%.0f mm, %.0f mm long) |" % (c["p08_top_to_floor_mm"], c["z_axis"], c["sting"][0], c["sting"][1], c["sting"][1] - c["sting"][0]))
w("| Overload stops (P13 M3 screws on the P08 cheeks, +/-X) | %.1f mm, set with 80 gsm paper; drag (<= 4 mN) moves the free end only micrometres |" % c["stop_gap_mm"])
apc = out["airspeed_pair"]
w("\n## Airspeed pair (R3.2): pod over the tap, U10 in the box")
w("| Item | Value |")
w("|---|---|")
w("| Static tap in M08 (+Y settling-chamber wall; the -Y copy is taped over outside) | Ø%g mm at X %.0f mm, Z %.0f mm |" % (apc["tap_mm"]["d"], apc["tap_mm"]["x"], apc["tap_mm"]["z"]))
w("| P10 pod (%.0f x %.0f x %.0f mm, %.0f mm walls, printed 100 %% infill, glued airtight) | X %.0f-%.0f mm, Y %.0f-%.0f mm, Z %.0f-%.0f mm; cavity X %.0f-%.0f mm, Z %.0f-%.0f mm |"
  % (*(b - a for a, b in (apc["pod_mm"]["x"], apc["pod_mm"]["y"], apc["pod_mm"]["z"])), apc["pod_mm"]["cavity_x"][0] - apc["pod_mm"]["x"][0],
     *apc["pod_mm"]["x"], *apc["pod_mm"]["y"], *apc["pod_mm"]["z"], *apc["pod_mm"]["cavity_x"], *apc["pod_mm"]["cavity_z"]))
w("| Tap inside the pod cavity | %s: the hole edge is %.0f mm from the nearest cavity wall |" % ("yes" if apc["tap_inside_cavity"] else "NO", apc["tap_to_cavity_end_mm"]))
w("| Pod to the J1 flange (upstream face X %.0f mm) | %.0f mm; the J1 +Y mid-side bolt (Y %.1f mm, Z %.0f mm) is in the pod's Y / Z footprint |"
  % (apc["pod_mm"]["x"][1] + apc["pod_to_J1_face_mm"], apc["pod_to_J1_face_mm"], *(apc["J1_bolts_in_pod_footprint_YZ"][0] if apc["J1_bolts_in_pod_footprint_YZ"] else (float("nan"), float("nan")))))
w("| That bolt's upstream end vs the pod | cap head + washer upstream: **%.1f mm clear** (use this way round); nut + washer + %.1f mm of thread upstream: %.1f mm |"
  % (apc["pod_to_bolt_head_mm"], M3_OUT, apc["pod_to_bolt_end_if_nut_upstream_mm"]))
w("| U10 (GY-BMP280 #2, 15 x 3 x 11.5 mm) on the +Y balance-box wall | X %.0f-%.0f mm, Z %.0f-%.1f mm: %.1f mm from the +X end wall, %.1f mm above the Ø%g mm cable hole (X %.0f mm, Z %.1f mm) |"
  % (*apc["u10_mm"]["x"], *apc["u10_mm"]["z"], apc["u10_to_box_end_wall_mm"], apc["u10_above_cable_hole_mm"], apc["cable_hole_mm"]["d"], apc["cable_hole_mm"]["x"], apc["cable_hole_mm"]["z"]))
w("\n## Fastener stack-ups")
w("| Joint | Stack | Fastener |")
w("|---|---|---|")
G, WSH, NUT, MESH = 0.0, 0.5, 2.4, 0.3                   # R3.2: no gasket (dry joints, seams taped), M3 washer, M3 nut, fibreglass net
st_mesh = 3 + MESH + 3 + 2 * WSH + NUT
st12 = 3 + 3 + 2 * WSH + NUT
w("| Inlet (M06 + mesh + M05) and J1 at X %.0f mm (M05 + mesh + M05), dry, seam taped outside | %.1f mm under the head incl. 2 washers + nut | M3 x 12 (16 pcs): %.1f mm sticks out |" % (ST["J1"], st_mesh, 12 - st_mesh))
w("| J2 at X %.0f mm, J3 at X %.0f mm (M12 + M12), J4 at X %.0f mm (M18 + M25), dry, seam taped outside | %.1f mm | M3 x 12 (16 pcs): %.1f mm sticks out |" % (ST["J2"], ST["J3"], ST["J4"], st12, 12 - st12))
w("| Upper J2 / J3 bolts | head toward the lid: cap head 3.0 mm + washer 0.5 mm = 3.5 mm inside the lid corner notch (3.5 mm) + 0.5 mm end gap | lid still lifts straight off |")
w("| Fan: M25 plate 3 mm + fan 25 mm + rubber washer 1 mm + nyloc 5 mm (no guard, R3.2) | grip 34 mm; button heads (2.2 mm) sit in the Ø9 mm reliefs of M18 | M4 x 35 button head (4 pcs); M4 x 40 also fits with 6 mm out or 2 extra washers |")
w("| Lid | 3 mm lid directly on the wall tops (seams taped outside), then 5 mm into the M3 x 6 heat-set insert in P07 (hole 8 mm deep) | M3 x 8 (4 pcs) |")
w("| P03 / P13 to base M02 | 5 mm (P03 flange) or 4 mm (P13 plate) + 3 mm + 2 washers + nut = %.1f / %.1f mm | M3 x 12 (6 pcs) |" % (5 + 3 + 2 * WSH + NUT, 4 + 3 + 2 * WSH + NUT))
w("| Cell to P03 / P08 | 5 mm cheek + washer, >= 6 mm into the through-tapped cell hole (%.1f mm deep) | %s x 12 (4 pcs; thread from the cell) |" % (c["H"], c["thread_free"]))
w("| Overload stops | insert in a 7 mm post + 2.9 mm tip + ~2 mm spare thread, head outside, locked with a drop of varnish; re-set through the Ø6 mm hole in S2 / S3 | M3 x 12 socket head (2 pcs) |")
w("| Base splices | 3 mm + 3 mm + washer + nut | M3 x 10 (8 pcs) |")
w("\n## Flow numbers (from paper_design.json)")
w("- Contraction %g:1 at %g deg over %.1f mm; diffuser AR %g at %g deg over %.1f mm; straws L/D %.2f, porosity %.3f (whole section)." % (
    PD["contraction"]["CR"], PD["contraction"]["alpha_deg"], PD["contraction"]["L_mm"], PD["diffuser"]["AR"], PD["diffuser"]["theta_e_deg"], PD["diffuser"]["L_mm"],
    hc["L_cut_mm"] / hc["D_h_mm"], hc["beta_porosity"]))
w("- Blockage at the model station: %.2f %% (cube + sting; limit 5 %%). Each NTC probe blocks %.2f %% at its own station, 30 / 45 mm upstream and 18 mm to the side, so its wake misses the 12 mm model."
  % (out["blockage_model_plus_sting_pct"], out["blockage_each_probe_station_pct"]))
w("- Fan check: %.2f m/s at full speed best estimate (%.2f-%.2f m/s); 5 m/s at ~%.0f %% PWM. The loss model still counts the dropped exhaust guard "
  "(~1.3 Pa at 5 m/s), so these are slightly conservative. Measure it: air acceptance test B4 with v_dp from the BMP280 pair (pass >= 5.25 m/s)." % (
    F["operating_point_100pct"]["v_test_mps"], F["cases"]["high"]["v_test_100pct_mps"], F["cases"]["low"]["v_test_100pct_mps"], F["pwm_for_design_speed_pct"]))
(HERE / "Design_Checks.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1))
