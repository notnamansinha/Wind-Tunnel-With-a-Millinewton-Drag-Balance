"""3D-printed parts guide (R3.2): the two print plates, settings and tips, then one page per printed part
followed by its dimensioned drawing (vector, from Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf).

    python make_print_parts_id.py            -> renders everything + the PDF
    python make_print_parts_id.py --pdf      -> PDF only, reusing the rendered pictures in build/print_id_img
    python make_print_parts_id.py --plates   -> renders only the plate pictures, then the PDF
Output: env PRINT_ID_OUT, default 03_3D_Printing/ENR206_R3.2_3D_Printed_Parts_Guide.pdf.

Part pictures = tunnel_spec.json part features (identical to the released STLs in 03_3D_Printing/Released, checked to
0.005 mm). Plate pictures = the plate STLs themselves (trimesh), each piece matched to plate_manifest.json by position.
Text sources: 03_3D_Printing/README.md, Print_Plates_Kobra_Neo_2/README.md, PRINT_SETTINGS.csv, Build Guide section 3.
Every dimension carries its unit (mm).
"""
import csv
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image
from reportlab.lib.colors import Color
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader

import scene as sc
import step_images as si
from annot import Ann, RED
from raster import Obj, render, finish, make_cam
from docstyle import (Doc, PW, PH, NAVY, ORANGE as ORC, ORANGE_D as ORD, INK, GREY, LINE, PALE, PALE_B, WHITE,
                      wrap, para, img, box, warn, heading)

IMG = sc.ROOT / "build" / "print_id_img"
IMG.mkdir(parents=True, exist_ok=True)
OUT = Path(os.environ.get("PRINT_ID_OUT", sc.ROOT.parent / "03_3D_Printing" / "ENR206_R3.2_3D_Printed_Parts_Guide.pdf"))
PRINT_DIR = sc.ROOT.parent / "03_3D_Printing"
PLATE_DIR = PRINT_DIR / "Print_Plates_Kobra_Neo_2"
DWG_PDF = sc.ROOT / "Drawings_PDF" / "ENR206_R3.2_Simple_Drawings.pdf"
DWG_FRAME = pymupdf.Rect(27.6, 27.6, 1163.0, 814.3)  # the sheet's drawing frame (A3, pt), outer zone ticks dropped
S = si.S

