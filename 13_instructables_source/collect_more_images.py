"""Extra simulation figures from 99_Source_Files/evidence_images.zip -> images/ (run after collect_images.py)."""
import zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MORE = {
    "S03_13_cfd_loss_vs_1d.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig03_total_pressure_loss_vs_1D.png",
    "S03_14_cfd_near_wall_separation.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig05_near_wall_separation_check.png",
    "S03_15_cfd_convergence.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig08_convergence_history.png",
    "S03_16_spice_fan_pwm_waveforms.png": "08_Simulations/2_SPICE_circuit/plots/01_fan_pwm_waveforms.png",
    "S03_17_spice_fan_pwm_edges.png": "08_Simulations/2_SPICE_circuit/plots/01_fan_pwm_edges.png",
    "S03_18_spice_rc_filters.png": "08_Simulations/2_SPICE_circuit/plots/05_rc_filters.png",
    "S03_19_spice_i2c_rise.png": "08_Simulations/2_SPICE_circuit/plots/06_i2c_rise.png",
    "S03_20_spice_power_inrush.png": "08_Simulations/2_SPICE_circuit/plots/11_power_inrush.png",
    "S03_21_ltspice_vs_ngspice.png": "08_Simulations/2_SPICE_circuit/plots/09_ltspice_vs_ngspice_fan.png",
    "S03_22_wokwi_run_tach_3000rpm.jpg": "08_Simulations/3_Wokwi_firmware/screenshots/R31_runC_tach100Hz_3000rpm_mpu_removed.jpg",
    "S03_23_wokwi_fault_no_tach.jpg": "08_Simulations/3_Wokwi_firmware/screenshots/R31_runD_no_tach_lcd_hx_duty100_tach_fault.jpg",
}
with zipfile.ZipFile(ROOT / "99_Source_Files/evidence_images.zip") as z:
    for name, member in MORE.items():
        (HERE / "images" / name).write_bytes(z.read(member))
print(len(MORE), "added")
