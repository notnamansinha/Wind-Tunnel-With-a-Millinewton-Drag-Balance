# 07 Logger and analysis

- `logger/wind_tunnel_logger.py`: the laptop logger. `pip install pyserial matplotlib numpy`, then `python wind_tunnel_logger.py --list` and `python wind_tunnel_logger.py --port COM3 --plot --outdir data`. `test_logger.py` tests it without hardware (`python -m unittest -v test_logger.py`).
- `step_analysis.py`: the step-method drag analysis from Step 28 of the guide. Try it on our cube run:
  `python step_analysis.py ../08_test_data_and_calibration/raw_bench_logs_15-17Nov2026/20261117_115840_final_D3R1_cube_5brackets.txt --cal -293800 --v-per-rpm 0.00201`
  It prints 11 steps and a drag of about 3.99 mN.
- `report_figures/`: the scripts that drew every graph in the guide and the report (`make_figures.py`, `logdata.py`) and `results_computed.json`. They were written for our original folder layout, so read them as a record of how each number and graph was made.
- `bench_tools/`: the scripts we ran during bring-up and testing (log capture, step brackets, firmware session checks).
