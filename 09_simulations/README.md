# 09 Simulations

- `1_Airflow_and_Fan/`: the 3-D lattice-Boltzmann CFD of the air path (`CFD/lbm3d.py` with its case set-up, run and post-processing scripts, results and figures) and the fan-curve digitisation (Steps 4 and 5 of the guide).
- `2_SPICE_circuit/`: the SPICE test bench. `run_all.py` writes every deck and runs it in ngspice; `power_budget.py` adds up the supply currents. Decks, models, outputs and plots are included (Step 7).
- `3_Wokwi_firmware/`: the complete Wokwi project: the pre-build firmware sketch, `diagram.json`, the mock chips for the HX711 with a drag signal, the fan tach, the pressure sensors and the INA219, `libraries.txt`, and every serial capture and screenshot (Step 8).
- `4_measurement_chain_and_estimates/`: the measurement-chain model (can the balance see 4 mN?), the air-speed pair model, performance estimates and the calibration and uncertainty notes (Step 6).
- `Calculations_and_Simulations.pdf`: all the calculations and simulation results in one document (design stage R3.2).
