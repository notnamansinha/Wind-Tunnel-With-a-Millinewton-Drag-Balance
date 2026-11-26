"""Two-breadboard layout (15 Nov 2026, user photo): 04_Electronics/wire_list.csv -> 04_Electronics/NEW_wire_list.csv.

The user joined 2 breadboards; the ESP32 sits across both:
  TOP board    (small letters a-j, column 1 at the RIGHT): ESP32 VIN..EN pins in row h, columns 37 -> 23.
  BOTTOM board (capital letters A-J, column 1 at the LEFT): ESP32 3V3..D23 pins in row A, columns 24 -> 38.
  The bottom board's top rail strip was removed.
Rails used: TOP board outer strip  + = 3V3, - = GND   ("TOP 3V3 rail" / "TOP GND rail")
            TOP board middle strip + = 5V,  - = GND   ("MID 5V rail" / "MID GND rail"; right part, columns 2-18 only)
            BOTTOM board strip: not used (its 2 joining wires may stay).
No power switch (lab supply output button = on / off): W03 becomes a link PB F4 -> PB H2, W04 not used.
Same circuit, same nets, same wire numbers; W78 and W95 are no longer needed, W86 starts at the ESP32 directly.
"""
import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "04_Electronics" / "wire_list.csv"
DST = REPO / "04_Electronics" / "NEW_wire_list.csv"

T, B = "TOP ", "BOT "
T3, TG, M5, MG, BG, BP = "TOP 3V3 rail", "TOP GND rail", "MID 5V rail", "MID GND rail", "BOT GND rail", "BOT + rail"

