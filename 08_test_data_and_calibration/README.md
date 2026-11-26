# 08 Test data and calibration

- `raw_bench_logs_15-17Nov2026/`: all 123 raw logs from our three days of testing: sensor bring-up, noise and drift, the load-cell calibration with the 1.00 g mass, drag runs with the cube, the sphere and the bare sting, fan-speed steps and the 15-minute stability run. The file names carry the date, time and what the run was. `20261117_115840_final_D3R1_cube_5brackets.txt` is the cube run used in Step 28 of the guide.
- `logger_runs_20Nov2026/`: four runs recorded with the laptop logger (CSV with the PC time in the first two columns).
- `test_and_calibration_plan.md` and `test_and_calibration_results_15Nov.md`: what we planned to test and what the first day gave.
- `mass_budget.md` and `.csv`: the mass of every part as built, with the basis of each number.
- `Test_and_Calibration_Manual.pdf`: the test and calibration manual (design stage R3.2; Steps 25 to 28 of the guide describe what we actually did).

Calibration result: −293 800 counts per newton (one count is 3.4 µN), from a 1.00 g mass on a thread over the pulley (Step 26). Air speed at full fan: (6.1 ± 0.4) m/s at 3037 rpm, 0.00201 (m/s)/rpm (Step 27).