# ------------------------------------------------------------------------------------------------ part data
# feats: (local point, label, offset px) on the main view; feats2: on the second (from below / behind) view.
# one: (view, caption) for the actual-size outline page. after: fit tips once printed. pnote: extra print note.
PARTS = {
    "P03": dict(name="Load-cell pedestal (fixed end)", qty=1, plate=2, colour="tallest part (67 mm)",
                feats=[((16.5, -10, 5), "4 holes Ø3.4 mm\nin the flange", (110, 40)),
                       ((0, -12.5, 64), "U cradle on top,\n13.5 mm gap", (120, -50)),
                       ((-11.5, 0, 60.65), "Ø5.5 mm slot through\nBOTH cheeks", (-130, -40))],
                feats2=[((0, 15, 30), "tall solid block\n23 x 25 mm", (110, -20))],
                look=["The tallest print: a 43 x 30 mm flange with a tall block standing on it.",
                      "Flange has 4 corner holes. The top ends in a U with a slot through both sides.",
                      "Not P13: P13 has the same 43 x 30 mm base but two THIN posts and no block.",
                      "Not P08: P08 has the same U but is small (26.7 mm) and has no flange."],
                where="Screwed onto base plate M02 under the test section, inside the balance box. "
                      "It holds the FIXED end of the load cell (cell in the U, M4 screws + Ø9 mm washers through the slots).",
                after=["Push the cell's cable end in until it is flush with the outer end of the cradle.",
                       "Cell screws: M4 x 12 mm + standard Ø9 mm washer, through either Ø5.5 mm slot.",
                       "Cell loose in the 13.5 mm U: wrap tape round it. Tight: sand the cheeks inside.",
                       "A drop of CA or hot glue also holds it. More on page {univ}.",
                       "To base M02: 4 x M3 x 12 mm + washer + nut."],
                step="Manual C4", one=((0, 0, 1), "seen from the top"), see=si.V_MAIN),
    "P13": dict(name="Overload-stop frame", qty=1, plate=1, colour="two thin posts",
                feats=[((-21.5, 0, 50.3), "Ø4.2 mm hole near the\ntop of each post\n(brass insert)", (-140, -30)),
                       ((0, -10, 4), "2 holes Ø3.4 mm\non the centre line", (60, 70)),
                       ((18, -6, 30), "thin post 7 x 12 mm,\n55.3 mm tall", (120, -20))],
                feats2=[],
                look=["A flat 43 x 30 mm plate with a thin post standing at each short end, like a goal post with no bar.",
                      "Each post has one Ø4.2 mm hole near the top, the two holes facing each other.",
                      "Not P03: P03 has a big solid block in the middle, P13 is empty between the posts."],
                where="Screwed onto base plate M02 around the sting clamp P08. The two stop screws in its posts "
                      "keep the load cell from bending more than 0.1 mm (overload stops).",
                after=["2 M3 x 6 mm heat-set inserts: iron at 190-200 °C, press gently and square.",
                       "Only 2.9 mm of wall is above each insert hole, so do not force it.",
                       "Stop screws M3 x 12 mm socket head, tips 0.1 mm from P08 (80 gsm paper), locked with nail varnish.",
                       "To base M02: 2 x M3 x 12 mm + washer + nut."],
                step="Manual C4", one=((0, 0, 1), "seen from the top"), see=si.V_MAIN),
    "P08": dict(name="Sting clamp (cell free end)", qty=1, plate=2, colour="small upside-down U",
                feats=[((0, 0, 12.35), "tiny Ø2.05 mm hole on top\n(the sting rod is glued in)", (110, -60)),
                       ((-11.5, 0, -1), "Ø5.5 mm slot in\nONE cheek only", (-130, 10)),
                       ((0, -12.5, -8), "U opening 13.5 mm\n(fits over the cell end)", (190, -10))],
                feats2=[],
                look=["A small block, 23 x 25 x 26.7 mm, shaped like an upside-down U.",
                      "One tiny Ø2.05 mm hole in the solid top. Only ONE of the two cheeks has a slot.",
                      "Not P03: same U, but P08 has no flange, is much shorter, and the slot is on one side only."],
                where="Clamped on the FREE end of the load cell (the end that moves). The Ø2 mm sting rod is glued "
                      "into its top hole and goes up through the floor to hold the model.",
                after=["Screw it from the -X side: only that cheek has the slot, the +X stop face is solid.",
                       "M4 x 12 mm + standard Ø9 mm washer only. A bigger washer or M5 head comes within 0.35 mm of the P13 post.",
                       "You must see light between each screw head and the P13 post.",
                       "Cell free end flush with the clamp end.",
                       "Sting: Ø2 mm rod cut to 48 mm, CA-glued 5 mm deep into the Ø2.05 mm socket."],
                pnote="Wants 100 % infill: set it per part in the .3mf (60 % with 4 walls is nearly solid anyway).",
                step="Manual C5", one=((0, -1, 0), "lying on its side (U shape)"), see=si.V_MAIN),
    "P04": dict(name="Model A - cube 12 mm", qty=1, plate=2, colour="12 mm cube",
                feats=[((0, -6, 6), "solid cube,\n12 x 12 x 12 mm", (110, -30))],
                feats2=[((0, 0, 0), "Ø2.2 mm hole, 5 mm deep,\nin ONE face only", (110, -40))],
                look=["A small solid cube, 12 mm on every side.",
                      "Exactly one face has a small Ø2.2 mm hole in its centre.",
                      "The only cube-shaped print. P07 is also a block but bigger (16 x 14 x 20 mm)."],
                where="The test MODEL. It slides onto the top of the Ø2 mm sting rod in the middle of the test section "
                      "(lid off), hole down. Its drag is what the tunnel measures.",
                after=["If the plate-2 tree supports grew into the Ø2.2 mm socket, clear it with a 2.2 mm drill.",
                       "Slip fit on the Ø2 mm sting, which comes up through the Ø8 mm floor hole.",
                       "Fit it with the lid OFF: it won't pass the lid ports."],
                step="Manual C8", one=((0, 0, 1), "any face"), see=si.V_MAIN),
    "P05": dict(name="Model B - sphere Ø13.5 mm", qty=1, plate=2, colour="ball",
                feats=[((0, -6.77, 6.77), "ball, Ø13.5 mm", (110, -30))],
                feats2=[((0, 0, 0), "Ø2.2 mm hole\n(fits on the sting)", (110, -40))],
                look=["The only round ball. Ø13.5 mm (same frontal area as the cube).",
                      "One small Ø2.2 mm hole; may still have support marks round it."],
                where="The second test MODEL. Swapped with the cube on the Ø2 mm sting rod. Stored on the base plate when not in use.",
                after=["Remove the tree supports, then clear the Ø2.2 mm socket with a 2.2 mm drill.",
                       "Slip fit on the Ø2 mm sting, which comes up through the Ø8 mm floor hole.",
                       "Fit it with the lid OFF: it won't pass the lid ports."],
                pnote="Needs tree supports from the build plate (set on plate 2).",
                step="Manual C8", one=((0, 0, 1), "any way"), see=si.V_MAIN),
    "P06": dict(name="Probe port collar", qty=2, plate=1, colour="square washer",
                feats=[((0, 3.2, 5), "Ø6.4 mm hole\nthrough", (120, -40)),
                       ((10, -10, 2.5), "20 x 20 mm,\n5 mm thick", (110, 50))],
                feats2=[],
                look=["A flat square 20 x 20 mm, 5 mm thick, with a round Ø6.4 mm hole through the middle.",
                      "You should have TWO identical ones.",
                      "Not P09: P09 is a bigger plate with NO hole. Not P12 / P15: those are round."],
                where="Glued on top of the clear lid M15 over its two Ø6 mm probe holes (one for the NTC probe). "
                      "The probe goes down through the collar into the air.",
                after=["Check the probe slides through the Ø6.4 mm bore before gluing.",
                       "Glue with CA or epoxy. While it sets, a Ø6 mm drill shank through collar and lid hole centres it.",
                       "Seal round the probe with Blu-Tack or a grommet."],
                step="Manual C3", one=((0, 0, 1), "flat"), see=si.V_MAIN),
    "P07": dict(name="Lid screw block", qty=4, plate=1, colour="block with a hole on top",
                feats=[((8, 7, 20), "Ø4.2 mm hole on top,\n8 mm deep (brass insert)", (110, -50)),
                       ((0, 0, 10), "solid block\n16 x 14 x 20 mm", (-110, 20))],
                feats2=[((8, 14, 10), "bottom and sides\nare plain", (100, 0))],
                look=["A solid block 16 x 14 x 20 mm with ONE hole in the top face only.",
                      "You should have FOUR identical ones (the most common print).",
                      "Not P04: P04 is a smaller 12 mm cube with a tiny Ø2.2 mm hole."],
                where="Glued to the OUTSIDE of the two clear side walls at the 4 corners of the test section, top flush with "
                      "the wall top. The lid M15 screws into their brass inserts (M3 x 8 mm).",
                after=["Press an M3 x 6 mm heat-set insert into the top hole: iron at 190-200 °C, slowly and square.",
                       "Glue (CA or epoxy) to the outside of the wall, top flush with the wall top.",
                       "The lid screws in with 4 x M3 x 8 mm."],
                step="Manual C1", one=((0, 0, 1), "standing up, hole on top"), see=si.V_MAIN),
    "P09": dict(name="MPU6050 mount plate", qty=1, plate=2, colour="plain plate",
                feats=[((13, 0, 4), "plain plate, NO holes\n26 x 22 x 4 mm", (100, -50))],
                feats2=[],
                look=["The plainest print: a flat 26 x 22 mm plate, 4 mm thick, with no holes at all.",
                      "Not P06: P06 is smaller, square and has a hole."],
                where="Glued on the fan saddle S5 (under the fan end). The GY-521 (MPU6050) vibration board is hot-glued flat on it.",
                after=["No screw holes: hot-glue the GY-521 board flat on top, pins free.",
                       "Then glue the plate onto fan saddle S5 (CA or hot glue)."],
                step="Manual C9", one=((0, 0, 1), "flat"), see=si.V_MAIN),
    "P10": dict(name="BMP280 tap pod (sealed)", qty=1, plate=1, colour="hollow box",
                feats=[((17, 0, 14), "OPEN side\n(glued against the wall)", (120, 40)),
                       ((17, 4.5, 28), "Ø4 mm wire hole\non top", (110, -50)),
                       ((0, 6, 14), "3 mm walls", (-100, -10))],
                feats2=[((17, 12, 14), "closed back", (100, 0))],
                look=["The only HOLLOW print: a 34 x 12 x 28 mm box with one big side open.",
                      "Small Ø4 mm hole in the top for the 4 sensor wires.",
                      "Not P07: P07 is solid with a hole in the top only."],
                where="Glued airtight on the OUTSIDE of the settling-chamber +Y wall at X 32-66 mm (not centred on the tap), "
                      "open side over the Ø2 mm pressure tap. The BMP280 sensor sits sealed inside it.",
                after=["BEFORE gluing: fit the J1 +Y middle bolt (M3 x 12 mm, Y 80.5 mm, Z 120 mm), head upstream.",
                       "Once the pod is glued only 7 mm of room is left (or fit it head downstream, nut upstream).",
                       "4 wires through the Ø4 mm hole: each 1.66 mm OD or less, soldered. Dupont housings won't pass.",
                       "Foam tape on the bare back of the BMP280, chip facing the tap: keeps foam off its vent hole.",
                       "One continuous glue bead all round, then seal the wire hole (hot glue or Blu-Tack)."],
                pnote="4 walls fill its 3 mm walls solid, so it stays airtight.",
                step="Manual C2", one=((0, -1, 0), "open side down"), see=(-0.55, 1.0, 0.6)),
    "P11": dict(name="Control panel bracket", qty=2, plate=1, colour="small L",
                feats=[((7.5, 8.5, 20), "upright, 20 mm", (110, -40)),
                       ((7.5, 0, 1.5), "foot, 10 mm", (-60, 60)),
                       ((15, 10, 10), "L-shape, 3 mm thick,\n15 mm wide", (120, 20))],
                feats2=[],
                look=["A small L-shaped angle, 15 mm wide, 3 mm thick. No holes.",
                      "You should have TWO identical ones."],
                where="Glued (CA) between the base plate and the control panel M23 (switch, knob, LCD), one at each end, panel standing on the +Y edge of the base.",
                after=["No holes and no inserts: glue it with CA when the panel goes on."],
                step="Manual C10", one=((1, 0, 0), "seen from the end (L shape)"), see=(-0.55, 1.0, 0.6)),
    "P12": dict(name="Anemometer port plug", qty=1, plate=1, colour="mushroom / button",
                feats=[((0, -9, 1), "Ø18 mm cap,\n2 mm thick", (110, -40))],
                feats2=[((0, -5.9, -1.5), "Ø11.8 mm stem,\n3 mm long", (110, 40))],
                look=["Looks like a button or mushroom: a Ø18 mm round cap with a short Ø11.8 mm stem under it.",
                      "Not P15: the pulley is bigger (Ø24 mm), has a groove round the edge and a hole in the middle.",
                      "Not P06: the collar is square with a hole."],
                where="Pushed into the Ø12 mm hole in the middle of the clear lid M15 (stem down) to seal it during drag runs.",
                after=["A laser-cut Ø12 mm hole comes out about Ø12.1-12.2 mm, so the stem is ~0.3 mm loose.",
                       "Wrap one turn of tape round the stem. The Ø18 mm cap face does the sealing.",
                       "Measure the lid. Under 3.0 mm thick? Sand the stem to match so it doesn't stick into the flow."],
                step="Manual C3", one=((0, -1, 0), "seen from the side"), see=si.V_MAIN),
    "P14": dict(name="Calibration pulley bracket", qty=1, plate=1, colour="longest part (92 mm)",
                feats=[((-20, -6, 2), "92 mm bar\n(longest print)", (-60, -70)),
                       ((-33.8, -6, -1.5), "small lip under\neach end", (-110, 50)),
                       ((-6.25, 0, -45), "Ø2 mm axle hole\nthrough both arms", (-140, 20)),
                       ((6.25, -4, -25), "2 arms, 49 mm long,\n6.5 mm gap", (120, 0))],
                feats2=[],
                look=["The longest print: a 92 mm bar with two arms hanging from its middle, like the letter T or a tuning fork.",
                      "Tiny Ø2 mm hole through the bottom of both arms. Two small lips under the bar near the ends."],
                where="Calibration only, lid off: sits across the top of the two test-section walls (lips inside the walls) "
                      "with the pulley P15 between its arms. Stored on the base plate otherwise.",
                after=["Lips span 69.6 mm, walls are 70 mm apart. Real acrylic (2.8-3.2 mm) and the cut can make it tight.",
                       "Won't drop in flat? Sand or file the OUTER faces of the two lips. Their side position doesn't matter.",
                       "Ø2 mm axle: press fit through both arms.",
                       "Calibration mass (0.1-5 g): the axle is 25 mm above the floor, so keep hook + mass under ~20 mm tall."],
                pnote="On plate 1: 5 mm brim and ~8 s minimum layer time, so the thin 49 mm arms cool.",
                step="Test T2", one=((0, -1, 0), "lying flat on its side"), see=(-0.62, -1.0, 0.75)),
    "P15": dict(name="Calibration pulley Ø24 mm", qty=1, plate=2, colour="grooved disc",
                feats=[((0, -12, 5), "Ø24 mm disc,\n5 mm thick", (110, -40)),
                       ((0, 0, 5), "Ø2.3 mm\ncentre hole", (-90, -60))],
                feats2=[((0, -10, 2.5), "groove Ø20 mm round\nthe edge (thread runs here)", (110, 40))],
                look=["A small wheel: Ø24 mm, 5 mm thick, with a groove running round its edge and a Ø2.3 mm hole in the centre.",
                      "Not P12: the plug has a stem, no groove and no hole."],
                where="Calibration only: spins on a 20 mm piece of Ø2 mm rod held in the arms of P14. "
                      "A thread with a known mass runs over it to pull the model sideways.",
                after=["Check it spins freely on a 20 mm piece of the Ø2 mm rod (Ø2.3 mm bore).",
                       "The thread runs in the Ø20 mm groove and leaves it level with the model (Z 120 mm)."],
                pnote="Wants 100 % infill: set it per part in the .3mf (60 % with 4 walls is nearly solid anyway).",
                step="Test T2", one=((0, -1, 0), "seen from the edge (groove)"), see=(-0.62, -1.0, 0.75)),
}
ORDER = ["P03", "P13", "P08", "P04", "P05", "P06", "P07", "P09", "P10", "P11", "P12", "P14", "P15"]
NUM_ORDER = sorted(ORDER)
SHEET = {pid: 36 + i for i, pid in enumerate(NUM_ORDER)}      # 0-based page in the drawing set (sheets 37-49 / 52)
# fit column of the settings table: the CSV text with mm added to every size
FIT = {"P03": "13.5 mm U; screws + washers through the Ø5.5 mm cheek slots; cell end flush with the cradle end",
       "P04": "slip fit on the Ø2 mm rod",
       "P05": "slip fit on the Ø2 mm rod",
       "P06": "Ø6.4 mm bore: check the probe",
       "P07": "press the M3 insert in with an iron",
       "P08": "Ø2.05 mm socket: Ø2 mm sting + CA; Ø5.5 mm slot in the -X cheek only (M4 + standard washer)",
       "P09": "plain plate: hot-glue the GY-521 on",
       "P10": "airtight: 4 walls, 100 % infill, glue bead all round",
       "P11": "CA glue",
       "P12": "Ø11.8 mm stem in a Ø12 mm hole",
       "P13": "M3 heat-set inserts pressed in with an iron",
       "P14": "Ø2 mm press fit for the axle",
       "P15": "Ø2.3 mm bore spins freely on the Ø2 mm rod"}