# wire: (from, from_detail, to, to_detail, stock or None = keep, span (U-kit) or None, note)
NEW = {
    "W03": ("PB F4", "12V_PROT track", "PB H2", "12V_SW track", "silicone red", None,
            "Replaces the power switch: the lab supply's OUTPUT button is the on / off"),
    "W15": ("U2.OUT+", "LM2596 U2 (5V_AUX)", M5, "col 3", None, None, ""),
    "W16": ("U2.OUT-", "LM2596 U2 (5V_AUX)", MG, "col 3", None, None, ""),
    "W17": (B + "C24", "ESP32 3V3", T3, "col 37", "M-M 20 cm", None, "3.3 V from the ESP32 (bottom board) up to the top board rail"),
    "W18": (T + "f36", "ESP32 GND", TG, "col 36", "U-kit", 9.9, "ESP32 GND (top board pin row) to the top GND rail"),
    "W19": (TG, "col 31", TG, "col 33", "U-kit", 2.0, "already fitted by the user (joins the 2 rail halves)"),
    "W20": (T3, "col 31", T3, "col 33", "U-kit", 2.0, "already fitted by the user (joins the 2 rail halves)"),
    "W21": (BP, "col 31", BP, "col 33", "U-kit", 2.0, "already fitted; the bottom board's rail is not used - it may stay"),
    "W22": (BG, "col 31", BG, "col 33", "U-kit", 2.0, "already fitted; the bottom board's rail is not used - it may stay"),
    "W23": (TG, "col 10", MG, "col 10", "U-kit", 17.8, "joins the top GND rail to the middle GND rail"),
    "W24": (T + "f30", "ESP32 GPIO25", T + "c9", "R1.1", "M-M 20 cm", None, ""),
    "W25": (T + "a6", "Q1.E", TG, "col 6", "U-kit", 2.9, ""),
    "W26": ("PB G24", "FAN_PWM track", T + "a4", "Q1.C", None, None, ""),
    "W27": ("PB H24", "FAN_TACH track", T + "c2", "R3.2", None, None, ""),
    "W28": ("PB R24", "GND track", MG, "col 4", None, None, ""),
    "W29": (T + "f32", "ESP32 GPIO27", T + "b2", "R3.2", "M-M 20 cm", None, ""),
    "W30": (B + "C34", "ESP32 GPIO21", T + "e18", "SDA bus", "M-M 20 cm", None, "SDA from the ESP32 (bottom board) up to the SDA column 18"),
    "W31": (B + "C37", "ESP32 GPIO22", T + "e11", "SCL bus", "M-M 20 cm", None, "SCL from the ESP32 (bottom board) up to the SCL column 11"),
    "W32": ("U5.VCC", "BMP280 #1", T3, "col 27", None, None, ""),
    "W33": ("U5.GND", "BMP280 #1", TG, "col 27", None, None, ""),
    "W34": ("U5.SCL", "BMP280 #1", T + "b11", "SCL bus", None, None, ""),
    "W35": ("U5.SDA", "BMP280 #1", T + "b18", "SDA bus", None, None, ""),
    "W38": ("U7.VCC", "INA219", T3, "col 21", None, None, ""),
    "W39": ("U7.GND", "INA219", TG, "col 21", None, None, ""),
    "W40": ("U7.SCL", "INA219", T + "c11", "SCL bus", None, None, ""),
    "W41": ("U7.SDA", "INA219", T + "c18", "SDA bus", None, None, ""),
    "W42": ("U6.VCC", "MPU6050", T3, "col 35", None, None, ""),
    "W43": ("U6.GND", "MPU6050", TG, "col 35", None, None, ""),
    "W44": ("U6.SCL", "MPU6050", T + "d11", "SCL bus", None, None, ""),
    "W45": ("U6.SDA", "MPU6050", T + "d18", "SDA bus", None, None, ""),
    "W47": (T + "a18", "SDA bus", T + "a17", "level converter LV1", "U-kit", 1.0, "SDA column 18 -> level converter LV1 column 17"),
    "W48": (T + "a11", "SCL bus", T + "a12", "level converter LV4", "U-kit", 1.0, "SCL column 11 -> level converter LV4 column 12"),
    "W49": (T + "a15", "level converter LV", T3, "col 15", "U-kit", 3.9, ""),
    "W50": (T + "a14", "level converter GND", TG, "col 13", "U-kit", 3.1, ""),
    "W51": (T + "j15", "level converter HV", M5, "col 15", "U-kit", 2.9, ""),
    "W52": (T + "j14", "level converter GND", MG, "col 13", "U-kit", 4.0, ""),
    "W53": ("DS1.GND", "LCD", MG, "col 5", None, None, ""),
    "W54": ("DS1.VCC", "LCD", M5, "col 5", None, None, ""),
    "W55": ("DS1.SDA", "LCD", T + "i17", "level converter HV1", None, None, ""),
    "W56": ("DS1.SCL", "LCD", T + "i12", "level converter HV4", None, None, ""),
    "W57": (T + "f29", "ESP32 GPIO33", T + "c16", "level converter LV2", "M-M 20 cm", None, ""),
    "W58": (T + "f31", "ESP32 GPIO26", T + "c13", "level converter LV3", "M-M 20 cm", None, ""),
    "W59": ("U4.GND", "HX711", MG, "col 9", None, None, ""),
    "W60": ("U4.DT (DOUT)", "HX711", T + "h16", "level converter HV2", None, None, ""),
    "W61": ("U4.SCK (PD_SCK)", "HX711", T + "h13", "level converter HV3", None, None, ""),
    "W62": ("U4.VCC", "HX711", M5, "col 9", None, None, ""),
    "W67": (T + "f26", "ESP32 GPIO34", T + "b53", "C3.1", "M-M 20 cm", None, ""),
    "W68": ("RV1.CCW end", "speed knob", TG, "col 54", None, None, ""),
    "W69": ("RV1.Wiper", "speed knob", T + "c53", "C3.1", None, None, ""),
    "W70": ("RV1.CW end", "speed knob", T3, "col 54", None, None, ""),
    "W71": (T + "f27", "ESP32 GPIO35", T + "c56", "C4.1 / R6.2", "M-M 20 cm", None, ""),
    "W72": ("RT1.1", "ambient NTC", T + "d56", "C4.1 / R6.2", None, None, ""),
    "W73": ("RT1.2", "ambient NTC", TG, "col 58", None, None, ""),
    "W74": (T + "f28", "ESP32 GPIO32", T + "c59", "C5.1 / R9.1", "M-M 20 cm", None, ""),
    "W75": ("PB Q15", "NTC_HEAT track", T + "d59", "C5.1 / R9.1", None, None, ""),
    "W86": (B + "C32", "ESP32 GPIO18", "PB N24", "SERVO_SIG track", "M-F 30 cm", None, "optional servo: straight from the ESP32 pin"),
    "W89": ("U10.VCC", "BMP280 #2", T3, "col 23", None, None, ""),
    "W90": ("U10.GND", "BMP280 #2", TG, "col 23", None, None, ""),
    "W91": ("U10.SCL", "BMP280 #2", T + "b12", "level converter LV4 column (SCL)", None, None, ""),
    "W92": ("U10.SDA", "BMP280 #2", T + "b17", "level converter LV1 column (SDA)", None, None, ""),
}
# rail holes on the user's boards (photo, 15 Nov): groups of 5 at columns 3-7, 9-13, ..., 57-61 (no hole at 2, 8, 14, ...)
RAIL_COLS = [c for c in range(3, 62) if (c - 3) % 6 != 5]
PURPOSE = {"W01": "Lab supply + (screwed into J1 +) -> perfboard", "W08": "Lab supply - (screwed into J1 -) -> perfboard GND",
           "W05": "12 V (after the F4-H2 link) to the INA219 shunt"}
