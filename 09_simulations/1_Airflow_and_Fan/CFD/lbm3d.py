"""ENR206 suction wind tunnel - 3-D lattice-Boltzmann LES of the full air path (GPU, OpenCL).

Method
  D3Q19 lattice, regularized-BGK collision (2nd-order Hermite projection of the non-equilibrium part)
  with a Smagorinsky sub-grid model (Cs = 0.10), Guo forcing, half-way bounce-back walls (staircase),
  float32, two lattices (pull scheme), structured box grid, OpenCL kernel on the laptop GPU.
  Straw honeycomb, inlet mesh, turbulence screen and finger guard = porous-resistance zones whose
  coefficients are taken from the 1-D model (design/paper_design.py, "nominal" case).
  Fan = uniform axial pressure-jump (body force) in the blade annulus that follows the Arctic P12 Pro
  static-pressure curve (fan-law scaled): dp_jump = p_s,fan(Q) + 0.5 rho (Q / A_annulus)^2.
  Inlet = room at rest (total pressure 0) on a 40 mm plenum in front of a flush inlet wall;
  outlet = static pressure 0 at the fan exhaust plane (behind the guard).

All sizes are read from design/tunnel_spec.json (summary.stations / sizes) and design/paper_design.json.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# the design folder: ENR206_Wind_Tunnel/design in the working tree (this file in Simulation/Airflow_and_Fan/CFD),
# 99_Source_Files/design in the hand-over package (this file in 99_Source_Files/CFD)
DESIGN = next((d for p in HERE.parents for d in (p / "design", p / "99_Source_Files" / "design") if (d / "paper_design.py").exists()), None)
if DESIGN is None:
    raise SystemExit("lbm3d.py: no design/paper_design.py found above %s" % HERE)
ROOT = DESIGN.parent
sys.path.insert(0, str(DESIGN))
import paper_design as pd                 # noqa: E402  (1-D model = single source of loss coefficients)

# ----------------------------------------------------------------------------- lattice
C = [(0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
     (1, 1, 0), (-1, -1, 0), (1, 0, 1), (-1, 0, -1), (0, 1, 1), (0, -1, -1),
     (1, -1, 0), (-1, 1, 0), (1, 0, -1), (-1, 0, 1), (0, 1, -1), (0, -1, 1)]
W = [1 / 3] + [1 / 18] * 6 + [1 / 36] * 12
OPP = [C.index((-a, -b, -c)) for (a, b, c) in C]
FLUID, SOLID, INLET, OUTLET = 0, 1, 2, 3
Z_NONE, Z_HC, Z_MESH, Z_SCREEN, Z_FAN, Z_GUARD = 0, 1, 2, 3, 4, 5
NAVG = 9      # mean: drho, ux, uy, uz, ux^2, uy^2, uz^2, [ux<0], (tau - tau0)


# ----------------------------------------------------------------------------- geometry
def _provisional_stations(PDJ, T=3.0):
    """TEST ONLY: the station rule of tunnel_spec.py (flange + walls + flange per module)."""
    A, H, B = PDJ["test_section"]["side_mm"], PDJ["settling"]["side_mm"], PDJ["diffuser"]["h_out_mm"]
    s = {"set_in": 0.0}
    J1 = T + PDJ["settling"]["L_mm"] + T
    c0, c1 = J1 + T, J1 + T + PDJ["contraction"]["L_mm"]
    J2 = c1 + T
    t0, t1 = J2 + T, J2 + T + PDJ["test_section"]["length_mm"]
    J3 = t1 + T
    d0, d1 = J3 + T, J3 + T + PDJ["diffuser"]["L_mm"]
    J4 = d1 + T
    s.update(J1=J1, con_w0=c0, con_w1=c1, J2=J2, ts_w0=t0, ts_w1=t1, model=t0 + PDJ["test_section"]["length_mm"] / 2,
             J3=J3, dif_w0=d0, dif_w1=d1, J4=J4, fan_in=J4 + T, fan_out=J4 + T + 25.0)
    return {"summary": {"stations": s, "sizes": {"A": A, "H": H, "B": B, "T": T, "L_HC": PDJ["honeycomb"]["L_cut_mm"]}},
            "parts": {}}


def load_design(allow_provisional=False):
    """Air-path stations and sizes (mm) from the design single sources."""
    ts = json.loads((DESIGN / "tunnel_spec.json").read_text(encoding="utf-8"))
    PDJ = json.loads((DESIGN / "paper_design.json").read_text(encoding="utf-8"))
    st, sz = ts["summary"]["stations"], ts["summary"]["sizes"]
    provisional = False
    if abs(sz["A"] - PDJ["test_section"]["side_mm"]) > 1e-6 or abs(sz["H"] - PDJ["settling"]["side_mm"]) > 1e-6:
        if not allow_provisional:
            raise RuntimeError("tunnel_spec.json (A=%s) and paper_design.json (A=%s) disagree - regenerate tunnel_spec.json"
                               % (sz["A"], PDJ["test_section"]["side_mm"]))
        ts = _provisional_stations(PDJ)
        st, sz = ts["summary"]["stations"], ts["summary"]["sizes"]
        provisional = True
    stops = None
    for pid, p in ts["parts"].items():                      # corner stops (12 mm triangles, 3 mm thick)
        if "corner" in p.get("name", "").lower() and "stop" in p.get("name", "").lower():
            stops = {"id": pid, "name": p["name"], "outline": p.get("outline"), "thickness": p.get("thickness", sz["T"])}
    leg = max(max(abs(c) for c in pt) for pt in stops["outline"]) if stops and stops.get("outline") else 12.0
    D = {"A": sz["A"], "H": sz["H"], "B": sz["B"], "T": sz["T"], "L_HC": sz["L_HC"],
         "x_in": st["set_in"], "x_set_w0": st["set_in"] + sz["T"], "J1": st["J1"],
         "x_con0": st["con_w0"], "x_con1": st["con_w1"], "J2": st["J2"],
         "x_ts0": st["ts_w0"], "x_ts1": st["ts_w1"], "x_model": st["model"], "J3": st["J3"],
         "x_dif0": st["dif_w0"], "x_dif1": st["dif_w1"], "J4": st["J4"],
         "x_fan0": st["fan_in"], "x_fan1": st["fan_out"],
         "fan_bore": pd.FAN_BORE, "fan_hub": pd.FAN_HUB, "cube": pd.MODEL_W, "sting_d": 2.0,
         "stop_leg": leg, "stop_t": (stops or {}).get("thickness") or sz["T"], "stops_part": stops,
         "guard_t": 2.0, "fan_face_depth": 5.0, "inlet_duct": 8.0,
         "honeycomb": PDJ["honeycomb"], "PDJ": PDJ, "provisional": provisional, "stations": st, "sizes": sz}
    D["x_hc0"] = D["x_set_w0"]
    D["x_hc1"] = D["x_set_w0"] + D["L_HC"]
    D["x_stop0"], D["x_stop1"] = D["x_hc1"], D["x_hc1"] + D["stop_t"]
    return D


def half_side(D, x):
    """internal half side of the square duct at station x (mm); None where the section is round."""
    if x < D["x_con0"]:
        return D["H"] / 2
    if x < D["x_con1"]:
        return D["H"] / 2 - (x - D["x_con0"]) * (D["H"] - D["A"]) / 2 / (D["x_con1"] - D["x_con0"])
    if x < D["x_dif0"]:
        return D["A"] / 2
    if x < D["x_dif1"]:
        return D["A"] / 2 + (x - D["x_dif0"]) * (D["B"] - D["A"]) / 2 / (D["x_dif1"] - D["x_dif0"])
    if x < D["J4"]:
        return D["B"] / 2
    return None


class Grid:
    def __init__(self, D, dx, cube=True, ibb=True):
        self.D, self.dx, self.cube, self.ibb = D, dx, cube, ibb
        xm0 = D["x_model"] - D["cube"] / 2                  # align the cube faces with cell faces
        k = math.floor((xm0 - D["x_in"] + 2.5 * dx) / dx) + 1   # inlet layer + 2 duct layers upstream of X 0
        self.x_min = xm0 - k * dx
        x_end = D["x_fan0"] + D["fan_face_depth"] + dx      # 5 mm into the fan annulus, then the outlet layer
        self.nx = int(math.ceil((x_end - self.x_min) / dx))
        n_a = int(round(D["A"] / dx))
        half_box = D["H"] / 2 + dx                            # settling chamber + one wall layer
        self.ny = n_a + 2 * int(math.ceil((2 * half_box - D["A"]) / (2 * dx)))
        self.nz = self.ny
        self.xc = self.x_min + (np.arange(self.nx) + 0.5) * dx
        self.yc = (np.arange(self.ny) - (self.ny - 1) / 2) * dx
        self.zc = self.yc.copy()
        self.bias = 0.0                                       # geometry is placed exactly; IBB gives the sub-cell wall position
        self.N = self.nx * self.ny * self.nz
        self.build(ibb)

    def layers(self, a, b):
        """cell layers whose centres lie in [a, b); at least the nearest one."""
        idx = np.where((self.xc >= a) & (self.xc < b))[0]
        if idx.size == 0:
            idx = np.array([int(np.argmin(np.abs(self.xc - 0.5 * (a + b))))])
        return idx

    def solid_pt(self, X, Y, Z):
        """analytic air-path geometry: True where (X, Y, Z) (mm, geometric frame) is solid."""
        D = self.D
        X, Y, Z = np.broadcast_arrays(X, Y, Z)
        h = np.select([X < D["x_con0"], X < D["x_con1"], X < D["x_dif0"], X < D["x_dif1"], X < D["J4"]],
                      [np.full(X.shape, D["H"] / 2),
                       D["H"] / 2 - (X - D["x_con0"]) * (D["H"] - D["A"]) / 2 / (D["x_con1"] - D["x_con0"]),
                       np.full(X.shape, D["A"] / 2),
                       D["A"] / 2 + (X - D["x_dif0"]) * (D["B"] - D["A"]) / 2 / (D["x_dif1"] - D["x_dif0"]),
                       np.full(X.shape, D["B"] / 2)], np.nan)
        R = np.sqrt(Y * Y + Z * Z)
        rb, rh = D["fan_bore"] / 2, D["fan_hub"] / 2
        sq = (X >= D["x_in"] - D["inlet_duct"]) & (X < D["J4"])     # duct walls start a few cells before X 0
        s = sq & ~((np.abs(Y) < h) & (np.abs(Z) < h))          # fluid = open set, solids closed
        s |= (X >= D["J4"]) & (X < D["x_fan0"]) & (R >= rb)
        s |= (X >= D["x_fan0"]) & ((R >= rb) | (R <= rh))
        hh = D["H"] / 2
        s |= (X >= D["x_stop0"]) & (X < D["x_stop1"]) & ((hh - np.abs(Y)) + (hh - np.abs(Z)) <= D["stop_leg"])
        if self.cube:
            c = D["cube"] / 2
            xm = D["x_model"]
            s |= (np.abs(X - xm) <= c) & (np.abs(Y) <= c) & (np.abs(Z) <= c)
            s |= (np.abs(X - self.sting_x) <= self.sting_w) & (np.abs(Y - self.sting_y) <= self.sting_w) & (Z <= -c) & (Z > -D["A"])
        return s

    def build(self, ibb=True):
        D, dx = self.D, self.dx
        ny, nz = self.ny, self.nz
        Yg = (self.yc - self.bias)[:, None] * np.ones((1, nz))
        Zg = np.ones((ny, 1)) * (self.zc - self.bias)[None, :]
        # 2 mm sting: exact when dx <= 2 mm, else one cell column at the nearest centre
        if dx <= D["sting_d"] + 1e-9:
            self.sting_x, self.sting_y, self.sting_w = D["x_model"], 0.0, D["sting_d"] / 2
        else:
            self.sting_x = float(self.xc[int(np.argmin(np.abs(self.xc - D["x_model"])))])
            self.sting_y = float((self.yc - self.bias)[int(np.argmin(np.abs(self.yc - self.bias)))])
            self.sting_w = dx / 2 - 1e-6
        flag = np.full((self.nx, ny, nz), SOLID, np.uint8)
        zone = np.zeros((self.nx, ny, nz), np.uint8)
        border = np.zeros((ny, nz), bool)
        border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
        for i, x in enumerate(self.xc):
            if x < D["x_in"]:                               # inlet plane (room at rest: total pressure 0) + 2 duct layers
                sol = self.solid_pt(np.full((ny, nz), D["x_in"] + 1e-6), Yg, Zg) | border
                fl = np.where(sol, SOLID, INLET if i == 0 else FLUID).astype(np.uint8)
            else:
                sol = self.solid_pt(np.full((ny, nz), x), Yg, Zg) | border
                fl = np.where(sol, SOLID, FLUID).astype(np.uint8)
                if i == self.nx - 1:
                    fl[fl == FLUID] = OUTLET
            flag[i] = fl
        assert (self.xc < D["x_in"]).sum() == 3, "inlet layer + 2 duct layers expected upstream of X 0"
        self.flag = flag
        # interpolated bounce-back: wall fraction q along every fluid -> solid link (bisection on solid_pt)
        q8 = np.zeros((18, self.nx, ny, nz), np.uint8)
        fluid = flag == FLUID
        solid = flag == SOLID
        self.n_links = 0
        qs_all = []
        for d in range(1, 19):
            cx, cy, cz = C[d]
            src_solid = np.roll(solid, (cx, cy, cz), axis=(0, 1, 2))      # solid at x - c
            ii, jj, kk = np.nonzero(fluid & src_solid)
            if ii.size == 0:
                continue
            xf, yf, zf = self.xc[ii], self.yc[jj] - self.bias, self.zc[kk] - self.bias
            ex, ey, ez = -cx * dx, -cy * dx, -cz * dx
            if ibb:
                lo = np.zeros(ii.size)
                hi = np.ones(ii.size)
                ok = self.solid_pt(xf + ex, yf + ey, zf + ez)
                for _ in range(12):
                    m = 0.5 * (lo + hi)
                    sm = self.solid_pt(xf + m * ex, yf + m * ey, zf + m * ez)
                    hi = np.where(sm, m, hi)
                    lo = np.where(sm, lo, m)
                q = np.where(ok, 0.5 * (lo + hi), 0.5)
            else:
                q = np.full(ii.size, 0.5)
            q8[d - 1, ii, jj, kk] = np.clip(np.round(q * 255), 1, 255).astype(np.uint8)
            self.n_links += ii.size
            qs_all.append(q)
        qs_all = np.concatenate(qs_all)
        self.q_stats = {"links": int(self.n_links), "q_mean": float(qs_all.mean()),
                        "frac_q_not_half": float((np.abs(qs_all - 0.5) > 0.01).mean())}
        self.q8 = q8
        # porous / force zones (fluid cells only)
        def setz(a, b, zid):
            idx = self.layers(a, b)
            for i in idx:
                m = flag[i] == FLUID
                zone[i][m] = zid
            return idx
        self.z_layers = {}
        self.z_layers["mesh"] = setz(D["x_in"], D["x_in"] + 0.5 * dx + 1e-6, Z_MESH)   # first layer behind X 0
        self.z_layers["hc"] = setz(D["x_hc0"], D["x_hc1"], Z_HC)
        self.z_layers["screen"] = setz(D["J1"] - 0.5 * dx, D["J1"] + 0.5 * dx, Z_SCREEN)
        self.zone = zone
        self.A_fan_cells = float((flag[self.nx - 2] == FLUID).sum()) * dx * dx   # mm2, annulus just inside the outlet
        self.area = (flag == FLUID).sum(axis=(1, 2)) * dx * dx               # mm2 per layer (fluid only)

    def index(self, i, j, k):
        return (i * self.ny + j) * self.nz + k

    def iy0(self):
        """layer nearest the geometric centre plane (y = bias)."""
        return int(np.argmin(np.abs(self.yc - self.bias)))

    def summary(self):
        D, dx = self.D, self.dx
        ts = self.layers(D["x_ts0"], D["x_ts1"])
        i_m = int(np.argmin(np.abs(self.xc - D["x_model"] + D["cube"])))      # just upstream of the cube
        j = self.flag[ts[len(ts) // 4]] == FLUID
        return {"dx_mm": dx, "nx": self.nx, "ny": self.ny, "nz": self.nz, "cells": self.N,
                "fluid_cells": int((self.flag == FLUID).sum()),
                "test_section_cells_across": int(j[:, self.nz // 2].sum()),
                "test_section_width_mm": float(j[:, self.nz // 2].sum() * dx),
                "settling_width_mm": float((self.flag[self.layers(50, 51)[0]] == FLUID)[:, self.nz // 2].sum() * dx),
                "cube_cells_across": int(round(D["cube"] / dx)) if self.cube else 0,
                "zone_layers": {k: int(len(v)) for k, v in self.z_layers.items()},
                "fan_annulus_area_mm2_cells": self.A_fan_cells,
                "fan_annulus_area_mm2_exact": math.pi / 4 * (D["fan_bore"] ** 2 - D["fan_hub"] ** 2),
                "x_range_mm": [float(self.x_min), float(self.x_min + self.nx * dx)],
                "interpolated_bounce_back": self.ibb, "wall_links": self.q_stats,
                "model_upstream_layer_x": float(self.xc[i_m])}


# ----------------------------------------------------------------------------- physics parameters
def honeycomb_fit(PDJ):
    """Fit dp = a v + b v^2 (v = superficial velocity in the settling chamber) to the 1-D straw model."""
    S = PDJ
    A1 = (S["settling"]["side_mm"] / 1000) ** 2
    v = np.linspace(1.0, 1.8, 41)       # v1 range of the 4-7 m/s test-section speeds
    dp = np.array([pd.system_losses(S, vv * A1, "nominal")[0]["straw honeycomb"] for vv in v])
    M = np.c_[v, v * v]
    (a, b), *_ = np.linalg.lstsq(M, dp, rcond=None)
    err = float(np.max(np.abs(M @ np.array([a, b]) - dp) / dp))
    return float(a), float(b), err


class Params:
    def __init__(self, grid, U_ref=6.0, U_lb=0.08, Cs=0.10, omega_bulk=1.0):
        g = grid
        self.U_ref, self.U_lb, self.Cs, self.omega_bulk = U_ref, U_lb, Cs, omega_bulk
        self.rho, self.nu = pd.RHO, pd.NU
        self.dx = g.dx * 1e-3
        self.dt = U_lb * self.dx / U_ref
        self.uc = self.dx / self.dt                      # m/s per lattice velocity
        self.P0 = self.rho * self.uc ** 2                # Pa per lattice pressure unit
        self.nu_lb = self.nu * self.dt / self.dx ** 2
        self.tau0 = 3 * self.nu_lb + 0.5
        c = pd.CASES["nominal"]
        # honeycomb: dp/L = a u + b u|u| (axial), strong transverse damping (straws block cross-flow)
        a, b, err = honeycomb_fit(g.D["PDJ"])
        L_true = g.D["L_HC"] * 1e-3
        L_lat = len(g.z_layers["hc"]) * self.dx
        self.hc_fit = {"a_Pa_per_mps": a, "b_Pa_per_mps2": b, "max_fit_error": err}
        self.HC_A = (a / L_lat) * self.dt / self.rho     # lattice: F = -(A u + B u|u|)
        self.HC_B = (b / L_lat) * self.dx / self.rho
        self.HC_T = 0.2
        self.hc_len_ratio = L_lat / L_true
        # screens (Barlow eq. 3.43 as in the 1-D model)
        self.K_mesh, self.beta_s = c["K_mesh"], c["beta_s"]
        self.sig_s = 1 - self.beta_s
        self.d_w = 0.25e-3
        self.SCR_REFAC = self.uc * self.d_w / (self.nu * self.beta_s)
        self.T_MESH = float(len(g.z_layers["mesh"]))
        self.T_SCR = float(len(g.z_layers["screen"]))
        self.K_guard = c["K_guard"]
        self.K_in = c["K_in"]
        self.A1 = (g.D["H"] * 1e-3) ** 2
        self.T_G = 1.0
        self.A_fan = g.A_fan_cells * 1e-6               # m2 (discrete annulus at the outlet)
        self.A_ann = math.pi / 4 * (g.D["fan_bore"] ** 2 - g.D["fan_hub"] ** 2) * 1e-6   # as in the 1-D model
        Qf, pf, _, _ = pd.fan_curve()
        self.Qf, self.pf = Qf, pf

    def fan_static(self, Q, speed=1.0):
        return pd.fan_p(self.Qf, self.pf, Q, speed)

    def inlet_loss(self, Q):
        """sharp-edged inlet loss K_in q1 (1-D nominal): not resolved by the CFD, added as a lumped term."""
        return self.K_in * 0.5 * self.rho * (Q / self.A1) ** 2

    def guard_loss(self, Q):
        """exhaust finger guard K_guard q(annulus) (1-D nominal): downstream of the fan face, lumped."""
        return self.K_guard * 0.5 * self.rho * (Q / self.A_ann) ** 2

    def pt_target(self, Q, speed=1.0):
        """mass-averaged total pressure the fan face must see: P_s(Q) = L_inlet + L_CFD + L_guard."""
        return -(self.fan_static(Q, speed) - self.inlet_loss(Q) - self.guard_loss(Q))

    def as_dict(self):
        return {"U_ref_mps": self.U_ref, "U_lb": self.U_lb, "Mach_lattice_at_U_ref": self.U_lb * math.sqrt(3),
                "Cs_smagorinsky": self.Cs, "omega_bulk": self.omega_bulk, "dt_s": self.dt, "tau0": self.tau0, "nu_lb": self.nu_lb,
                "P0_Pa": self.P0, "honeycomb_fit": self.hc_fit, "HC_transverse_k_lb": self.HC_T,
                "K_mesh": self.K_mesh, "beta_screen": self.beta_s, "K_guard": self.K_guard, "K_inlet_lumped": self.K_in,
                "A_fan_annulus_m2_cells": self.A_fan, "A_fan_annulus_m2_1D": self.A_ann}


# ----------------------------------------------------------------------------- OpenCL kernel
def kernel_source(g, P):
    sxy = g.ny * g.nz
    off = [cx * sxy + cy * g.nz + cz for (cx, cy, cz) in C]
    a_in = ", ".join("__global const float* restrict a%d" % i for i in range(19))
    b_out = ", ".join("__global float* restrict b%d" % i for i in range(19))
    L = []
    w = L.append
    w("#define NX %d\n#define NY %d\n#define NZ %d\n#define NN %du\n#define SXY %d" % (g.nx, g.ny, g.nz, g.N, sxy))
    for k, v in (("TAU0", P.tau0), ("CS2", P.Cs ** 2), ("OMB1", 1.0 - P.omega_bulk), ("HC_A", P.HC_A), ("HC_B", P.HC_B), ("HC_T", P.HC_T),
                 ("SCR_REFAC", P.SCR_REFAC), ("SCR_SIG", P.sig_s), ("SCR_S2B2", P.sig_s ** 2 / P.beta_s ** 2),
                 ("K_MESH", P.K_mesh), ("T_MESH", P.T_MESH), ("T_SCR", P.T_SCR), ("K_G", P.K_guard), ("T_G", P.T_G)):
        w("#define %s %.9ef" % (k, v))

    def moments(src):
        rho1 = " + ".join("%s%d" % (src, i) for i in range(19))
        jx = " + ".join(("%s%d" if c[0] > 0 else "-%s%d") % (src, i) for i, c in enumerate(C) if c[0] != 0).replace("+ -", "- ")
        jy = " + ".join(("%s%d" if c[1] > 0 else "-%s%d") % (src, i) for i, c in enumerate(C) if c[1] != 0).replace("+ -", "- ")
        jz = " + ".join(("%s%d" if c[2] > 0 else "-%s%d") % (src, i) for i, c in enumerate(C) if c[2] != 0).replace("+ -", "- ")
        return rho1, jx, jy, jz

    def feq_write(rho1, rho, dst):
        out = []
        for i, (cx, cy, cz) in enumerate(C):
            cu = "(%d.0f*ux + %d.0f*uy + %d.0f*uz)" % (cx, cy, cz)
            out.append("{ const float cu = %s; %s%d[n] = %.9ef*(%s + %s*(3.0f*cu + 4.5f*cu*cu - usq15)); }"
                       % (cu, dst, i, W[i], rho1, rho))
        return "\n    ".join(out)

    # ---- main kernel
    w("__kernel void step(%s, %s, __global const uchar* restrict flag, __global const uchar* restrict zone,"
      " __global const uchar* restrict qb, __global float* restrict avg, const float fan_f, const int mode, const float pin) {" % (a_in, b_out))
    w("  const uint n = get_global_id(0); if (n >= NN) return;")
    w("  const uchar fl = flag[n]; if (fl == 1) return;")
    # boundary node: equilibrium with the inward neighbour's velocity
    w("  if (fl >= 2) {")
    w("    const int ix = n / SXY; const int rr = n - ix*SXY; const int iy = rr / NZ; const int iz = rr - iy*NZ;")
    w("    const int dxn = (ix==0)?1:((ix==NX-1)?-1:0); const int dyn = (iy==0)?1:((iy==NY-1)?-1:0); const int dzn = (iz==0)?1:((iz==NZ-1)?-1:0);")
    w("    const uint m = n + dxn*SXY + dyn*NZ + dzn;")
    w("    " + " ".join("const float g%d = a%d[m];" % (i, i) for i in range(19)))
    r1, jx, jy, jz = moments("g")
    w("    const float r1m = %s; const float rm = 1.0f + r1m;" % r1)
    w("    float ux = (%s)/rm; float uy = (%s)/rm; float uz = (%s)/rm;" % (jx, jy, jz))
    w("    float usq = ux*ux + uy*uy + uz*uz;")
    w("    const float un = ux*dxn + uy*dyn + uz*dzn;   /* > 0: air enters the domain */")
    w("    const float rb1 = (fl == 2) ? ((un > 0.0f) ? -1.5f*usq + pin : 0.0f) : fan_f;   /* inlet: p_t 0 (+ feedback); outlet: fan-face static p */")
    w("    const float rb = 1.0f + rb1;")
    w("    if (fl == 2) { uy = 0.0f; uz = 0.0f; usq = ux*ux; }   /* inlet plane: normal inflow */")
    w("    const float usq15 = 1.5f*usq;")
    w("    " + feq_write("rb1", "rb", "b"))
    w("    return; }")
    # streaming (pull) with half-way bounce-back
    w("  const float f0 = a0[n];")
    for i in range(1, 19):
        o = OPP[i]
        w("  float f%d; { const int s = (int)n - (%d);" % (i, off[i]))
        w("    if (flag[s] == 1) { const float q = (float)qb[%du*NN + n]*(1.0f/255.0f); const float fo = a%d[n];" % (i - 1, o))
        w("      if (q < 0.5f) { const int s2 = (int)n + (%d); f%d = (flag[s2] == 0) ? (2.0f*q*fo + (1.0f - 2.0f*q)*a%d[s2]) : fo; }"
          % (off[i], i, o))
        w("      else { const float iq = 0.5f/q; f%d = iq*fo + (1.0f - iq)*a%d[n]; } }" % (i, i))
        w("    else f%d = a%d[s]; }" % (i, i))
    r1, jx, jy, jz = moments("f")
    w("  const float rho1 = %s; const float rho = 1.0f + rho1;" % r1)
    w("  const float jx = %s; const float jy = %s; const float jz = %s;" % (jx, jy, jz))
    w("""  float ux, uy, uz, Fx = 0.0f, Fy = 0.0f, Fz = 0.0f;
  const uchar zn = zone[n];
  if (zn == 0) { const float ir = 1.0f/rho; ux = jx*ir; uy = jy*ir; uz = jz*ir; }
  else {
    const float ir = 1.0f/rho; const float u0x = jx*ir, u0y = jy*ir, u0z = jz*ir;
    const float um = sqrt(u0x*u0x + u0y*u0y + u0z*u0z);
    float kx = 0.0f, ky = 0.0f, kz = 0.0f, fx = 0.0f;
    if (zn == 1) { kx = HC_A + HC_B*fabs(u0x); ky = HC_T; kz = HC_T; }
    else if (zn == 2 || zn == 3) {
      const float t = um*SCR_REFAC*(1.0f/241.0f) + 1.0f; const float krn = 0.785f/(t*t*t*t) + 1.01f;
      const float K = K_MESH*krn*SCR_SIG + SCR_S2B2; const float tl = (zn == 2) ? T_MESH : T_SCR;
      kx = K*rho*um/(2.0f*tl); ky = kx; kz = kx; }
    else if (zn == 5) { kx = K_G*rho*um/(2.0f*T_G); ky = kx; kz = kx; }
    else if (zn == 4) { fx = fan_f; }
    ux = (jx + 0.5f*fx)/(rho + 0.5f*kx); uy = jy/(rho + 0.5f*ky); uz = jz/(rho + 0.5f*kz);
    Fx = fx - kx*ux; Fy = -ky*uy; Fz = -kz*uz;
  }
  const float usq = ux*ux + uy*uy + uz*uz; const float usq15 = 1.5f*usq;
  const float uF = ux*Fx + uy*Fy + uz*Fz;""")
    # second moments
    def sec(a, b):
        terms = []
        for i, c in enumerate(C):
            v = c[a] * c[b]
            if v != 0:
                terms.append(("+f%d" if v > 0 else "-f%d") % i)
        return "".join(terms)
    w("  const float nxx = (%s) - rho*ux*ux - rho1*(1.0f/3.0f);" % sec(0, 0))
    w("  const float nyy = (%s) - rho*uy*uy - rho1*(1.0f/3.0f);" % sec(1, 1))
    w("  const float nzz = (%s) - rho*uz*uz - rho1*(1.0f/3.0f);" % sec(2, 2))
    w("  const float nxy = (%s) - rho*ux*uy;" % sec(0, 1))
    w("  const float nxz = (%s) - rho*ux*uz;" % sec(0, 2))
    w("  const float nyz = (%s) - rho*uy*uz;" % sec(1, 2))
    w("""  const float trn = (nxx + nyy + nzz)*(1.0f/3.0f);
  const float dxx = nxx - trn, dyy = nyy - trn, dzz = nzz - trn;   /* deviatoric part (shear) */
  const float Qn = sqrt(dxx*dxx + dyy*dyy + dzz*dzz + 2.0f*(nxy*nxy + nxz*nxz + nyz*nyz));
  const float tau = 0.5f*(TAU0 + sqrt(TAU0*TAU0 + 18.0f*1.41421356f*CS2*Qn/rho));
  const float om = 1.0f/tau; const float om1 = 1.0f - om; const float om2 = 1.0f - 0.5f*om;""")
    for i, (cx, cy, cz) in enumerate(C):
        cu = "(%d.0f*ux + %d.0f*uy + %d.0f*uz)" % (cx, cy, cz)
        cF = "(%d.0f*Fx + %d.0f*Fy + %d.0f*Fz)" % (cx, cy, cz)
        qd = ("(%d.0f*dxx + %d.0f*dyy + %d.0f*dzz + %d.0f*nxy + %d.0f*nxz + %d.0f*nyz)"
              % (cx * cx, cy * cy, cz * cz, 2 * cx * cy, 2 * cx * cz, 2 * cy * cz))
        qi = "(%d.0f*trn)" % (cx * cx + cy * cy + cz * cz - 1)
        w("  { const float cu = %s; const float cF = %s;" % (cu, cF))
        w("    const float feq = %.9ef*(rho1 + rho*(3.0f*cu + 4.5f*cu*cu - usq15));" % W[i])
        w("    const float neq = %.9ef*(4.5f*(om1*%s + OMB1*%s) - 1.5f*om1*cF);" % (W[i], qd, qi))
        w("    const float S = %.9ef*(3.0f*(cF - uF) + 9.0f*cu*cF);" % W[i])
        w("    b%d[n] = feq + neq + om2*S; }" % i)
    w("""  if (mode & 1) {
    avg[n] += rho1; avg[n + NN] += ux; avg[n + 2u*NN] += uy; avg[n + 3u*NN] += uz;
    avg[n + 4u*NN] += ux*ux; avg[n + 5u*NN] += uy*uy; avg[n + 6u*NN] += uz*uz;
    avg[n + 7u*NN] += (ux < 0.0f) ? 1.0f : 0.0f; avg[n + 8u*NN] += tau - TAU0;
  }
}""")
    # ---- init kernel
    w("__kernel void init(%s, __global const uchar* restrict flag, __global const float* restrict ux0,"
      " __global const float* restrict r0) {" % b_out)
    w("  const uint n = get_global_id(0); if (n >= NN) return;")
    w("  const int ix = n / SXY; float ux = 0.0f, uy = 0.0f, uz = 0.0f, r1 = 0.0f;")
    w("  if (flag[n] != 1) { ux = ux0[ix]; r1 = r0[ix]; }")
    w("  const float rr = 1.0f + r1; const float usq15 = 1.5f*(ux*ux);")
    w("  " + feq_write("r1", "rr", "b"))
    w("}")
    # ---- extraction kernel: drho, ux, uy, uz (from post-collision moments) at listed nodes
    w("__kernel void extract(%s, __global const int* restrict idx, const int cnt, __global float* restrict out) {" % a_in)
    w("  const int k = get_global_id(0); if (k >= cnt) return; const uint n = (uint)idx[k];")
    w("  " + " ".join("const float f%d = a%d[n];" % (i, i) for i in range(19)))
    r1, jx, jy, jz = moments("f")
    w("  const float rho1 = %s; const float rho = 1.0f + rho1;" % r1)
    w("  out[4*k] = rho1; out[4*k+1] = (%s)/rho; out[4*k+2] = (%s)/rho; out[4*k+3] = (%s)/rho;" % (jx, jy, jz))
    w("}")
    return "\n".join(L)


# ----------------------------------------------------------------------------- solver
class Solver:
    def __init__(self, grid, params, log=print):
        import pyopencl as cl
        self.cl = cl
        self.g, self.P, self.log = grid, params, log
        plat = [p for p in cl.get_platforms() if "NVIDIA" in p.name]
        dev = (plat[0] if plat else cl.get_platforms()[0]).get_devices()[0]
        self.ctx = cl.Context([dev])
        self.q = cl.CommandQueue(self.ctx)
        self.dev = dev
        src = kernel_source(grid, params)
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / "debug").mkdir(parents=True, exist_ok=True)
        (HERE / "results" / "debug" / "_kernel_last.cl").write_text(src)
        self.prg = cl.Program(self.ctx, src).build(options=["-cl-mad-enable"])
        N = grid.N
        mf = cl.mem_flags
        self.A = [cl.Buffer(self.ctx, mf.READ_WRITE, 4 * N) for _ in range(19)]
        self.B = [cl.Buffer(self.ctx, mf.READ_WRITE, 4 * N) for _ in range(19)]
        self.flag = cl.Buffer(self.ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=np.ascontiguousarray(grid.flag.ravel()))
        self.zone = cl.Buffer(self.ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=np.ascontiguousarray(grid.zone.ravel()))
        self.qb = cl.Buffer(self.ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=np.ascontiguousarray(grid.q8.reshape(18, -1)))
        self.avg = cl.Buffer(self.ctx, mf.READ_WRITE, 4 * NAVG * N)
        cl.enqueue_fill_buffer(self.q, self.avg, np.float32(0), 0, 4 * NAVG * N)
        self.n_avg = 0
        self.ls = 128
        self.gs = (N + self.ls - 1) // self.ls * self.ls
        self.k_ex = cl.Kernel(self.prg, "extract")
        self.k_ab = cl.Kernel(self.prg, "step")
        self.k_ba = cl.Kernel(self.prg, "step")
        self.k_ab.set_args(*self.A, *self.B, self.flag, self.zone, self.qb, self.avg, np.float32(0), np.int32(0), np.float32(0))
        self.k_ba.set_args(*self.B, *self.A, self.flag, self.zone, self.qb, self.avg, np.float32(0), np.int32(0), np.float32(0))
        self.p_in = 0.0
        self.step_count = 0
        self.p_out = 0.0
        self.mem_GB = (2 * 19 + NAVG) * 4 * N / 2 ** 30 + 20 * N / 2 ** 30

    # -- helpers
    def current(self):
        return self.A if self.step_count % 2 == 0 else self.B

    def init(self, Q0):
        g, P, cl = self.g, self.P, self.cl
        ux0 = np.zeros(g.nx, np.float32)
        r0 = np.zeros(g.nx, np.float32)
        for i in range(g.nx):
            a = g.area[i] * 1e-6
            if a <= 0:
                a = (g.ny * g.dx * 1e-3) ** 2 if i == 0 else P.A_fan
            u = Q0 / a / P.uc
            ux0[i] = u
            r0[i] = -1.5 * u * u
        mf = cl.mem_flags
        bux = cl.Buffer(self.ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=ux0)
        br0 = cl.Buffer(self.ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=r0)
        kin = cl.Kernel(self.prg, "init")
        for buf in (self.A, self.B):
            kin.set_args(*buf, self.flag, bux, br0)
            cl.enqueue_nd_range_kernel(self.q, kin, (self.gs,), (self.ls,))
        self.q.finish()

    def set_pout(self, p_pa):
        """static pressure (Pa, gauge) imposed on the outlet plane 5 mm inside the fan annulus."""
        self.p_out = p_pa
        f = np.float32(3.0 * p_pa / self.P.P0)
        self.k_ab.set_arg(42, f)
        self.k_ba.set_arg(42, f)

    def set_pin(self, p_pa):
        """inlet-plane total-pressure correction (Pa) so that the first interior layer sees p_t = 0 (room at rest)."""
        self.p_in = p_pa
        f = np.float32(3.0 * p_pa / self.P.P0)
        self.k_ab.set_arg(44, f)
        self.k_ba.set_arg(44, f)

    def make_probe(self, idx):
        cl = self.cl
        idx = np.ascontiguousarray(idx, np.int32)
        b = cl.Buffer(self.ctx, cl.mem_flags.READ_ONLY | cl.mem_flags.COPY_HOST_PTR, hostbuf=idx)
        o = cl.Buffer(self.ctx, cl.mem_flags.WRITE_ONLY, 16 * len(idx))
        return (b, o, len(idx))

    def extract(self, probe):
        b, o, cnt = probe
        out = np.empty(4 * cnt, np.float32)
        gs = (cnt + 127) // 128 * 128
        self.k_ex.set_args(*self.current(), b, np.int32(cnt), o)
        self.cl.enqueue_nd_range_kernel(self.q, self.k_ex, (gs,), (128,))
        self.cl.enqueue_copy(self.q, out, o)
        return out.reshape(cnt, 4)

    def run(self, nsteps, avg_every=0):
        cl = self.cl
        for _ in range(nsteps):
            k = self.k_ab if self.step_count % 2 == 0 else self.k_ba
            mode = 1 if (avg_every and self.step_count % avg_every == 0) else 0
            if mode:
                self.n_avg += 1
            k.set_arg(43, np.int32(mode))
            cl.enqueue_nd_range_kernel(self.q, k, (self.gs,), (self.ls,))
            self.step_count += 1

    def reset_avg(self):
        self.cl.enqueue_fill_buffer(self.q, self.avg, np.float32(0), 0, 4 * NAVG * self.g.N)
        self.n_avg = 0

    def read_avg(self):
        out = np.empty(NAVG * self.g.N, np.float32)
        self.cl.enqueue_copy(self.q, out, self.avg)
        out /= max(self.n_avg, 1)
        return out.reshape(NAVG, self.g.nx, self.g.ny, self.g.nz)

    def read_inst_plane_y(self):
        g = self.g
        j = g.iy0()
        idx = np.array([g.index(i, j, k) for i in range(g.nx) for k in range(g.nz)], np.int32)
        pr = self.make_probe(idx)
        return self.extract(pr).reshape(g.nx, g.nz, 4)