PLATES = {
    1: dict(file="PLATE_1_PLA_12_parts", pieces="P06 x2, P07 x4, P10, P11 x2, P12, P13, P14",
            settings=[("Material", "PLA"), ("Layer height", "0.2 mm"), ("Walls", "4 (about 1.6 mm a side)"),
                      ("Top / bottom", "6 / 5 layers"), ("Infill", "60 %"), ("Supports", "OFF"),
                      ("Brim", "5 mm (7 mm at most)"), ("Nozzle / bed", "205 °C / 60 °C"),
                      ("Part fan", "100 % from layer 3"), ("Min. layer time", "about 8 s")],
            notes=["Supports OFF: plate 1 has only bridges (the 22 mm P10 roof, the holes in P13 and P14).",
                   "Brim 5 mm: needed on P14 (long bridge, thin 49 mm arms), optional on P13. Over 7 mm closes the 15 mm gaps.",
                   "Min. layer time ~8 s, so the tops of the thin P14 arms cool.",
                   "Same geometry as the old PLATE_1_PETG_12_parts.stl, renamed for PLA."],
            lab={"P14": "left", "P12": "down", "P11@114": "right"}),
    2: dict(file="PLATE_2_PLA_6_parts", pieces="P03, P08, P09, P04, P05, P15",
            settings=[("Material", "PLA"), ("Layer height", "0.16 mm"), ("Walls", "4 (about 1.6 mm a side)"),
                      ("Top / bottom", "7 / 6 layers"), ("Infill", "60 %"),
                      ("Supports", "tree, from the build plate only"), ("Brim", "5 mm (7 mm at most)"),
                      ("Nozzle / bed", "205 °C / 60 °C"), ("Part fan", "100 % from layer 3")],
            notes=["Tree supports are only for the P05 sphere. Nothing else on plate 2 needs support.",
                   "They can grow into the Ø2.2 mm sockets of P04 / P05 (open to the bed). Add a support blocker, "
                   "or clear each socket with a 2.2 mm drill.",
                   "The Ø5.5 mm slots in P03 / P08 bridge and have no path down to the bed.",
                   "0.16 mm layers: a compromise between the models (0.12 mm) and the tall P03 (0.2 mm). "
                   "Per part in the .3mf: P08 / P15 100 %, P04 / P05 20 % infill.",
                   "Plate 2 = the old plate 2 (P04, P05, P15) + plate 3 (P03, P08, P09) on one bed."],
            lab={}),
}
BED = 220.0
V1 = (-0.55, -1.0, 0.9)
V2 = (0.6, 0.9, -0.55)
ORANGE = sc.PRINT
BEDC = (0.84, 0.85, 0.88)


def mesh(pid):
    V, F = sc.part_mesh(pid)
    return np.asarray(V, float), F


def part_obj(pid):
    V, F = mesh(pid)
    return Obj(V.copy(), F, ORANGE, 1.0)


def bbox(pid):
    V, _ = mesh(pid)
    if pid == "P05":                                    # true sphere (the mesh poles are faceted)
        c = (V.min(0) + V.max(0)) / 2
        return c - 6.7705, c + 6.7705
    return V.min(0), V.max(0)


def load_csv():
    with open(PRINT_DIR / "PRINT_SETTINGS.csv", encoding="utf-8") as f:
        rows = {r["part"]: r for r in csv.DictReader(f)}
    assert set(rows) == set(PARTS), "PRINT_SETTINGS.csv parts differ from the guide"
    return rows


CSV = load_csv()


def orient(pid):
    return CSV[pid]["orientation"].replace(", tree support", "").replace("bridge down (U opening up)", "bridge down, U up")


# ------------------------------------------------------------------------------------------------ pictures
def main_view(pid):
    d = PARTS[pid]
    lo, hi = bbox(pid)
    ext = hi - lo
    k = 0.16 * ext.max() + 2
    pts = np.array([lo - [k * 1.6, k * 1.6, 0], hi + [k * 1.6, 0, 0]])
    im, cam = render([part_obj(pid)], view=V1, size=(1100, 820), margin=0.17,
                     fit_pts=np.vstack([mesh(pid)[0], pts]))
    a = Ann(im, cam)
    a.dim((lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), "%g mm" % round(ext[0], 1), off3=(0, -k, 0), size=17)
    a.dim((lo[0], lo[1], lo[2]), (lo[0], hi[1], lo[2]), "%g mm" % round(ext[1], 1), off3=(-k, 0, 0), size=17)
    a.dim((hi[0], lo[1], lo[2]), (hi[0], lo[1], hi[2]), "%g mm" % round(ext[2], 1), off3=(k, 0, 0), size=17)
    for p, t, off in d["feats"]:
        a.label(p, t, off, "print", 16)
    im = si.trim(finish(im), 10)
    im.save(IMG / ("%s_main.png" % pid))


def back_view(pid):
    d = PARTS[pid]
    im, cam = render([part_obj(pid)], view=V2, size=(760, 300), margin=0.06)
    a = Ann(im, cam)
    for p, t, off in d["feats2"]:
        a.label(p, t, (off[0] * 1.6, off[1] * 0.6), "print", 21)
    im = si.trim(finish(im))
    im.save(IMG / ("%s_back.png" % pid))


PX = 12.0          # px per mm for the actual-size outlines


def actual(pid):
    view, _ = PARTS[pid]["one"]
    V, _ = mesh(pid)
    up = (0, 0, 1) if abs(view[2]) < 0.5 else (0, 1, 0)
    r, u, f = make_cam(view, up)
    sx, sy = V @ r, V @ u
    w, h = sx.max() - sx.min(), sy.max() - sy.min()
    pad = 1.0
    size = (int(round((w + 2 * pad) * PX)), int(round((h + 2 * pad) * PX)))
    c = V.min(0) / 2 + V.max(0) / 2
    im, cam = render([part_obj(pid)], view=view, size=size, scale=PX, center=c, up_hint=up, line_px=1.0)
    im = finish(im)
    im.save(IMG / ("%s_1to1.png" % pid))
    (IMG / ("%s_1to1.txt" % pid)).write_text("%.4f %.4f" % ((w + 2 * pad), (h + 2 * pad)))