DROP = {"W04": "switch removed (lab supply)", "W78": "servo signal now W86 straight from the ESP32",
        "W95": "SCL link now W48"}


def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8", newline="")))
    cols = list(rows[0].keys())
    seen = set()
    for r in rows:
        w = r["wire"]
        if w in DROP:
            for k in cols:
                if k != "wire":
                    r[k] = ""
            r["status"], r["stock"], r["length_mm"], r["note"] = "NOT USED", "none", "0", DROP[w]
            continue
        if w in PURPOSE and w not in NEW:
            r["purpose"] = PURPOSE[w]
        if w not in NEW:
            continue
        seen.add(w)
        f, fd, t, td, stock, span, note = NEW[w]
        r["from"], r["from_detail"], r["to"], r["to_detail"] = f, fd, t, td
        if stock:
            r["stock"] = stock
            r["qty"] = "1"
            if stock == "M-M 20 cm":
                r["kind"], r["length_mm"], r["stock_colour"], r["length_basis"] = "jumper", "150", "any (net colour if left)", "jumper"
            if stock == "M-F 30 cm":
                r["kind"], r["length_mm"], r["length_basis"] = "lead", "250", "jumper"
            if stock.startswith("silicone"):
                r["kind"], r["length_mm"], r["length_basis"] = "lead", "20", "perfboard link"
        if span is not None:
            r["kind"], r["length_basis"] = "jumper", "span %.1f holes" % span
            r["length_mm"] = "%d" % round(span * 2.54)
        if w in PURPOSE:
            r["purpose"] = PURPOSE[w]
        if w == "W03":
            r["purpose"] = "12V_PROT -> 12V_SW link (no switch)"
            r["net"] = "12V_SW"
        if w in ("W21", "W22"):
            r["net"] = "not used"
        r["note"] = note
    assert seen == set(NEW), set(NEW) - seen
    for r in rows:                       # every rail end must be a real hole on the user's boards
        for pt, det in ((r["from"], r["from_detail"]), (r["to"], r["to_detail"])):
            if "rail" in pt and r["status"] != "NOT USED":
                c = int(det.split()[-1])
                assert c in RAIL_COLS, (r["wire"], pt, c)
    with open(DST, "w", encoding="utf-8", newline="") as fo:
        wr = csv.DictWriter(fo, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)
    used = [r for r in rows if r["status"] != "NOT USED"]
    print("wrote %s: %d wires in use" % (DST.name, len(used)))


if __name__ == "__main__":
    main()
