"""Copy / extract every image the Instructable uses into ../images/, named by step so they upload in order.

Sources (nothing in the repo is changed):
  _work/cad_raw/*.png            renders pulled out of the assembly / print / electronics manual PDFs
  11_Final_Report_and_Presentation/presentation/img/*.png   charts + diagrams made from the bench logs
  11_Final_Report_and_Presentation/report/renders/*.png      CAD renders
  99_Source_Files/evidence_images.zip                        CFD, SPICE and Wokwi figures
  04_Electronics/KiCad_Schematic/ENR206_Schematic.pdf        design schematic (rasterised)
Run: python collect_images.py
"""
import shutil
import zipfile
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "images"
OUT.mkdir(exist_ok=True)
RAW = HERE / "cad_raw"
IMG = ROOT / "11_Final_Report_and_Presentation/presentation/img"
REN = ROOT / "11_Final_Report_and_Presentation/report/renders"
ZIP = ROOT / "99_Source_Files/evidence_images.zip"

COPY = {
    # intro / step 1-2
    "S00_cad_overall.png": REN / "cad_overall.png",
    "S01_1_labelled_tunnel.png": RAW / "asm_p04.png",
    "S01_2_block_diagram.png": IMG / "diag_block_diagram.png",
    "S01_3_airspeed_along_tunnel.png": IMG / "fig_axis_profile.png",
    "S02_2_honeycomb_cad.png": REN / "cad_honeycomb.png",
    "S02_3_boundary_layer.png": IMG / "fig_boundary_layer.png",
    "S03_1_fan_operating_point.png": IMG / "fig_fan_operating_point.png",
    # fabrication
    "S05_2_exploded_laser_parts.png": RAW / "asm_p06.png",
    "S05_3_sort_and_label.png": RAW / "asm_p09.png",
    "S06_2_plate1.png": RAW / "print_p03.png",
    "S06_3_plate2.png": RAW / "print_p04.png",
    "S06_4_where_prints_go.png": RAW / "print_p09.png",
    "S06_5_heat_set_inserts.png": RAW / "asm_p26.png",
    # structure
    "S07_1_base_splices.png": RAW / "asm_p10.png",
    "S07_2_feet.png": RAW / "asm_p11.png",
    "S07_3_saddles.png": RAW / "asm_p12.png",
    "S08_1_settling_box.png": RAW / "asm_p13.png",
    "S08_2_inlet_flange_stops.png": RAW / "asm_p14.png",
    "S09_1_straw_honeycomb.png": RAW / "asm_p20.png",
    "S10_1_contraction.png": RAW / "asm_p15.png",
    "S11_1_test_section.png": RAW / "asm_p16.png",
    "S11_2_lid_blocks.png": RAW / "asm_p27.png",
    "S11_3_ports_plug_ntc.png": RAW / "asm_p29.png",
    "S12_1_diffuser.png": RAW / "asm_p17.png",
    "S12_2_fan_plate.png": RAW / "asm_p18.png",
    "S13_1_screens_joints.png": RAW / "asm_p21.png",
    "S13_2_duct_on_saddles.png": RAW / "asm_p22.png",
    "S13_3_structure_done.png": RAW / "asm_p23.png",
    # balance
    "S14_1_universal_cell_parts.png": RAW / "print_p07.png",
    "S14_2_pedestal_stop_frame.png": RAW / "asm_p30.png",
    "S14_3_load_cell_clamp.png": RAW / "asm_p31.png",
    "S14_4_overload_stops.png": RAW / "asm_p32.png",
    "S14_5_force_balance_cad.png": REN / "cad_force_balance.png",
    "S15_1_box_dry_fit.png": RAW / "asm_p19.png",
    "S15_2_close_box.png": RAW / "asm_p33.png",
    "S15_3_sting_model.png": RAW / "asm_p34.png",
    "S15_4_sting_cad.png": REN / "cad_sting.png",
    # sensors + electronics
    "S16_1_where_sensors_sit.png": RAW / "elec_p03.png",
    "S16_2_box_outside_mount.png": RAW / "elec_p18.png",
    "S16_3_settling_pod.png": RAW / "elec_p19.png",
    "S16_4_mpu6050_plate.png": RAW / "asm_p35.png",
    "S17_1_circuit_as_built.png": IMG / "diag_circuit.png",
    "S18_2_esp32_pinout.png": IMG / "diag_pinout.png",
    "S19_1_firmware_flowchart.png": IMG / "diag_flowchart.png",
    # calibration + results
    "S21_1_calibration_steps.png": IMG / "fig_calibration.png",
    "S21_2_pulley_bracket.png": RAW / "print_p34.png",
    "S21_3_pulley.png": RAW / "print_p36.png",
    "S22_1_body_comparison.png": IMG / "fig_body_comparison.png",
    "S22_2_airspeed_methods.png": IMG / "fig_airspeed_methods.png",
    "S23_1_drag_timeseries.png": IMG / "fig_drag_timeseries.png",
    "S23_2_noise.png": IMG / "fig_noise.png",
    "S24_1_drag_vs_rpm2.png": IMG / "fig_drag_vs_rpm2.png",
    "S24_2_cd_vs_re.png": IMG / "fig_cd_vs_re.png",
    "S24_3_stability_15min.png": IMG / "fig_stability_15min.png",
}
FROM_ZIP = {
    "S03_2_cfd_midplane_velocity.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig01_midplane_mean_velocity.png",
    "S03_3_cfd_centreline.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig02_centreline_speed_and_static_pressure.png",
    "S03_4_cfd_uniformity.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig04_test_section_uniformity.png",
    "S03_5_cfd_cube_wake.png": "08_Simulations/1_Airflow_and_Fan/CFD/figures/fig06_cube_wake.png",
    "S03_6_fan_curve_digitised.png": "08_Simulations/1_Airflow_and_Fan/plots/00_fan_curve_digitisation_proof.png",
    "S03_8_spice_tach_input.png": "08_Simulations/2_SPICE_circuit/plots/02_tach_input.png",
    "S03_9_spice_level_shifter.png": "08_Simulations/2_SPICE_circuit/plots/07_bss138_level_shifter.png",
    "S03_10_spice_ntc.png": "08_Simulations/2_SPICE_circuit/plots/03_ntc_ambient.png",
    "S03_11_wokwi_drag_steps.png": "08_Simulations/3_Wokwi_firmware/drag_steps_plot.png",
    "S03_12_wokwi_lcd_force.png": "08_Simulations/3_Wokwi_firmware/screenshots/R31_drag_step3_duty100_lcd_F_0.003498N.png",
}
TABLES = {  # made by make_tables.py, renamed to their step
    "T5_design_rules.png": "S02_1_design_rules_table.png",
    "T1_laser_cut_list.png": "S05_1_laser_cut_list_table.png",
    "T2_print_list.png": "S06_1_print_list_table.png",
    "T3_bom_vendors.png": "S00_supplies_bom_table.png",
    "T4_pin_map.png": "S18_1_pin_map_table.png",
    "T6_troubleshooting.png": "S25_1_troubleshooting_table.png",
}

for name, src in COPY.items():
    shutil.copyfile(src, OUT / name)
with zipfile.ZipFile(ZIP) as z:
    for name, member in FROM_ZIP.items():
        (OUT / name).write_bytes(z.read(member))
for old, new in TABLES.items():
    if (OUT / old).exists():
        (OUT / old).replace(OUT / new)
# KiCad design schematic, page 1 (root sheet) at 150 dpi
d = fitz.open(ROOT / "04_Electronics/KiCad_Schematic/ENR206_Schematic.pdf")
print("kicad pages", d.page_count)
for i in range(min(d.page_count, 5)):
    d[i].get_pixmap(dpi=130).save(OUT / ("S03_7_kicad_sheet%d.png" % (i + 1)))
print(len(list(OUT.glob("*.png"))), "images in", OUT)
