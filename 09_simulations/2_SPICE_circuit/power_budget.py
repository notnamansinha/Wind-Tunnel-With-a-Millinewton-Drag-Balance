"""08 Power budget (calculation, not SPICE) for the ENR206 wind-tunnel electronics - final parts (R3.2: + BMP280 #2 U10).

Rails:
  USB   laptop USB 5 V -> ESP32 DevKit V1 (AMS1117-3.3 regulator + USB-UART bridge). ESP32 on USB ONLY.
  3V3   ESP32 board regulator output: ESP32, BMP280, INA219 logic, MPU6050, NTC divider, knob, pull-ups.
  5V    5V_AUX = LM2596 module #1 set to 5.00 V: JHD162A LCD + PCF8574 backpack, HX711 + 1 kg cell,
        level-converter HV side.
  SERVO LM2596 module #2 (second module bought): OPTIONAL SG90 supply, otherwise a spare (not connected).
  12V   RIVER FOX 12 V 2 A adapter -> F1 1 A -> D1 -> SW1 -> fan + LM2596 input(s) + heated probe (HOLD).

Every load line names where its number comes from:
  DS    = datasheet value (document named in the line)
  SIM   = produced by a SPICE deck in this folder (value read from out/*.log)
  CALC  = Ohm's-law calculation from the schematic values
  ASSUMED = no datasheet value available - measure it (bench check list in SPICE_results.md)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Load:
    rail: str
    name: str
    typ_mA: float
    max_mA: float
    source: str


def build_loads(sim: dict[str, float]) -> list[Load]:
    g = lambda k, d=float("nan"): sim.get(k, d)  # noqa: E731
    i_ntc_typ = (3.3 - g("ntc.nom.v_25C")) / 10.0          # mA through R6 at 25 C
    i_ntc_max = g("ntc.nom.i_div_max_mA")
    i_q1_base = -g("fan.rp1050.d50.igpio_on") * 1e3
    i_heat_typ = (12.0 - g("heat.vs12.0.tsweep.vheat_25C")) / 4.7 if "heat.vs12.0.tsweep.vheat_25C" in sim else float("nan")
    i_heat_max = g("heat.vs12.6.short.i_r7_mA")
    i_i2c_line = g("i2c.v33.rp2422.7.cb100p.isink_mA")
    return [
        # ---------------- 12 V (adapter -> F1 -> D1 -> SW1)
        Load("12V", "Fan Arctic P12 Pro", 330, 330,
             "DS Arctic P12 Pro spec sheet (research/datasheets): 'Current 0.33 A' at 12 V (rated)"),
        Load("12V", "Heated probe R7 + RT2 (HOLD)", i_heat_typ, i_heat_max,
             "SIM deck 04: 12 V, RT2 = 10 k at 25 C (typ) / 12.6 V, RT2 shorted (max)"),
        Load("12V", "INA219 VIN+/VIN- input bias", 0.02, 0.04,
             "DS TI INA219 SBOS448: input bias current ~20 uA"),
        # ---------------- 5V_AUX (LM2596 #1 output)
        Load("5V", "JHD162A LCD logic (HD44780-type controller)", 1.5, 3.0,
             "DS JHD162A spec (Jinghua): IDD 1.5 mA typ / 3.0 mA max at VDD 5 V"),
        Load("5V", "JHD162A LED backlight (via backpack transistor)", 30, 120,
             "ASSUMED: typ 30 mA (typical blue 1602 + backpack); max 120 mA (16x2 LED backlights list IF 100-130 mA; "
             "JHD162A backlight table not readable) - MEASURE"),
        Load("5V", "PCF8574 backpack (IC + backlight transistor base drive)", 0.1, 0.4,
             "DS TI PCF8574 SCPS068K: ICC 40 uA typ / 100 uA max at 100 kHz; + ASSUMED <= 0.3 mA base drive from P3"),
        Load("5V", "Backpack I2C pull-ups 2 x 4.7 k (when SDA/SCL low)", 0.2, 2.13,
             "CALC 5 V / 4.7 k = 1.06 mA per line held low (pull-up value ASSUMED - measure SDA-VCC unpowered)"),
        Load("5V", "HX711 chip (analog incl. regulator + digital)", 1.5, 1.5,
             "DS Avia HX711 datasheet Table 2: analog 1400 uA + digital 100 uA, normal operation (no max given)"),
        Load("5V", "1 kg load-cell bridge excitation (AVDD ~4.3 V)", 4.3, 4.8,
             "CALC green module AVDD = 1.25 V x (1 + 20 k / 8.2 k) = 4.30 V across an ASSUMED ~1 k bridge "
             "(0.9 k for max) - cell resistance not measured"),
        Load("5V", "HX711 module AVDD divider 20 k + 8.2 k", 0.15, 0.15, "CALC 4.3 V / 28.2 k"),
        Load("5V", "Level converter HV pull-ups 4 x 10 k (when low)", 0.8, 2.0,
             "CALC 0.5 mA per HV line held low; typ: HX711 SCK idles low (0.5) + others ~0.3"),
        # ---------------- 3.3 V (ESP32 DevKit regulator, powered from laptop USB)
        Load("3V3", "ESP32-WROOM-32, 240 MHz, Wi-Fi/BT off", 30, 68,
             "DS Espressif ESP32 datasheet, modem-sleep 240 MHz: 30-68 mA (firmware never starts the radio)"),
        Load("3V3", "DevKit power LED", 2, 3, "ASSUMED (LED + series resistor on 3V3)"),
        Load("3V3", "GY-BMP280 (normal mode, x16 p / x2 T, 63 ms standby)", 0.6, 1.12,
             "DS Bosch BMP280 BST-BMP280-DS001: IDD peak during pressure measurement 720 uA typ / 1120 uA max "
             "(typ = ~80 % duty with the firmware's x16 oversampling)"),
        Load("3V3", "CJMCU-219 INA219 logic", 0.7, 1.0, "DS TI INA219 SBOS448: IQ 0.7 mA typ, 1 mA max"),
        Load("3V3", "GY-521 MPU6050 (OPTIONAL) incl. board LED", 4.9, 5.4,
             "DS InvenSense PS-MPU-6000A: gyro + accel 3.9 mA; + ASSUMED ~1-1.5 mA GY-521 power LED"),
        Load("3V3", "Ambient NTC divider R6 + RT1 (MF58 B3950)", i_ntc_typ, i_ntc_max,
             "SIM deck 03: 25 C (typ) / maximum over 0-60 C (60 C)"),
        Load("3V3", "Knob pot 10 k", 0.33, 0.33, "CALC 3.3 V / 10 k"),
        Load("3V3", "Tach pull-up R3 (when tach low)", 0.165, 0.33, "CALC 3.3 V / 10 k, 50 % duty typ"),
        Load("3V3", "I2C 3.3 V pull-ups (2.42 k per line, BMP280 pull-ups lifted, when low)", 0.3, 2 * i_i2c_line,
             "SIM deck 06: sink current per line low; both lines low = max (typ: bus idle most of the time)"),
        Load("3V3", "Converter LV pull-ups ch 3-4 (HX711, when low)", 0.33, 0.66,
             "CALC 3.3 V / 10 k per line low; SCK idles low"),
        Load("3V3", "GPIO25 base drive to Q1 (when on)", i_q1_base / 2, i_q1_base, "SIM deck 01: GPIO current with Q1 on"),
        # ---------------- USB 5 V (laptop port) on top of the 3V3 rail
        Load("USB", "USB-UART bridge (CP2102 on DevKit V1)", 20, 26,
             "DS Silicon Labs CP2102: supply current, normal operation 20 mA typ / 26 mA max (CH340 boards draw less)"),
        Load("USB", "AMS1117-3.3 quiescent", 5, 10, "DS AMS1117: quiescent current 5 mA typ / 10 mA max"),
    ]


SERVO = {  # OPTIONAL SG90 on LM2596 #2 - no manufacturer current specification exists for this part (ASSUMED)
    "idle": 10.0, "moving": 250.0, "stall": 700.0,
}
LM2596_EFF = {"typ": 0.80, "light_load": 0.70}  # DS TI LM2596: 5-V version, 80 % typ at VIN 12 V, 3 A; 70 % assumed below 300 mA
LM2596_IQ_mA = {"typ": 5.0, "max": 10.0}        # DS TI LM2596: quiescent current 5 mA typ, 10 mA max
V_BUCK_IN = 11.5                                  # 12V_SW after D1 (deck 11: 11.5-11.6 V nominal)
FUSE_A = 1.0
FUSE_DERATE = 0.75   # fuse-manufacturer guidance (Littelfuse): run at <= 75 % of rating at 25 C
ADAPTER_A = 2.0      # RIVER FOX 12 V 2 A label
USB_A = 0.5          # USB 2.0 port, 500 mA
# INA219 as configured by the firmware: ina219.begin() -> Adafruit setCalibration_32V_2A():
# PGA /8 (+/-320 mV), 32 V bus range, 12-bit 532 us conversions, current LSB 100 uA (cal 4096).
INA219_RANGE_A = 0.320 / 0.1   # +/-320 mV across the 0.1 ohm shunt = +/-3.2 A


def buck_in_mA(i_out_mA: float, which: str) -> tuple[float, float]:
    eff = LM2596_EFF["typ"] if i_out_mA > 300 else LM2596_EFF["light_load"]
    iq = LM2596_IQ_mA["typ"] if which == "typ" else LM2596_IQ_mA["max"]
    return 5.0 * i_out_mA / (eff * V_BUCK_IN) + iq, eff


def compute(sim: dict[str, float]) -> dict:
    loads = build_loads(sim)
    sums = {}
    for rail in ("12V", "5V", "3V3", "USB"):
        sums[rail] = {
            "typ_mA": sum(l.typ_mA for l in loads if l.rail == rail),
            "max_mA": sum(l.max_mA for l in loads if l.rail == rail),
        }
    usb = {k: sums["3V3"][f"{k}_mA"] + sums["USB"][f"{k}_mA"] for k in ("typ", "max")}
    scen = {}
    for label, servo, which in (("normal, LM2596 #2 spare", None, "typ"),
                                ("worst, LM2596 #2 spare", None, "max"),
                                ("servo idle (LM2596 #2)", "idle", "max"),
                                ("servo moving (LM2596 #2)", "moving", "max"),
                                ("servo stalled (LM2596 #2)", "stall", "max")):
        i5 = sums["5V"][f"{which}_mA"]
        i_b1, eff1 = buck_in_mA(i5, which)
        i_b2, eff2 = (0.0, None)
        if servo is not None:
            i_b2, eff2 = buck_in_mA(SERVO[servo], which)
        i12 = sums["12V"][f"{which}_mA"] + i_b1 + i_b2
        scen[label] = {
            "i5V_mA": i5, "lm2596_1_eff": eff1, "lm2596_1_in_mA": i_b1,
            "servo_mA": SERVO[servo] if servo else 0.0, "lm2596_2_eff": eff2, "lm2596_2_in_mA": i_b2,
            "i12V_total_mA": i12,
            "fuse_load_pct": 100 * i12 / (FUSE_A * 1000),
            "adapter_load_pct": 100 * i12 / (ADAPTER_A * 1000),
            "below_derated_fuse": i12 <= FUSE_DERATE * FUSE_A * 1000,
        }
    # 5V_AUX worst-case LM2596 #1 input power (used as the constant-power load in deck 11)
    p_lm1_worst_W = 5.0 * sums["5V"]["max_mA"] / 1000 / LM2596_EFF["light_load"] + V_BUCK_IN * LM2596_IQ_mA["max"] / 1000
    return {
        "loads": [l.__dict__ for l in loads],
        "rail_sums": sums,
        "usb_total_mA": usb,
        "usb_limit_mA": USB_A * 1000,
        "scenarios": scen,
        "servo_assumed_mA": SERVO,
        "fuse_A": FUSE_A,
        "fuse_derate": FUSE_DERATE,
        "adapter_A": ADAPTER_A,
        "lm2596_1_worst_input_W": p_lm1_worst_W,
        "ina219_range_A": INA219_RANGE_A,
        "fan_shunt_mV": 330 * 0.1,
        "usb_3v3_max_mA": sums["3V3"]["max_mA"],
    }


def table_text(res: dict) -> str:
    lines = ["08 Power budget (calculation, not SPICE) - final parts R3.2 (+ BMP280 #2 U10)",
             "Sources: DS = datasheet, SIM = SPICE deck, CALC = calculation, ASSUMED = measure", ""]
    names = {"12V": "12 V loads other than the LM2596 inputs (after F1/D1/SW1)",
             "5V": "5V_AUX = LM2596 #1 output",
             "3V3": "3V3 = ESP32 DevKit regulator (from laptop USB)",
             "USB": "USB 5 V extra (on top of the 3V3 rail)"}
    for rail in ("12V", "5V", "3V3", "USB"):
        lines.append(f"[{rail}] {names[rail]}")
        for l in res["loads"]:
            if l["rail"] == rail and (l["typ_mA"] or l["max_mA"]):
                lines.append(f"  {l['name']:<56s} typ {l['typ_mA']:8.3f} mA   max {l['max_mA']:8.3f} mA   ({l['source']})")
        s = res["rail_sums"][rail]
        lines.append(f"  {'SUM':<56s} typ {s['typ_mA']:8.3f} mA   max {s['max_mA']:8.3f} mA")
        lines.append("")
    u = res["usb_total_mA"]
    lines.append(f"USB port total (3V3 rail + bridge + regulator): typ {u['typ']:.1f} mA, max {u['max']:.1f} mA "
                 f"of {res['usb_limit_mA']:.0f} mA")
    lines.append(f"LM2596 #1 worst input power (used in deck 11): {res['lm2596_1_worst_input_W']:.2f} W")
    lines.append("")
    lines.append("12 V rail scenarios (fan + heated probe + LM2596 #1 input [+ LM2596 #2 for the servo]):")
    for k, v in res["scenarios"].items():
        l2 = f", LM2596 #2 in {v['lm2596_2_in_mA']:6.1f} mA (servo {v['servo_mA']:.0f} mA)" if v["lm2596_2_eff"] else ""
        lines.append(f"  {k:<28s} 5V_AUX {v['i5V_mA']:6.1f} mA, LM2596 #1 in {v['lm2596_1_in_mA']:6.1f} mA "
                     f"(eff {v['lm2596_1_eff']:.2f}){l2}; 12 V total {v['i12V_total_mA']:6.1f} mA = "
                     f"{v['fuse_load_pct']:.0f} % of the 1 A fuse, {v['adapter_load_pct']:.0f} % of the 2 A adapter; "
                     f"<= 75 % derated: {v['below_derated_fuse']}")
    lines.append(f"INA219 as configured by the firmware (ina219.begin(): PGA /8, +/-320 mV, 0.1 ohm): full scale "
                 f"{res['ina219_range_A']:.2f} A, current LSB 0.1 mA; fan 0.33 A -> {res['fan_shunt_mV']:.0f} mV")
    return "\n".join(lines)