def xray(im, cam, objs, view, size, fit_pts, alpha=0.75):
    from scipy import ndimage
    im2, cam2 = render(objs, view=view, size=size, fit_pts=fit_pts)
    d1, d2 = cam.extra["depth"], cam2.extra["depth"]
    sil = np.isfinite(d2)
    hid = sil & (d1 < d2 - 0.3)
    A = np.asarray(im).astype(np.float32)
    B = np.asarray(im2).astype(np.float32)
    A[hid, :3] = A[hid, :3] * (1 - alpha) + B[hid, :3] * alpha
    edge = sil & ~ndimage.binary_erosion(sil, iterations=3)
    A[edge, :3] = (150, 60, 0)
    A[edge | hid, 3] = 255
    return Image.fromarray(A.astype(np.uint8), "RGBA")


def placed(pid, origin, u, v):
    V, F = mesh(pid)
    return Obj(sc.to_world(V, origin, u, v), F, ORANGE, 1.0)


def where(pid):
    d = PARTS[pid]
    mine = S.by_part(pid)
    ctx = [n for n in si.EVERYTHING if n not in mine]
    extra = []
    if pid in ("P14", "P15"):                                   # show them in their calibration position, lid off
        ctx = [n for n in ctx if n not in si.LID + S.by_part("P14") + S.by_part("P15") + S.by_part("P04")]
        mine = []
        if pid == "P14":
            extra = [placed("P14", (355, 0, 155), (0, 1, 0), (-1, 0, 0))]
            ctx_extra = [placed("P15", (355, 2.5, 110), (1, 0, 0), (0, 0, 1))]
        else:
            extra = [placed("P15", (355, 2.5, 110), (1, 0, 0), (0, 0, 1))]
            ctx_extra = [placed("P14", (355, 0, 155), (0, 1, 0), (-1, 0, 0))]
        ctx_extra += [S.obj("P04 Model A cube (installed)")]
        for o in ctx_extra:
            o.ghost, o.fit = True, False
    elif pid == "P05":                                         # on the sting instead of the cube
        ctx = [n for n in ctx if n != "P04 Model A cube (installed)"]
        mine = []
        extra = [placed("P05", (319.66, 0, 114), (1, 0, 0), (0, 1, 0))]
        ctx_extra = []
    else:
        ctx_extra = []
    g = si.G(ctx, fit=True) + ctx_extra
    p = si.O(mine) + extra
    for o in p:
        o.color = ORANGE
    view, size = d["see"], (1200, 760)
    fp = np.concatenate([o.V for o in g if o.fit])
    im, cam = render(g + p, view=view, size=size, fit_pts=fp, margin=0.03)
    im = xray(im, cam, p, view, size, fp)
    a = Ann(im, cam)
    for o in p:
        c = (o.V.min(0) + o.V.max(0)) / 2
        a.ring(c, 30, RED, 5)
    im = si.trim(finish(im))
    im.save(IMG / ("%s_where.png" % pid))


def glance():
    """all parts to the same scale, for the overview grid."""
    for pid in ORDER:
        V, _ = mesh(pid)
        im, cam = render([part_obj(pid)], view=V1, size=(560, 420), scale=4.2, center=(V.min(0) + V.max(0)) / 2)
        si.trim(finish(im), 6).save(IMG / ("%s_glance.png" % pid))


# ------------------------------------------------------------------------------------------------ plate pictures
def plate_parts(n):
    """the pieces of a plate STL, each matched to plate_manifest.json by its bounding box."""
    import trimesh
    name = PLATES[n]["file"]
    m = trimesh.load(PLATE_DIR / (name + ".stl"))
    man = [e for e in json.loads((PLATE_DIR / "single_parts" / "plate_manifest.json").read_text(encoding="utf-8"))
           if e["plate"] == name]
    comps = m.split(only_watertight=False)
    assert len(comps) == len(man), (name, len(comps), len(man))
    out, used = [], set()
    for cp in comps:
        lo, hi = cp.bounds
        best = min((np.abs(np.asarray(e["bounds"], float) - cp.bounds).max(), k) for k, e in enumerate(man) if k not in used)
        assert best[0] < 0.05, (name, best)
        used.add(best[1])
        out.append(dict(pid=man[best[1]]["part"], V=np.asarray(cp.vertices, float), F=np.asarray(cp.faces, np.int64),
                        lo=np.asarray(lo, float), hi=np.asarray(hi, float)))
    return out


def plate_top(n):
    parts = plate_parts(n)
    bed = sc.box_obj((0, 0, -2), (BED, BED, 2), BEDC)
    objs = [bed] + [Obj(p["V"], p["F"], ORANGE, 1.0) for p in parts]
    m = 24.0
    im, cam = render(objs, view=(0, 0, 1), up_hint=(0, 1, 0), size=(1300, 1300), margin=0.0,
                     fit_pts=np.array([[-m - 14, -m, 0], [BED + m, BED + m, 0]]))
    a = Ann(im, cam)
    a.dim((0, 0, 0), (BED, 0, 0), "bed 220 mm", off3=(0, -11, 0), size=23)
    a.dim((0, 0, 0), (0, BED, 0), "bed 220 mm", off3=(-19, 0, 0), size=23)
    a.label((0, 0, 0), "X 0, Y 0", (70, -38), "note", 20)
    lo = np.min([p["lo"] for p in parts], 0)
    hi = np.max([p["hi"] for p in parts], 0)
    ymid = (lo[1] + hi[1]) / 2
    for p in parts:
        pid, plo, phi = p["pid"], p["lo"], p["hi"]
        cx, cy = (plo[:2] + phi[:2]) / 2
        rule = PLATES[n]["lab"].get("%s@%d" % (pid, round(cy)), PLATES[n]["lab"].get(pid, "up" if cy > ymid else "down"))
        at, off = {"up": ((cx, phi[1], 0), (0, -62)), "down": ((cx, plo[1], 0), (0, 62)),
                   "left": ((plo[0], cy, 0), (-86, 0)), "right": ((phi[0], cy, 0), (80, 0))}[rule]
        a.label(at, "%s\nh %g mm" % (pid, round(phi[2], 1)), off, "print", 23)
    im = si.trim(finish(im), 8)
    im.save(IMG / ("plate%d_top.png" % n))


def plate_3d(n):
    parts = plate_parts(n)
    lo = np.min([p["lo"] for p in parts], 0)
    hi = np.max([p["hi"] for p in parts], 0)
    pad = 9.0
    bed = sc.box_obj((lo[0] - pad, lo[1] - pad, -2), (hi[0] - lo[0] + 2 * pad, hi[1] - lo[1] + 2 * pad, 2), BEDC)
    objs = [bed] + [Obj(p["V"], p["F"], ORANGE, 1.0) for p in parts]
    im, cam = render(objs, view=(-0.3, -0.62, 1.25), size=(1100, 680), margin=0.03)
    im = si.trim(finish(im), 6)
    im.save(IMG / ("plate%d_3d.png" % n))


def copy_shared():
    """pictures borrowed from the assembly manual renders (copied, so --pdf works on its own)."""
    for src, dst in (("c05.png", "balance_c05.png"), ("hw_insert.png", "hw_insert.png"), ("where_prints.png", "where_prints.png")):
        if (si.OUT / src).exists():
            shutil.copy2(si.OUT / src, IMG / dst)


def render_plates():
    for n in PLATES:
        plate_top(n)
        plate_3d(n)
        print("plate", n, flush=True)


def render_all():
    import time
    for pid in ORDER:
        t = time.time()
        main_view(pid)
        back_view(pid)
        actual(pid)
        where(pid)
        print(pid, "%.1f s" % (time.time() - t), flush=True)
    glance()
    render_plates()
    copy_shared()


# ------------------------------------------------------------------------------------------------ PDF helpers
def shared(name):
    p = IMG / name
    return p if p.exists() else si.OUT / name


def qty_box(c, q):
    c.setFillColor(WHITE)
    c.roundRect(PW - 44 * mm, PH - 20 * mm, 32 * mm, 16 * mm, 5, fill=1, stroke=0)
    c.setFillColor(ORD)
    c.setFont("Black", 22)
    c.drawCentredString(PW - 28 * mm, PH - 15 * mm, "x%d" % q)
    c.setFont("Bold", 7)
    c.drawCentredString(PW - 28 * mm, PH - 18.6 * mm, "pieces to find")


def blocks_h(c, items, w, size):
    h = 0.0
    for it in items:
        k = it[0]
        if k == "h":
            h += 15
        elif k == "b":
            h += len(wrap(c, it[1], "Body", size, w - 9)) * size * 1.3 + 2.5
        elif k == "p":
            h += len(wrap(c, it[1], it[2], size, w)) * size * 1.3 + 4
        elif k == "gap":
            h += it[1]
    return h


def blocks_draw(c, items, x, y, w, size, hcol=ORD):
    """draw headings ("h"), bullets ("b") and paragraphs ("p", text, font, colour) from the top y down."""
    for it in items:
        k = it[0]
        if k == "h":
            c.setFillColor(hcol)
            c.setFont("Black", 10.5)
            c.drawString(x, y - 10, it[1])
            y -= 15
        elif k == "b":
            y = para(c, it[1], x, y - size, w, "Body", size, bullet="-") + size - 2.5
        elif k == "p":
            y = para(c, it[1], x, y - size, w, it[2], size, color=it[3] if len(it) > 3 else INK) + size - 4
        elif k == "gap":
            y -= it[1]
    return y


