"""ENR206 wind tunnel CFD - reproduces every CFD result in this folder.

    python run_cfd.py               run the missing cases, then post-process (figures, CFD_results.json/.md)
    python run_cfd.py --force       rerun every case
    python run_cfd.py --post-only   post-process the existing results only
    python run_cfd.py --cases dx1.0_cube,dx1.0_empty

Needs: Python 3, numpy, scipy, matplotlib, pyopencl (pip install pyopencl) and an OpenCL GPU
(written and run on an NVIDIA RTX 4050 Laptop GPU, 6 GB). Geometry is read from
design/tunnel_spec.json + design/paper_design.json; loss coefficients and the fan curve from
design/paper_design.py (nominal case). Total GPU time on the RTX 4050: see results/*.json (wall_time_s).
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MODEL = dict(U_lb=0.02, Cs=0.10, omega_bulk=1.0)     # lattice Mach 0.035 at 6 m/s; Smagorinsky 0.10; bulk modes damped
FAN100 = {"name": "fan100", "mode": "fan", "speed": 1.0, "t_dev": 0.18, "t_avg": 0.12}   # 100 % PWM, fan curve
Q5 = {"name": "q5", "mode": "fixedQ", "Q": None, "t_dev": 0.06, "t_avg": 0.10}          # flow held at 5 m/s


def cases(Q5_flow):
    q5 = dict(Q5, Q=Q5_flow)
    return [("dx2.0_cube", 2.0, True, [FAN100, q5], {}), ("dx2.0_empty", 2.0, False, [FAN100], {}),
            ("dx1.4_cube", 1.4, True, [FAN100, q5], {}), ("dx1.4_empty", 1.4, False, [FAN100], {}),
            ("dx1.0_cube", 1.0, True, [FAN100, q5], {}), ("dx1.0_empty", 1.0, False, [FAN100], {}),
            ("sgs_cs0.14_dx1.0_cube", 1.0, True, [FAN100], {"Cs": 0.14})]                 # sub-grid model sensitivity


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--post-only", action="store_true")
    ap.add_argument("--cases", default="")
    a = ap.parse_args()
    if not a.post_only:
        import cfd_case as C
        import lbm3d as L
        PDJ = json.loads((L.DESIGN / "paper_design.json").read_text(encoding="utf-8"))
        Q_design = PDJ["flow"]["Q_m3s"]                                 # 5 m/s x 70 x 70 mm
        Q0 = PDJ["fan_check"]["operating_point_100pct"]["Q_cfm"] * L.pd.CFM
        want = [c for c in a.cases.split(",") if c]
        t0 = time.time()
        for name, dx, cube, phases, over in cases(Q_design):
            if want and name not in want:
                continue
            done = all((C.RES / ("%s_%s.json" % (name, ph["name"]))).exists() for ph in phases)
            if done and not a.force:
                print("skip %s (results exist)" % name)
                continue
            C.run_case(name, dx, cube, phases, Q0, **dict(MODEL, **over))
        print("all cases done in %.0f s" % (time.time() - t0))
    import postprocess
    postprocess.main()


if __name__ == "__main__":
    main()
