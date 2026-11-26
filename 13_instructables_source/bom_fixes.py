"""Corrections to the BOM CSV rows that come from the original order sheet (applied by make_attachments.py).

Run on its own to patch ../attachments/00_BOM_with_vendors.csv and its copies in instructables_individual/ in place:
    python bom_fixes.py
"""
import csv
import io
from pathlib import Path


def fix(rows):
    """rows: list of lists, first row the header. Returns the corrected rows."""
    h = rows[0]
    i_item, i_qty, i_used, i_for = h.index("item"), h.index("qty"), h.index("in_final_build"), h.index("used_for")
    rows = [r for r in rows if r]        # the first export wrote CR CR LF line ends, which read back as blank rows
    for r in rows[1:]:
        item = r[i_item]
        if item.startswith("SG90"):
            r[i_used] = "no (optional, not fitted)"
            r[i_for] = "Optional servo; not fitted in the finished tunnel."
        elif item.startswith("830-point breadboard"):
            r[i_qty] = "2 pcs"
            r[i_for] = "The ESP32 straddles both boards (Step 22)."
        elif item.startswith("BMP280 GY-BMP280"):
            r[i_for] = ("Arrived as 2 x BMP180 (GY-68), which the firmware needs: one in the settling-chamber pod, one in the "
                        "balance-box pod, both at 0x77 on separate I2C buses. Buy boards sold as BMP180.")
        elif item.startswith("LM2596"):
            r[i_for] = "U2, 12 V to 5.0 V (1 used, 1 spare)."
        elif item.startswith("M3/M4 screws"):
            r[i_for] = "Supplies lists the screws you need (and the ones you only need if you bolt instead of gluing)."
    return rows


if __name__ == "__main__":
    att = Path(__file__).resolve().parent.parent / "attachments"
    for p in [att / "00_BOM_with_vendors.csv"] + sorted((att / "instructables_individual").glob("k*/00_BOM_with_vendors.csv")):
        rows = list(csv.reader(open(p, encoding="utf-8-sig", newline="")))
        buf = io.StringIO()
        csv.writer(buf).writerows(fix(rows))
        p.write_bytes(buf.getvalue().encode("utf-8"))   # csv already ends lines with CR LF
        print("fixed", p)