def card(c, x, y_top, w, title, items, size=9, fill=PALE, hcol=ORD, pad=7):
    """rounded box sized to its content; returns the y under it."""
    h = blocks_h(c, [("h", title)] + items, w - 2 * pad, size) + 2 * pad - 2
    box(c, x, y_top - h, w, h, fill)
    blocks_draw(c, [("h", title)] + items, x + pad, y_top - pad + 2, w - 2 * pad, size, hcol)
    return y_top - h


def grid_table(c, x, y_top, cols, rows, size=8.4, head_size=8.4, lead=1.22, pad=3, thumbs=None, thumb_w=0, min_h=0):
    """table with a navy head; cols = [(title, width)]; optional thumbnail column first. Returns the y under it."""
    widths = [w for _, w in cols]
    tw = sum(widths) + thumb_w
    hh = head_size * 1.5 + 4
    c.setFillColor(NAVY)
    c.rect(x, y_top - hh, tw, hh, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Bold", head_size)
    xx = x + thumb_w
    for (t, w) in cols:
        c.drawString(xx + pad, y_top - head_size - 3, t)
        xx += w
    y = y_top - hh
    for i, r in enumerate(rows):
        cells = [wrap(c, str(t), "Bold" if k == 0 else "Body", size, widths[k] - 2 * pad) for k, t in enumerate(r)]
        h = max(max(len(cl) for cl in cells) * size * lead + 2 * pad + 1, min_h)
        if i % 2 == 1:
            c.setFillColor(Color(0.96, 0.96, 0.97))
            c.rect(x, y - h, tw, h, fill=1, stroke=0)
        if thumbs:
            img(c, thumbs[i], x + 2, y - h + 2, thumb_w - 4, h - 4)
        xx = x + thumb_w
        for k, cl in enumerate(cells):
            c.setFillColor(INK)
            c.setFont("Bold" if k == 0 else "Body", size)
            nl = len(cl)
            yy = y - h / 2 + (nl * size * lead) / 2 - size * 0.95
            for ln in cl:
                c.drawString(xx + pad, yy, ln)
                yy -= size * lead
            xx += widths[k]
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(x, y - h, x + tw, y - h)
        y -= h
    return y


# ------------------------------------------------------------------------------------------------ pages
def page_start(d, pg):
    c = d.page("3D-PRINTED PARTS GUIDE", "ENR206 wind tunnel R3.2  -  13 parts, 18 pieces, all PLA")
    y = d.top()
    para(c, "Everything about the printed parts in one place: print the two plates, sort the pieces, fit them. "
            "All 13 parts are released (4 Nov 2026). Printer: Anycubic Kobra 2 Neo, PLA only.",
         12 * mm, y, PW - 24 * mm, "Body", 10)
    cw, gap = (PW - 24 * mm - 2 * 6 * mm) / 3, 6 * mm
    ct, cb = y - 8 * mm, 63 * mm
    steps = [("1", "PRINT", shared("plate1_3d.png"), "plate 1 on the bed",
              [("Plate 1: 12 pieces, 0.2 mm, no supports", pg["plate1"]),
               ("Plate 2: 6 pieces, 0.16 mm, tree supports", pg["plate2"]),
               ("Settings for each part", pg["settings"]),
               ("PLA, heat-set inserts, after-printing tips", pg["tips"])]),
             ("2", "SORT", shared("where_prints.png"), "where every print goes",
              [("All parts at the same scale + count check", pg["glance"]),
               ("Where every print goes on the tunnel", pg["where"]),
               ("Actual-size outlines (print at 100 %)", pg["actual1"])]),
             ("3", "FIT", IMG / "P10_main.png", "one page per part",
              [("Each part: how to spot it, where it goes, fit tips", pg["P03"]),
               ("Its dimensioned drawing: the page after", pg["P03"] + 1),
               ("Universal load-cell parts P03 / P08", pg["univ"]),
               ("What was checked against the laser parts", pg["checks"])])]
    for i, (num, title, pic, cap, lines) in enumerate(steps):
        x = 12 * mm + i * (cw + gap)
        box(c, x, cb, cw, ct - cb, PALE)
        c.setFillColor(ORC)
        c.circle(x + 11 * mm, ct - 9 * mm, 5.5 * mm, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 16)
        c.drawCentredString(x + 11 * mm, ct - 11.2 * mm, num)
        c.setFillColor(ORD)
        c.setFont("Black", 17)
        c.drawString(x + 20 * mm, ct - 11.5 * mm, title)
        ph = 46 * mm
        img(c, pic, x + 4 * mm, ct - 17 * mm - ph, cw - 8 * mm, ph)
        c.setFillColor(GREY)
        c.setFont("Body", 7.5)
        c.drawCentredString(x + cw / 2, ct - 20.5 * mm - ph, cap)
        yy = ct - 27 * mm - ph
        for t, p in lines:
            c.setFillColor(INK)
            yb = para(c, t, x + 5 * mm, yy, cw - 24 * mm, "Body", 9.2, bullet="-")
            c.setFillColor(NAVY)
            c.setFont("Bold", 9.2)
            c.drawRightString(x + cw - 4 * mm, yy, "page %d" % p)
            yy = yb - 3
        assert yy > cb, "start card %s overflow" % title
    # files
    fy = 56 * mm
    heading(c, "FILES IN 03_3D_Printing", 12 * mm, fy, NAVY, 11)
    left = ["Print_Plates_Kobra_Neo_2/PLATE_1_PLA_12_parts.stl and .3mf: plate 1 (page %d)." % pg["plate1"],
            "Print_Plates_Kobra_Neo_2/PLATE_2_PLA_6_parts.stl and .3mf: plate 2 (page %d)." % pg["plate2"],
            "Each .3mf is the same layout as its STL, with every part a separate object (for per-part settings).",
            "Load, slice, print. Do not rotate or scale: 1:1 in mm, already in print orientation, 15 mm apart."]
    right = ["Released/: one STL + one 3MF per part (P03-P15), 1:1 in mm.",
             "single_parts/P10_BMP280_tap_pod_R3.2_from_spec.stl: the P10 pod in its own part frame.",
             "P10 has no Fusion export yet. Its files are made from the R3.2 spec by 99_Source_Files/tools/make_spec_stls.py: "
             "a 34 x 12 x 28 mm box minus a 28 x 9 x 22 mm cavity minus the Ø4 mm wire hole.",
             "A released STL changed? Re-make the plates: python 99_Source_Files/tools/make_print_plates.py <project root>."]
    w2 = (PW - 24 * mm - 8 * mm) / 2
    yl = fy - 16
    for t in left:
        yl = para(c, t, 12 * mm, yl, w2, "Body", 8.6, bullet="-") - 2.5
    yr = fy - 16
    for t in right:
        yr = para(c, t, 12 * mm + w2 + 8 * mm, yr, w2, "Body", 8.6, bullet="-") - 2.5
    assert min(yl, yr) > 13 * mm, "start page overflow"


def page_glance(d, pg):
    c = d.page("ALL 3D-PRINTED PARTS - at a glance", "13 different parts, 18 pieces in total")
    c.setFillColor(INK)
    c.setFont("Body", 9.5)
    c.drawString(12 * mm, PH - 27 * mm, "Every picture on this page is drawn to the SAME scale, so you can compare sizes. "
                                        "Find the part, then turn to its page. Real colour depends on your filament.")
    cols, rows = 5, 3
    gx, gy, gw, gh = 12 * mm, 14 * mm, PW - 24 * mm, PH - 46 * mm
    cw, ch = gw / cols, gh / rows
    for i, pid in enumerate(ORDER):
        P = PARTS[pid]
        col, row = i % cols, i // cols
        x, y = gx + col * cw, gy + (rows - 1 - row) * ch
        c.setStrokeColor(LINE)
        c.setFillColor(WHITE)
        c.roundRect(x + 2, y + 2, cw - 4, ch - 4, 6, fill=1, stroke=1)
        im = Image.open(IMG / ("%s_glance.png" % pid))
        s = 0.24                                                    # same pt per px for every part
        dw, dh = im.size[0] * s, im.size[1] * s
        f = min(1.0, (cw - 14) / dw, (ch - 46) / dh)
        dw, dh = dw * f, dh * f
        c.drawImage(ImageReader(im), x + (cw - dw) / 2, y + 30 + (ch - 46 - dh) / 2, dw, dh, mask="auto")
        c.setFillColor(ORC)
        c.roundRect(x + 7, y + ch - 22, 34, 15, 4, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 10)
        c.drawCentredString(x + 24, y + ch - 18, pid)
        c.setFillColor(NAVY)
        c.setFont("Black", 11)
        c.drawRightString(x + cw - 9, y + ch - 18, "x%d" % P["qty"])
        c.setFillColor(INK)
        c.setFont("Bold", 8.5)
        c.drawCentredString(x + cw / 2, y + 19, P["name"])
        lo, hi = bbox(pid)
        e = hi - lo
        c.setFont("Body", 7.8)
        c.setFillColor(GREY)
        c.drawCentredString(x + cw / 2, y + 9, "%g x %g x %g mm  -  page %d" % (round(e[0], 1), round(e[1], 1), round(e[2], 1), pg[pid]))
    # legend cell
    x, y = gx + 3 * cw, gy
    c.setFillColor(PALE)
    c.roundRect(x + 2, y + 2, 2 * cw - 4, ch - 4, 6, fill=1, stroke=0)
    yy = para(c, "Count check (tick when found):", x + 12, y + ch - 20, 2 * cw - 24, "Bold", 10)
    for j, pid in enumerate(ORDER):
        cx_, cy_ = x + 12 + (j % 5) * 52, yy - 6 - (j // 5) * 17
        c.setStrokeColor(NAVY)
        c.rect(cx_, cy_ - 2, 9, 9, fill=0, stroke=1)
        c.setFillColor(INK)
        c.setFont("Bold", 8.5)
        c.drawString(cx_ + 13, cy_, "%s x%d" % (pid, PARTS[pid]["qty"]))
    para(c, "Plate 1 (12 pieces, page %d): %s.   Plate 2 (6 pieces, page %d): %s."
         % (pg["plate1"], PLATES[1]["pieces"], pg["plate2"], PLATES[2]["pieces"]), x + 12, y + 52, 2 * cw - 24, "Body", 8.2)
    para(c, "Not printed (do not look for them here): MDF / acrylic parts (M..), bought parts (R..).", x + 12, y + 24, 2 * cw - 24, "Body", 8.2, color=GREY)


def page_plate(d, n, pg):
    P = PLATES[n]
    c = d.page("PRINT PLATE %d - %d pieces" % (n, 12 if n == 1 else 6),
               "%s.stl / .3mf  -  Kobra 2 Neo, PLA" % P["file"])
    top = d.top()
    # left: the plate from the top
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(12 * mm, top - 2, "SEEN FROM THE TOP, AS SAVED IN THE STL  -  label = part and printed height")
    img(c, IMG / ("plate%d_top.png" % n), 8 * mm, 12 * mm, 166 * mm, top - 12 * mm - 6)
    # right column
    rx, rw = 182 * mm, PW - 182 * mm - 12 * mm
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(rx, top - 2, "THE SAME PLATE IN 3D")
    ph = 44 * mm if n == 1 else 34 * mm
    img(c, IMG / ("plate%d_3d.png" % n), rx, top - 6 - ph, rw, ph)
    y = top - 10 - ph
    y = heading(c, "SLICER SETTINGS (whole plate)", rx, y - 8, ORD, 10.5)
    rows = P["settings"]
    y = grid_table(c, rx, y + 4, [("Setting", 30 * mm), ("Value", rw - 30 * mm)], rows, size=8.6, head_size=8.2)
    y = heading(c, "ON THIS PLATE", rx, y - 14, ORD, 10.5)
    y = para(c, P["pieces"] + ".", rx, y + 2, rw, "Bold", 8.8) - 2
    for t in P["notes"]:
        y = para(c, t, rx, y, rw, "Body", 8.6, bullet="-") - 2.5
    assert y > 12 * mm, "plate page %d overflow (%.1f mm)" % (n, y / mm)


def page_settings(d, pg):
    c = d.page("PRINT SETTINGS FOR EACH PART", "from PRINT_SETTINGS.csv (tunnel_spec.json, R3.2)")
    y = d.top()
    y = para(c, "Use these when you print a part on its own (Released/ files) or set per-part values in a plate's .3mf. "
                "The two plate STLs use one setting for all their parts: pages %d-%d." % (pg["plate1"], pg["plate2"]),
             12 * mm, y, PW - 24 * mm, "Body", 9.5)
    y = para(c, "Material: PLA for every part (the team has only PLA, 4 Nov 2026). PRINT_SETTINGS.csv and the "
                "drawings still say PETG for 10 parts: every part works in PLA.", 12 * mm, y - 1, PW - 24 * mm, "Bold", 9.5, color=ORD)
    cols = [("Part", 12 * mm), ("Name", 46 * mm), ("Qty", 9 * mm), ("Plate", 11 * mm), ("Orientation on the bed", 34 * mm),
            ("Layer", 15 * mm), ("Walls", 11 * mm), ("Infill", 13 * mm), ("Supports", 16 * mm), ("Fit check", 75 * mm),
            ("Page", 12 * mm)]
    rows, thumbs = [], []
    for pid in NUM_ORDER:
        r = CSV[pid]
        rows.append([pid, PARTS[pid]["name"], r["qty"], str(PARTS[pid]["plate"]), orient(pid), r["layer_mm"] + " mm", r["walls"],
                     r["infill"], "tree" if r["supports"] == "tree" else "none", FIT[pid], str(pg[pid])])
        thumbs.append(IMG / ("%s_glance.png" % pid))
    y = grid_table(c, 12 * mm, y - 6, cols, rows, size=8.5, thumbs=thumbs, thumb_w=17 * mm, min_h=10.4 * mm)
    assert y > 13 * mm, "settings page overflow"


def page_tips(d, pg):
    c = d.page("PRINTING IN PLA - TIPS", "PLA, heat-set inserts, plate settings, per-part settings")
    top = d.top()
    cw, gap = (PW - 24 * mm - 2 * 6 * mm) / 3, 6 * mm
    xs = [12 * mm + i * (cw + gap) for i in range(3)]
    y0 = card(c, xs[0], top, cw, "PLA INSTEAD OF PETG", [
        ("b", "Every part works in PLA (the team has only PLA, 4 Nov 2026)."),
        ("b", "PLA softens at about 55-60 °C: never leave the tunnel in a hot car or in direct sun."),
        ("b", "Glue prints to acrylic or MDF with CA or epoxy. Acrylic solvent cement does not bond PETG.")])
    y0 = card(c, xs[0], y0 - 5 * mm, cw, "HEAT-SET INSERTS (P07 x4, P13 x2)", [
        ("b", "M3 x 6 mm brass inserts, pressed in with a soldering iron."),
        ("b", "Iron at about 190-200 °C: PLA melts sooner than PETG."),
        ("b", "Press slowly and keep the insert square."),
        ("b", "P13: press gently. Only 2.9 mm of wall is above each insert hole."),
        ("gap", 33 * mm)], fill=PALE_B, hcol=NAVY)
    img(c, shared("hw_insert.png"), xs[0] + 8 * mm, y0 + 4 * mm, cw - 16 * mm, 27 * mm)
    y1 = card(c, xs[1], top, cw, "ONE STL = ONE SETTING", [
        ("b", "A merged STL gets one set of settings, so the plate settings suit every part on it."),
        ("b", "4 walls (about 1.6 mm a side) fill the 3 mm walls of the P10 pod solid, so it stays airtight."),
        ("b", "60 % infill is the most any part asks for, except P08 / P15 (100 %). With 4 walls those are nearly solid anyway."),
        ("b", "Plate 2 at 0.16 mm: a compromise between the models (0.12 mm) and the 67 mm tall P03 (0.2 mm).")])
    card(c, xs[1], y1 - 5 * mm, cw, "PER-PART SETTINGS", [
        ("b", "Open the .3mf of the same name instead: every part is a separate object there."),
        ("b", "Set P08 and P15 to 100 % infill, P04 and P05 to 20 %."),
        ("b", "Or split the STL: 'Split to objects' in Anycubic Slicer Next / Orca, 'Split' in PrusaSlicer."),
        ("b", "Per-part values for every part: page %d." % pg["settings"])], fill=PALE_B, hcol=NAVY)
    y2 = card(c, xs[2], top, cw, "BEFORE YOU PRESS PRINT (checked)", [
        ("b", "Every part sits flat on Z 0 in its print orientation. Do not rotate or scale: 1:1 in mm."),
        ("b", "Smallest gap between parts: 15 mm. Tallest part: 67 mm (P03); the printer takes 250 mm."),
        ("b", "Kobra 2 Neo bed: 220 x 220 mm (some shops list 250 x 220 mm). Both plates fit either way round."),
        ("b", "Brim 7 mm or less, so the 15 mm gaps stay open."),
        ("b", "Supports: plate 1 none (bridges only), plate 2 tree supports for the P05 sphere."),
        ("b", "Plate 1 minimum layer time about 8 s, for the thin P14 arms.")])
    # after printing: every fit tip, with the page it is on
    y = min(y0, y2) - 7 * mm
    y = heading(c, "AFTER PRINTING - count the pieces (page %d), then these fit tips. Each is on its part's page." % pg["glance"],
                12 * mm, y, ORD, 10.5)
    tips = [("P04 P05", "Clear the Ø2.2 mm socket with a 2.2 mm drill if supports grew in. Fit the models with the lid off."),
            ("P06", "A Ø6 mm drill shank through collar and lid hole centres it while the glue sets."),
            ("P07 P13", "Heat-set inserts at 190-200 °C, slow and square. P13: only 2.9 mm of wall above each hole."),
            ("P10", "Fit the J1 +Y middle bolt BEFORE gluing. Wires 1.66 mm OD or less. Foam tape on the board's back."),
            ("P12", "One turn of tape round the stem (the hole is ~Ø12.1-12.2 mm). Lid under 3.0 mm: sand the stem."),
            ("P14", "Lips tight between the walls: file their outer faces. Calibration hook + mass under ~20 mm tall."),
            ("P03 P08", "Cell ends flush with the cradle ends; tape-shim a loose cell; M4 + Ø9 mm washers (page %d)." % pg["univ"]),
            ("P09", "Hot-glue the GY-521 on, then glue the plate to saddle S5.")]
    half = (len(tips) + 1) // 2
    w2 = (PW - 24 * mm - 8 * mm) / 2
    for i, (pids, t) in enumerate(tips):
        x = 12 * mm + (0 if i < half else w2 + 8 * mm)
        yl = y - 4 - (i if i < half else i - half) * 25
        tw = c.stringWidth(pids, "Black", 8.5) + 8
        c.setFillColor(ORC)
        c.roundRect(x, yl - 3, tw, 12.5, 3, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 8.5)
        c.drawString(x + 4, yl, pids)
        para(c, t, x + 50, yl, w2 - 50 - 40, "Body", 9)
        c.setFillColor(NAVY)
        c.setFont("Bold", 9)
        c.drawRightString(x + w2, yl, "page %d" % pg[pids.split()[0]])
    assert y - 4 - half * 25 > 12 * mm, "tips page overflow"


def page_univ(d, pg):
    c = d.page("UNIVERSAL LOAD-CELL PARTS P03 / P08", "fit any 1 kg bar cell, 80 x 12.7 x 12.7 mm")
    top = d.top()
    c.setFillColor(INK)
    para(c, "The load cell's holes were never measured, so P03 and P08 have slots instead of holes.", 12 * mm, top - 2,
         150 * mm, "Bold", 9.5)
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(12 * mm, top - 18, "HOW THE CELL GOES IN (assembly manual step C5)")
    pic = Image.open(shared("balance_c05.png"))
    if pic.size == (1500, 778):                                 # crop the manual picture to the parts and their labels
        pic = pic.crop((335, 5, 1055, 700))
    img(c, pic, 8 * mm, 58 * mm, 160 * mm, top - 58 * mm - 24)
    # P09 card bottom-left
    card(c, 12 * mm, 54 * mm, 150 * mm, "P09 MPU6050 PLATE (also on plate 2)", [
        ("b", "A plain 26 x 22 x 4 mm plate, no screw holes."),
        ("b", "Hot-glue the GY-521 onto it, then glue the plate to fan saddle S5.")], fill=PALE_B, hcol=NAVY)
    rx, rw = 172 * mm, PW - 172 * mm - 12 * mm
    y = card(c, rx, top, rw, "SLOTS, NOT HOLES", [
        ("b", "A Ø5.5 mm slot along the cell replaces the 2 round holes."),
        ("b", "Any cell hole 4.5-20.5 mm from the cell's end lines up."),
        ("b", "P03 has the slot in both cheeks. P08 only in the -X cheek, so its +X stop face stays solid: screw P08 from -X.")])
    y = warn(c, "Screws: M4 + a standard Ø9 mm washer. On P08 a bigger washer or an M5 head comes within 0.35 mm of the "
                "P13 post top and can carry force past the cell. You must see light between head and post.", rx, y - 4 * mm, rw, 8.8)
    y = card(c, rx, y - 2 * mm, rw, "FITTING THE CELL", [
        ("b", "Push each cell end flush with the outer end of its cradle (P03: cable end; P08: free end, under the sting)."),
        ("b", "The U is 13.5 mm wide (0.4 mm a side). Cell rattles: wrap tape round it. Tight: sand the cheeks inside."),
        ("b", "A drop of CA or hot glue also works.")], fill=PALE_B, hcol=NAVY)
    y = card(c, rx, y - 4 * mm, rw, "UNCHANGED", [
        ("b", "The 4 base holes in M02, the P08 stop faces at ±11.5 mm (P13 and its stop screws work as designed), "
              "the sting socket position and all heights."),
        ("b", "The laser DXFs were re-made and are identical to what you cut (72 / 72 files).")], fill=Color(0.95, 0.95, 0.96), hcol=GREY)
    y = warn(c, "Do not print the old round-hole P03 / P08 versions (kept only in _Archive_old_versions.zip). "
                "Print only the files in this folder.", rx, y - 4 * mm, rw, 8.4)
    assert y > 12 * mm, "universal page overflow"


def page_checks(d, pg):
    c = d.page("WHAT WAS CHECKED (4 Nov 2026)", "against the laser parts as cut from 02_Laser_Cutting/READY_TO_CUT_R3.2/")
    y = d.top()
    rows = [["All 13", "Each part rebuilt from tunnel_spec.json (R3.2), compared with its released STL",
             "Size and bores within 0.005 mm. Plate parts are only rotated and moved, never scaled or mirrored."],
            ["P07", "Lid M15 (4 x Ø3.4 mm holes), side wall M14",
             "Lid holes exactly over the insert holes (0.000 mm off). Blocks touch the M14 outer face, flush with its top."],
            ["P06, P12", "Lid M15: Ø6 mm probe ports, Ø12 mm port",
             "The parts sit on the ports. Collars and cap stay clear of the lid edge and its screws."],
            ["P13", "Base M02 (2 x Ø3.4 mm holes), saddles M20",
             "Holes match (0 mm off). Clears the saddles by 12 mm and P03 by 25 mm. The Ø6 mm hex-key holes in M20 line up "
             "with the insert axis (Z 53.3 mm)."],
            ["P14, P15", "Test section: 70 mm wide inside (= A), wall tops at Z 155 mm",
             "Axle 45 mm below the wall top, so the top of the pulley groove is at Z 120 mm (model height). "
             "Pulley 0.75 mm clear each side; arms 21 mm above the floor."],
            ["P04, P05", "Test section", "About 28 mm clearance all round the model."],
            ["P10", "Wall M08: Ø2 mm tap at X 57 mm, Z 120 mm",
             "Cavity (X 35-63 mm, Z 109-131 mm) covers the tap with 5 mm or more to spare. At least 7 mm glue rim all round. "
             "Clears the J1 flange by 7 mm; no other hole under it. The BMP280 fits inside with 5 mm or more to spare."],
            ["P03, P08", "Base M02, P13 stops, sting", "Universal slots changed nothing else (page %d)." % pg["univ"]]]
    y = para(c, "Every printed part was rebuilt from the R3.2 spec and checked against the laser parts as they were cut. "
                "The few tight or loose spots are covered by the fit tips (page %d and each part's page)." % pg["tips"],
             12 * mm, y, PW - 24 * mm, "Body", 9.8)
    y = grid_table(c, 12 * mm, y - 4, [("Part", 24 * mm), ("Checked against", 82 * mm), ("Result", PW - 24 * mm - 106 * mm)],
                   rows, size=9.8, head_size=9.6, lead=1.3, pad=5)
    assert y > 12 * mm, "checks page overflow"


def page_where(d):
    d.page("WHERE EVERY PRINT GOES", "orange = printed parts; see-through orange = hidden behind other parts")
    img(d.c, shared("where_prints.png"), 12 * mm, 14 * mm, PW - 24 * mm, PH - 40 * mm)


def page_actual(d, pids, title):
    c = d.page(title, "print this page at 100 % (Actual size), NOT 'fit to page'")
    c.setFillColor(INK)
    para(c, "Hold or lay each part on its outline. Check the print scale first: the bar below must measure exactly 50 mm. "
            "Each outline is labelled with how the part is turned.", 12 * mm, PH - 27 * mm, PW - 24 * mm, "Body", 9.5)
    bx, by = PW - 12 * mm - 50 * mm, PH - 37 * mm
    c.setFillColor(INK)
    c.rect(bx, by, 50 * mm, 2.2 * mm, fill=1, stroke=0)
    for t in range(0, 51, 10):
        c.rect(bx + t * mm - 0.3, by - 1.5 * mm, 0.6, 1.5 * mm, fill=1, stroke=0)
    c.setFont("Bold", 8.5)
    c.drawRightString(bx - 3, by, "this bar = 50 mm")
    x0, x1, ytop, ybot = 14 * mm, PW - 14 * mm, PH - 44 * mm, 14 * mm
    x, y, rowh = x0, ytop, 0
    for pid in pids:
        w_mm, h_mm = map(float, (IMG / ("%s_1to1.txt" % pid)).read_text().split())
        w, h = w_mm * mm, h_mm * mm
        boxw = max(w, 34 * mm)
        if x + boxw > x1:
            x, y, rowh = x0, y - rowh - 15 * mm, 0
        c.drawImage(ImageReader(Image.open(IMG / ("%s_1to1.png" % pid))), x + (boxw - w) / 2, y - h, w, h, mask="auto")
        c.setFillColor(ORD)
        c.setFont("Black", 10)
        c.drawCentredString(x + boxw / 2, y - h - 10, "%s  x%d" % (pid, PARTS[pid]["qty"]))
        c.setFillColor(GREY)
        c.setFont("Body", 7.5)
        c.drawCentredString(x + boxw / 2, y - h - 19, PARTS[pid]["one"][1])
        x += boxw + 9 * mm
        rowh = max(rowh, h + 6 * mm)
        assert y - h - 22 > ybot, "actual-size page overflow at " + pid


def page_part(d, pid, pg):
    P = PARTS[pid]
    lo, hi = bbox(pid)
    e = hi - lo
    c = d.page(P["name"], "Size %g x %g x %g mm   |   print plate %d (page %d)   |   look for: %s"
               % (round(e[0], 1), round(e[1], 1), round(e[2], 1), P["plate"], pg["plate%d" % P["plate"]], P["colour"]),
               band=ORC, big=pid)
    qty_box(c, P["qty"])
    # left column: main picture + other side
    top = PH - 28 * mm
    img(c, IMG / ("%s_main.png" % pid), 8 * mm, 58 * mm, 150 * mm, top - 58 * mm)
    c.setStrokeColor(LINE)
    c.line(12 * mm, 56 * mm, 154 * mm, 56 * mm)
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(12 * mm, 51 * mm, "OTHER SIDE")
    c.setFont("Body", 8)
    c.setFillColor(GREY)
    c.drawString(12 * mm, 47 * mm, "the same part turned over")
    img(c, IMG / ("%s_back.png" % pid), 50 * mm, 13 * mm, 104 * mm, 41 * mm)
    # right column
    rx, rw = 162 * mm, PW - 162 * mm - 12 * mm
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(rx, top - 4, "WHERE IT GOES ON THE TUNNEL (red ring)")
    r = CSV[pid]
    alone = "%s, %s mm layers, %s walls, %s infill, %s." % (orient(pid), r["layer_mm"], r["walls"], r["infill"],
                                                             "tree supports" if r["supports"] == "tree" else "no supports")
    sub = {"univ": pg["univ"]}
    look = [("h", "HOW TO RECOGNISE IT")] + [("b", t) for t in P["look"]] + \
           [("h", "WHERE IT GOES"), ("p", P["where"], "Body"),
            ("p", ("Used in test %s of the Test and Calibration Manual. Drawing: next page." if P["step"].startswith("Test")
                   else "Fitted in assembly manual step %s. Drawing: next page.") % P["step"].split()[-1], "Bold", NAVY)]
    prt = [("h", "PRINT IT"),
           ("p", "Plate %d, with the plate's settings (page %d). Alone or per part: %s"
            % (P["plate"], pg["plate%d" % P["plate"]], alone), "Body")]
    if P.get("pnote"):
        prt.append(("p", P["pnote"], "Body"))
    prt += [("h", "AFTER PRINTING")] + [("b", t.format(**sub)) for t in P["after"]]
    pad, gap, ybot = 2.6 * mm, 3 * mm, 13 * mm
    w_in = rw + 2 * mm - 2 * pad
    # biggest text that fits; the tunnel picture shrinks a little before the text goes below 8.7 pt
    tries = [(45, s) for s in (9.3, 9.0, 8.7)] + [(38, s) for s in (9.0, 8.7)] + [(34, s) for s in (8.7, 8.4, 8.1, 7.8)]
    for wh, size in tries:
        y0 = top - (wh + 10) * mm
        h1, h2 = blocks_h(c, look, w_in, size), blocks_h(c, prt, w_in, size)
        if h1 + h2 + 4 * pad + gap <= y0 - ybot:
            break
    else:
        raise AssertionError("part page %s overflow" % pid)
    TEXT_SIZE[pid] = (wh, size)
    img(c, IMG / ("%s_where.png" % pid), rx, top - (wh + 6) * mm, rw, wh * mm)
    hb2 = h2 + 2 * pad
    box(c, rx - 3 * mm, ybot, rw + 5 * mm, hb2, PALE_B)
    box(c, rx - 3 * mm, ybot + hb2 + gap, rw + 5 * mm, y0 - ybot - hb2 - gap, PALE)
    blocks_draw(c, look, rx - 3 * mm + pad + 1 * mm, y0 - pad + 2, w_in, size)
    blocks_draw(c, prt, rx - 3 * mm + pad + 1 * mm, ybot + hb2 - pad + 2, w_in, size, NAVY)


DWG = []          # (page number, sheet index, (x0, y0, x1, y1) in reportlab points)
TEXT_SIZE = {}    # pid -> font size the right-hand column needed


def sheet_info():
    src = pymupdf.open(DWG_PDF)
    info = {}
    for pid, k in SHEET.items():
        t = src[k].get_text()
        assert "PART / DWG\n%s\n" % pid in t, "drawing sheet %d is not %s" % (k + 1, pid)
        mat = t.split("MATERIAL\n")[1].split("\n")[0].strip()
        info[pid] = dict(sheet=k + 1, total=len(src), material=mat)
    return info


def page_dwg(d, pid, pg, info):
    P = PARTS[pid]
    c = d.page("", "", band=WHITE, bookmark="%s  drawing" % pid)
    h = 11 * mm
    c.setFillColor(ORC)
    c.rect(0, PH - h, PW, h, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Black", 18)
    c.drawString(12 * mm, PH - 8.2 * mm, pid)
    x = 12 * mm + c.stringWidth(pid, "Black", 18) + 5 * mm
    c.setFont("Black", 12.5)
    c.drawString(x, PH - 7.6 * mm, "%s - dimensioned drawing" % P["name"])
    i = info[pid]
    right = "all dimensions in mm  |  sheet %d / %d of the R3.2 drawings" % (i["sheet"], i["total"])
    c.setFont("Bold", 8.5)
    c.drawRightString(PW - 12 * mm, PH - 5.2 * mm, right)
    if i["material"] != "PLA":
        c.drawRightString(PW - 12 * mm, PH - 9.0 * mm, "the sheet says %s: print it in PLA (page %d)" % (i["material"], pg["settings"]))
    DWG.append((d.n, SHEET[pid], (8 * mm, 10 * mm, PW - 8 * mm, PH - h - 1.5 * mm)))


def plan():
    keys = ["start", "glance", "plate1", "plate2", "settings", "tips", "univ", "checks", "where", "actual1", "actual2"]
    for pid in ORDER:
        keys += [pid, pid + "_dwg"]
    return {k: i + 1 for i, k in enumerate(keys)}


def build_pdf():
    pg = plan()
    info = sheet_info()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_name(OUT.stem + "_tmp.pdf")
    DWG.clear()
    d = Doc(tmp, "ENR206 R3.2 - 3D-printed parts guide",
            short="3D-printed parts guide - pictures rendered from tunnel_spec.json (same geometry as the Released STLs)")
    page_start(d, pg)
    page_glance(d, pg)
    page_plate(d, 1, pg)
    page_plate(d, 2, pg)
    page_settings(d, pg)
    page_tips(d, pg)
    page_univ(d, pg)
    page_checks(d, pg)
    page_where(d)
    page_actual(d, ["P03", "P13", "P08", "P10", "P14"], "ACTUAL-SIZE OUTLINES (1:1) - the big parts")
    page_actual(d, ["P07", "P09", "P06", "P12", "P15", "P11", "P04", "P05"], "ACTUAL-SIZE OUTLINES (1:1) - the small parts")
    for pid in ORDER:
        assert d.n + 1 == pg[pid], (pid, d.n)
        page_part(d, pid, pg)
        page_dwg(d, pid, pg, info)
    d.save()
    assert d.n == len(pg), (d.n, len(pg))
    # drawings in as vector
    src = pymupdf.open(DWG_PDF)
    doc = pymupdf.open(tmp)
    for n, k, (x0, y0, x1, y1) in DWG:
        doc[n - 1].show_pdf_page(pymupdf.Rect(x0, PH - y1, x1, PH - y0), src, k, clip=DWG_FRAME)
    doc.save(OUT, garbage=3, deflate=True)
    doc.close()
    tmp.unlink()
    print("part pages (picture mm, text pt):", " ".join("%s %d/%.1f" % (k, *v) for k, v in TEXT_SIZE.items()))
    print("wrote", OUT, d.n, "pages")


if __name__ == "__main__":
    if "--plates" in sys.argv:
        render_plates()
        copy_shared()
    elif "--pdf" not in sys.argv:
        render_all()
    if not (IMG / "balance_c05.png").exists():
        copy_shared()
    build_pdf()
