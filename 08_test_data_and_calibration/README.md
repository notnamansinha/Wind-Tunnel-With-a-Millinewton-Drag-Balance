# 08 Test data and calibration

- `raw_bench_logs_15-17Nov2026/`: all 123 raw logs from our three days of testing. Each file name starts with the date and time, then says what the run was.
- `LOG_INDEX.csv`: one line per log: what it is, its format, whether `step_analysis.py` can read it, and how many fan on/off steps it finds. Open it in a spreadsheet first.
- `logger_runs_20Nov2026/`: four runs recorded with the laptop logger. The fan ran the whole time (the first run also has no HX711 data, status 0x1008), so they show the logger's file format but contain no fan switches to analyse.
- `example_logger_format/D3R1_cube_in_logger_format.csv`: our cube run D3R1 converted to the laptop logger's format, with the readings unchanged, so you can try `step_analysis.py` on a file that looks like the ones your own logger will write. It gives the same 3.99 mN.
- `test_and_calibration_plan.md`, `test_and_calibration_results_15Nov.md`, `mass_budget.md` and `.csv`: our working notes from the bench. Some numbers are early estimates; the final values are in the guide.
- `Test_and_Calibration_Manual.pdf`: the test and calibration manual (design stage R3.2; Steps 25 to 28 of the guide describe what we actually did).

## The logs that matter most

| File in raw_bench_logs_15-17Nov2026 | What it is | Used in |
|---|---|---|
| `20261115_232626_wiggle_CAL_state1_cube_on_pulley.txt` | calibration, state 1: the 1.00 g cube pulling on the thread over the pulley | Step 26 |
| `20261115_232737_wiggle_CAL_state2_cube_on_rod.txt` | calibration, state 2: the cube back on the sting | Step 26 |
| `20261117_115840_final_D3R1_cube_5brackets.txt` | drag run with the cube, 11 fan switches: 3.99 mN | Steps 28 and 29 |
| `20261117_130200_final_D3R3_sphere_v2.txt` | drag run with the sphere: 1.91 mN | Steps 27 and 29 |
| `20261117_121324_final_D3R2_rod_only.txt` and `20261117_134843_final_D3R4_rod_only_long.txt` | the bare sting: 0.60 mN on average | Steps 27 and 29 |
| `20261117_141619_final_D3R5_speed_sweep_cube_v2.txt` | the cube at three lower fan speeds | Step 29 |
| `20261117_122113_final_D3_unattended_fan_on_15min.txt` | 15 minutes with the fan on: drift and stability | Step 29 |

Try the analysis from the `07_logger_and_analysis` folder:
`python step_analysis.py ../08_test_data_and_calibration/raw_bench_logs_15-17Nov2026/20261117_115840_final_D3R1_cube_5brackets.txt --cal -293800 --v-per-rpm 0.00201`

## Log formats

- **Bench log** `<seconds>|<19-column firmware CSV>`: the main firmware's output with the time in front. `step_analysis.py` reads these (the drag runs).
- **Laptop logger CSV**: `pc_time_iso,pc_unix_s,` and the same 19 firmware columns; lines starting with `#` are notes. `step_analysis.py` reads these too. This is what you will record with `wind_tunnel_logger.py`.
- **Wiggle log** `W,<milliseconds>,<counts>,<flag>`: raw HX711 readings from the bring-up firmware, flag 0 = good reading. Used for the calibration: average the counts of each state, leaving out any reading more than 1000 counts from the median (that gives our 3298.3 and 6180.8 counts).
- **Bring-up log** `LOG,<milliseconds>,<hx_raw>,...`: early checks with the bring-up firmware.
- **19-column CSV without a time column**, and **text**: command output (I2C scans, probes, boot messages). `step_analysis.py` can't use these.

The 19 firmware columns are listed in Step 24 of the guide.

Calibration result: −293 800 counts per newton (one count is 3.4 µN), from a 1.00 g mass on a thread over the pulley (Step 26). Air speed at full fan: (6.1 ± 0.4) m/s at 3037 rpm, 0.00201 (m/s)/rpm (Step 27).
