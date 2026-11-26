"""15 Nov 2026 two-breadboard build: load 04_Electronics/NEW_wire_list.csv (made by tools/make_two_board_wirelist.py)
and swap it IN PLACE into make_electronics_manual, so every shared helper (WIRE, USED, wcol, stock_txt, draw_pb, ...)
sees the new wires. Import this before anything that reads em.WIRE.

Hole words in NEW_wire_list.csv:
  "TOP f30"  top board (small letters a-j, column 1 at the RIGHT)      -> internal "f30"
  "BOT C24"  bottom board (capital letters A-J, column 1 at the LEFT)  -> internal "C24"
  "TOP 3V3 rail" / "TOP GND rail"  top board outer strip (+ upper row, - lower row)  -> "T+@38" / "T-@36"
  "MID 5V rail"  / "MID GND rail"  top board middle strip (+ upper row, - lower row) -> "M+@15" / "M-@14"
  "BOT + rail"   / "BOT GND rail"  bottom board strip (- upper row, + lower row; not used) -> "B+@29" / "B-@29"
  (detail of a rail end = "col N")
"""
import make_electronics_manual as em

NEW_CSV = em.EL / "NEW_wire_list.csv"
_rows = em.read_csv(NEW_CSV)
em.WIRES[:] = _rows
em.WIRE.clear()
em.WIRE.update((w["wire"], w) for w in _rows)
em.USED[:] = [w for w in _rows if w["status"] != "NOT USED"]
em.NOT_USED[:] = [w["wire"] for w in _rows if w["status"] == "NOT USED"]
em.FLAT_PATH.clear()                     # nothing lies under the ESP32 any more

RAIL2 = {"TOP 3V3 rail": "T+", "TOP GND rail": "T-", "MID 5V rail": "M+", "MID GND rail": "M-",
         "BOT + rail": "B+", "BOT GND rail": "B-"}
RAILWORD = {"T+": "3V3 rail (+, top board's top strip)", "T-": "GND rail (-, top board's top strip)",
            "M+": "5V rail (+, middle strip)", "M-": "GND rail (-, middle strip)",
            "B+": "bottom board's + rail (not used)", "B-": "bottom board's - rail (not used)"}


def hole2(pt, detail):
    """wire end -> internal hole ('f30', 'C24', 'T+@38', ...) or None when the end is not on a breadboard."""
    if pt in RAIL2:
        return "%s@%s" % (RAIL2[pt], detail.split()[-1])
    if pt.startswith(("TOP ", "BOT ")):
        return pt[4:]
    return None


def board_of(h):
    """'top' or 'bottom' for an internal hole."""
    if "@" in h:
        return "bottom" if h.startswith("B") else "top"
    return "top" if h[0].islower() else "bottom"


em.bb_hole = hole2                         # shared helpers that call em.bb_hole now understand the new words
USED_IDS = [w["wire"] for w in em.USED]

# rail holes on the user's boards (photo, 15 Nov 2026): groups of 5 at columns 3-7, 9-13, ..., 57-61 on EVERY strip
# (no hole at 2, 8, 14, 20, 26, 32, 38, 44, 50, 56). The rail breaks are at column 32; the user's joining wires span 31 -> 33.
RAIL_COLS = [c for c in range(3, 62) if (c - 3) % 6 != 5]
# real spacing (photo): rail rows sit further from the hole grid than em.BB_ROW_OFF draws them:
# top strip - row = 2.9 pitches above row a, + row = 3.9; middle strip + row = 2.9 below row j, - row = 3.9;
# bottom board strip - row = 2.9 below row J, + row = 3.9.
RAIL_GAP = (2.9, 3.9)
