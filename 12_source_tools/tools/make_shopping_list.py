"""Shopping / make list for R3.2 (design frozen to the 31 Oct 2026 order).

R3.2 (3 Nov 2026): runs without the Fusion build files (the drawing parts list EXTRA is imported from
drawings/simple_asm.py, which now draws from tunnel_spec.json). The order is placed: this script only READS
tools/order/order_31oct.csv and never rewrites the order PDF. Wiring inputs: Wiring/cross_reference.csv and
Wiring/wire_list.csv when the wiring guide has been regenerated, otherwise the packaged copies in 04_Electronics/;
R3.2 rows that those R3.1 files do not have yet (U10 and its leads / links, from design/electrical_connections.csv
and R3.2_CHANGE_REQUEST.md) are added and named in the output.

Bought / owned / lab lines come from ONE source: tools/order/order_31oct.csv (also used for the order PDF).
Design needs come from design/tunnel_spec.json (+ design/paper_design.json straw count), the drawing parts list EXTRA
(fasteners, consumables), Wiring/cross_reference.csv (electronics refs) and Wiring/wire_list.csv (jumper count).
Make-items come from the spec / laser summary.  An order check compares every design need with what was bought and
marks any shortfall (SHORT), HOLD items that are not fitted in this build (HOLD), optional-only gaps (WARN), design rows
the order does not cover (NOT IN ORDER) and inputs that still describe a superseded part (WARN).
Matching uses the item text with its (...) remarks removed, so "fuse holder (on the 5x7 cm perfboard)" is not a perfboard.
Output: Shopping_List/Shopping_List.csv + .md, and Shopping_List/ENR206_Final_Order_31Oct.pdf (tools/order/make_order_pdf.py)."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "drawings"))
sys.path.insert(0, str(ROOT / "tools" / "order"))
from simple_asm import EXTRA  # noqa: E402  (fasteners + consumables, same list as the drawing parts list)
from make_order_pdf import load_order, money, qty_txt  # noqa: E402  (the 31 Oct order = single source of ordered lines)

SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
LAS = json.loads((ROOT / "Laser_Cutting" / "laser_summary.json").read_text(encoding="utf-8"))
PD_FILE = ROOT / "design" / "paper_design.json"
PD = json.loads(PD_FILE.read_text(encoding="utf-8")) if PD_FILE.exists() else {}
PKG = ROOT.parent
OUT = ROOT / "Shopping_List"
OUT.mkdir(exist_ok=True)
ORDERED = ("BOUGHT 31-Oct", "TO ORDER")        # lines in the 31-Oct order (placed)
Q = SPEC["qty"]
P = SPEC["parts"]
ORDER = load_order()
LINES = [o for o in ORDER if o["status"] != "DROPPED"]
DROPPED = [o for o in ORDER if o["status"] == "DROPPED"]
OWNEDISH = ("OWNED", "LAB", "OWNED / BORROW")
FIT = ("OK", "REVIEW", "REFERENCE", "")       # fitted in this build; HOLD = designed but not fitted yet; the rest (DNP / OPTIONAL) optional
MDF_ONLY = re.compile(r"MDF (build )?only", re.I)
THREAD = r"\bM(\d(?:\.\d)?)(?![\d.])"            # M3, M4, M2.5 - not part ids such as M05 / M28

rows = []   # section, item, qty, status, note


def add(sec, item, qty, status, note=""):
    rows.append([sec, item, qty, status, note])


# ---------------------------------------------------------------- design rows (what the design uses)
def first_num(v):
    m = re.search(r"\d+(?:\.\d+)?", str(v))
    return float(m.group()) if m else 1.0


def core(text):
    """Item text without its (...) remarks - what the row IS, not what it sits on or next to."""
    return re.sub(r"\s+([,;])", r"\1", re.sub(r"\s+", " ", re.sub(r"\([^()]*\)", " ", text))).strip()


DESIGN = {"xref": [], "extra": [], "spec": [], "wires": []}
XREF = ROOT / "Wiring" / "cross_reference.csv"
if not XREF.exists():                       # wiring guide not regenerated on this PC: use the packaged copy
    XREF = PKG / "04_Electronics" / "parts_cross_reference.csv"
XREF_SRC = XREF.relative_to(PKG).as_posix()
with open(XREF, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        DESIGN["xref"].append({"src": XREF_SRC, "id": r["ref"] if r["ref"] != "-" else r["bom_item"].split(" (")[0],
                               "text": r["bom_item"], "qty": 1, "status": r["status"]})
# R3.2 parts in the connection list that the cross reference does not have yet (U10 = BMP280 #2)
ADDED = []
_have = {d["id"] for d in DESIGN["xref"]}
with open(ROOT / "design" / "electrical_connections.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["ref"] not in _have:
            _have.add(r["ref"])
            DESIGN["xref"].append({"src": "design/electrical_connections.csv", "id": r["ref"], "text": "%s, %s" % (r["part"], r["value_or_model"]),
                                   "qty": 1, "status": r["status"]})
            ADDED.append(r["ref"])
for r in EXTRA:
    DESIGN["extra"].append({"src": "drawings/simple_asm.py EXTRA", "id": r[0], "text": r[1], "qty": r[2], "status": r[6] if len(r) > 6 else "OK"})
CONSUMABLES = [("Double-sided foam tape", 1, "BMP280 U5 inside the P10 pod, U10 + HX711 in the balance box, small modules on the base"),
               ("CA (super) glue", 1, "printed parts, P11 brackets"),
               ("Hot-glue gun + sticks", 1, "tacking the ducts into the saddle cradles"),
               ("Masking tape (straw bundle) + Blu-Tack (sealing the probe ports and the balance-box cable hole)", 1, "")]
for item, q, note in CONSUMABLES:
    DESIGN["extra"].append({"src": "make_shopping_list.py consumables", "id": "-", "text": item, "qty": q, "status": "OK", "use": note})
for pid, p in sorted(P.items()):
    if p["kind"] == "solid" and not p.get("process", "").startswith("FDM"):
        DESIGN["spec"].append({"src": "design/tunnel_spec.json", "id": pid, "text": "%s %s" % (p["name"], p.get("material", "")),
                               "qty": Q.get(pid, 1), "status": p["status"]})
WL = ROOT / "Wiring" / "wire_list.csv"
if not WL.exists():
    WL = PKG / "04_Electronics" / "wire_list.csv"
WL_SRC = WL.relative_to(PKG).as_posix()
if WL.exists():
    with open(WL, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            DESIGN["wires"].append({"src": "Wiring/wire_list.csv", "id": r["wire"], "text": r["kind"], "stock": r.get("stock", ""),
                                    "qty": r.get("qty") or 1, "status": r["status"]})
# R3.2 U10 wiring (R3.2_CHANGE_REQUEST.md / build guide 5.x) if the wire list predates it
R32_WIRES = [("W89", "lead"), ("W90", "lead"), ("W91", "lead"), ("W92", "lead"),      # U10 VCC / GND / SCL / SDA, M-F 30 cm
             ("W93", "link"), ("W94", "link"),                                         # CSB->VCC, SDO->VCC on the module
             ("W95", "jumper")]                                                        # breadboard SCL link a26->a28 (= L2)
_wids = {d["id"] for d in DESIGN["wires"]}
WIRES_ADDED = [] if "W89" in _wids else [w for w, k in R32_WIRES]     # only when the wire list predates U10 entirely
for w, k in R32_WIRES:
    if w in WIRES_ADDED:
        DESIGN["wires"].append({"src": "Wiring/wire_list.csv", "id": w, "text": k, "qty": 1, "status": "OK"})


def fits(d):
    return d["status"] in FIT


def held(d):
    return d["status"] == "HOLD"


def amount(d, unit):
    """Quantity of one design row in the order line's unit (read from the full text)."""
    t = d["text"]
    if unit == "pins":
        m = re.search(r"(\d+)\s*-?\s*pin", t) or re.search(r"(\d+)\s*x\s*(\d+)", t)
        return (int(m.group(1)) * (int(m.group(2)) if m.lastindex == 2 else 1)) if m else 1
    if unit == "m2":
        dims = re.findall(r"(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)", t)
        a, b = (float(x) for x in dims[-1]) if dims else (0.0, 0.0)
        return first_num(d["qty"]) * a * b / 1e6
    return first_num(d["qty"])


def wire_stock(line):
    """wire-list stock name that an order line supplies (M-F / M-M jumpers, U-kit links), or '' if it is not one of those."""
    return next((s for s in ("M-F", "M-M", "U-kit") if s in line["item"]), "")


def matches(line, pool):
    cov = line["covers"]
    if cov.startswith("wires:"):
        kinds, stock = set(cov[6:].split(",")), wire_stock(line)
        if stock:                                        # a jumper / link pack covers exactly the wires the wire list cuts from it
            return [d for d in DESIGN["wires"] if d.get("stock", "").startswith(stock)]
        return [d for d in DESIGN["wires"] if d["text"] in kinds]
    rx = re.compile(cov, re.I)
    return [d for d in pool if rx.search(core(d["text"]))]


# rows that belong to a dropped line are not needs of any other line
for o in DROPPED:
    if o["covers"]:
        for src in ("xref", "extra", "spec"):
            for d in matches(o, DESIGN[src]):
                d["dropped"] = o["id"]

USE = {}        # order id -> {"fit": [...], "hold": [...], "opt": [...]}
for o in LINES:
    found = []
    if o["covers"].startswith("wires:"):
        found = matches(o, None)
    elif o["covers"]:
        for src in ("xref", "extra", "spec"):           # coverage: a design row is covered if any line matches it
            for d in matches(o, DESIGN[src]):
                d.setdefault("covered_by", []).append(o["id"])
        for src in ("xref", "extra", "spec"):           # need: first source that has the item wins (spec repeats the wiring refs)
            found = [d for d in matches(o, DESIGN[src]) if "dropped" not in d]
            if found:
                break
    USE[o["id"]] = {"fit": [d for d in found if fits(d)], "hold": [d for d in found if held(d)],
                    "opt": [d for d in found if not fits(d) and not held(d)]}


def all_use(o):
    u = USE[o["id"]]
    return u["fit"] + u["hold"] + u["opt"]


def refs(ds, unit="pcs"):
    if ds and ds[0]["src"] == "Wiring/wire_list.csv":
        nf, nh = sum(amount(d, "wires") for d in ds if fits(d)), sum(amount(d, "wires") for d in ds if held(d))
        return "%d fitted + %d HOLD + %d optional %s in %s%s" % (nf, nh, sum(amount(d, "wires") for d in ds) - nf - nh, "/".join(sorted({d["text"] for d in ds})), WL_SRC,
                                                            " + R3.2 U10 wiring %s" % "/".join(d["id"] for d in ds if d["id"] in WIRES_ADDED)
                                                            if any(d["id"] in WIRES_ADDED for d in ds) else "")
    out = []
    for d in ds:
        s = d["id"]
        q = amount(d, unit)
        if unit != "straws" and (q != 1 or unit not in ("pcs", "")):
            s += " x%s" % ("%g" % round(q, 3))
        if d["status"] not in ("OK", "REVIEW", "REFERENCE", ""):
            s += " " + d["status"]
        out.append(s)
    return ", ".join(out)


def fastener_counts(ds):
    """Screws by size, nuts and washers by thread, summed over the parts-list rows (heat-set inserts excluded)."""
    c = {}
    for d in ds:
        t, n = core(d["text"]), first_num(d["qty"])
        sizes = re.findall(THREAD, t)
        size = "M" + sizes[0] if sizes else "M?"
        for mm in re.finditer(THREAD + r" x (\d+)\b(?!\s*heat-set)", t):
            k = "M%s x %s screw" % mm.groups()
            c[k] = c.get(k, 0) + n
        if re.search(r"\bnuts?\b", t):
            k_ = re.search(r"(\d+)\s+(?:M\d\s+)?nuts", t)
            c[size + " nut"] = c.get(size + " nut", 0) + n * (int(k_.group(1)) if k_ else 1)
        w = re.search(r"(\d+)\s+washers", t)
        k = size + (" rubber washer" if "rubber washer" in t else " washer")
        if w or re.search(r"\bwasher\b", t):
            c[k] = c.get(k, 0) + n * (int(w.group(1)) if w else 1)
    order = lambda k: (0 if k.endswith("screw") else 1 if k.endswith("nut") else 2, k)     # noqa: E731
    return "; ".join("%s: %g" % (k, c[k]) for k in sorted(c, key=order))


def need_list(o_or_ds, unit="pcs"):
    """Wiring refs stay short (R2, R3 ...); parts-list / spec rows also say what they are; owned fasteners are summed by size."""
    if isinstance(o_or_ds, dict):
        o, ds = o_or_ds, all_use(o_or_ds)
        if re.search(r"\bM\d", o["item"]) and ds and ds[0]["src"].startswith("drawings"):
            return "%s (%s)" % (fastener_counts(ds), ", ".join(d["id"] for d in ds))
    else:
        ds = o_or_ds
    if not ds or ds[0]["src"] in (XREF_SRC, "design/electrical_connections.csv", "Wiring/wire_list.csv"):
        return refs(ds, unit)
    return "; ".join("%s%s x %s" % (d["id"] + " " if d["id"] != "-" else "", d["qty"], core(d["text"])) for d in ds)


def price_txt(o):
    if o["status"] not in ORDERED:
        return ""
    return "%s, %s" % (o["vendor"], "Rs %s (listing 31-Oct)" % money(o["line_total_inr"]) if o["unit_price_inr"] is not None else "price: fill from invoice")


def line_note(o):
    parts = [price_txt(o)]
    if all_use(o):
        parts.append("for " + (need_list(o) if o["status"] in OWNEDISH else refs(all_use(o), o["provides_unit"] or "pcs")))
    parts.append(o["note"])
    return " - ".join(p for p in parts if p)


# ---------------------------------------------------------------- 1 sheet stock (lab)
lab = next(o for o in LINES if o["id"] == "L01")
a, m, wdw = LAS["Acrylic_3mm"], LAS["MDF_3mm"], LAS["MDF_3mm/acrylic_windows"]
add("1 Sheet stock (pick ONE build)", "3 mm clear cast acrylic, A3 420 x 297 - acrylic build", a["sheets"] + 1, lab["status"],
    "%d nests + 1 spare / kerf coupon - %s" % (a["sheets"], lab["item"]))
add("1 Sheet stock (pick ONE build)", "3 mm MDF, A3 420 x 297 - MDF build", m["sheets"] + 1, lab["status"] + " (alt.)",
    "%d nests + 1 spare; plus the acrylic windows below" % m["sheets"])
add("1 Sheet stock (pick ONE build)", "3 mm clear acrylic, A3 - test section for the MDF build", wdw["sheets"], lab["status"] + " (alt.)",
    "the whole test section: floor M13, both side walls M14, lid M15")

# ---------------------------------------------------------------- 2 / 3 / 4 / 4b: the order lines themselves
for o in LINES:
    if o["id"] == "L01":
        continue
    add(o["list_section"], o["item"], "-" if o["unit"] == "stock" else qty_txt(o), o["status"], line_note(o))

# design rows that no order line covers (never silently dropped); MDF-only items are listed but not a shortfall of the acrylic build
UNCOVERED = []
for src, sec in (("xref", "4 Electronics"), ("extra", "3 Fasteners + consumables"), ("spec", "2 Mechanical parts")):
    for d in DESIGN[src]:
        if "covered_by" not in d and "dropped" not in d:
            UNCOVERED.append(d)
            mdf = bool(MDF_ONLY.search(d["text"]))
            add(sec, "%s %s" % (d["id"] if d["id"] != "-" else "", d["text"]), d["qty"], "MDF build only" if mdf else "NOT IN ORDER",
                "not needed for the acrylic build; not in the 31-Oct order" if mdf else "not in the 31-Oct order (%s)" % d["src"])

# ---------------------------------------------------------------- 5 / 6 / 7 make + borrow
for pid, p in sorted(P.items()):
    if p["kind"] == "solid" and p.get("process", "").startswith("FDM"):
        rel = PKG / "03_3D_Printing" / "Released"
        note = p["material"]
        if p["status"] != "HOLD" and rel.exists() and not list(rel.glob("%s_*" % pid)):
            note += "; STL / 3MF from the Fusion rebuild - not in 03_3D_Printing/Released yet (drawing sheet in 03_Drawings)"
        add("5 3D prints (make)", "%s %s" % (pid, p["name"]), Q.get(pid, 1), "HOLD - wait" if p["status"] == "HOLD" else "PRINT", note)
add("6 Laser parts (make)", "Acrylic build: %d parts, %d pieces, %.2f m2, %.1f m of cut" % (a["parts"], a["pieces"], a["area_m2"], a["cut_m"]), 1, "CUT",
    "02_Laser_Cutting/Acrylic_3mm")
add("6 Laser parts (make)", "MDF build: %d parts, %d pieces + %d acrylic windows" % (m["parts"], m["pieces"], wdw["pieces"]), 1, "CUT (alt.)",
    "02_Laser_Cutting/MDF_3mm - give the shop ENR206_R3.2_LASER_READY_TO_CUT.zip")
for item, note in [("Digital multimeter", "buck to 5.00 V, adapter polarity, INA219 check, continuity, 2N2222A pinout"),
                   ("Calibration masses 0.1-5 g (or coins weighed on a 0.01 g scale) + thread + low-friction pulley", "force calibration"),
                   ("Calipers", "kerf coupon, straw wall"),
                   ("Soldering iron + solder", "perfboard (12 V side), headers"),
                   ("Laser cutter (CO2, bed at least 400 x 300) and FDM printer access", "Tinkering Lab - confirm the bed size")]:
    add("7 Tools to borrow", item, 1, "BORROW", note)
for o in DROPPED:                       # the R3.2 budget cuts, so nobody re-buys them
    if o["note"].startswith("Budget (R3.2)"):
        add("7b Dropped from the order (R3.2 budget)", o["item"], 0, "DROPPED", o["note"])

# ---------------------------------------------------------------- 8 order check: design need vs bought
CHECK = []      # item, need/bought, status, note


def chk(item, qty, status, note):
    CHECK.append((item, qty, status, note))
    add("8 Order check", item, qty, status, note)


def fmt(x):
    return "%g" % round(x, 3)


pools = {}
for o in LINES:
    if o["covers"]:
        pools.setdefault((o["covers"], o["provides_unit"], wire_stock(o) if o["covers"].startswith("wires:") else ""), []).append(o)
for (cov, unit, _stock), group in pools.items():
    name = " + ".join(o["item"] for o in group)
    use = USE[group[0]["id"]]
    fit, hold, opt = use["fit"], use["hold"], use["opt"]
    have = [o["provides"] for o in group]
    if unit == "straws":
        hc = PD.get("honeycomb", {})
        n_fit = float(hc["straws_needed"]) if "straws_needed" in hc else sum(amount(d, unit) for d in fit)
        src_note = "design/paper_design.json honeycomb: %s cells, %s per straw" % (hc.get("cells_square_packing", "?"), hc.get("pieces_per_straw", "?")) \
            if "straws_needed" in hc else "from the design rows"
        n_hold = n_opt = 0.0
    else:
        n_fit, n_hold, n_opt = (sum(amount(d, unit) for d in ds) for ds in (fit, hold, opt))
        src_note = refs(fit + hold + opt, unit)
    if not (fit or hold or opt) and unit != "straws":
        chk(name, "-", "n/a", "no design row matches this line (nothing to compare)")
        continue
    if any(o["status"] in OWNEDISH for o in group) or None in have:
        chk(name, "need %s" % fmt(n_fit + n_hold + n_opt), group[0]["status"], "count your stock against: " + need_list(group[0], unit))
        continue
    bought = sum(have)
    u = "" if unit in ("pcs", "") else " " + unit
    q = "need %s / ordered %s%s" % (fmt(n_fit), fmt(bought), u)
    if n_hold:
        q = "need %s + %s HOLD / ordered %s%s" % (fmt(n_fit), fmt(n_hold), fmt(bought), u)
    if n_fit > bought:
        chk(name, q, "SHORT", "short by %s%s - %s" % (fmt(n_fit - bought), u, src_note))
    elif n_fit + n_hold > bought:
        chk(name, q, "HOLD", "fitted parts covered; %s is HOLD, not fitted in this build - a further %s%s is needed only if it is built - %s"
            % (", ".join("%s %s" % (d["id"], d["text"].split(",")[0]) for d in hold), fmt(n_fit + n_hold - bought), u, src_note))
    elif n_fit + n_hold + n_opt > bought:
        chk(name, q, "WARN", "fitted + HOLD parts covered; fitting every DNP / optional part as well would need %s (short %s) - %s"
            % (fmt(n_fit + n_hold + n_opt), fmt(n_fit + n_hold + n_opt - bought), src_note))
    else:
        chk(name, q, "OK", src_note)
for o in LINES:
    if not o["covers"] and o["status"] in ORDERED:
        chk(o["item"], "ordered %s" % qty_txt(o), "n/a", "no design quantity to compare (12 V leads cut to length)")
# owned fastener stock: sizes the parts list mentions that the owned set does not have
for o in LINES:
    sizes = set(re.findall(THREAD, o["item"])) if o["status"] in OWNEDISH else set()
    if not sizes:
        continue
    for d in all_use(o):
        extra_sizes = sorted(set(re.findall(THREAD, d["text"])) - sizes)
        if extra_sizes:
            chk("%s: %s %s" % (o["item"], d["src"], d["id"]), "need %s" % d["qty"], "WARN",
                "%s mentions %s, which is not in the owned set (%s): if that thread is the one used, %s x %s screws are not covered by the order"
                % (d["id"], "/".join("M" + s for s in extra_sizes), "/".join("M" + s for s in sorted(sizes)), d["qty"],
                   "/".join("M" + s for s in extra_sizes)))
# dropped items the design still uses
for o in DROPPED:
    for src in ("xref", "extra", "spec"):
        for d in DESIGN[src]:
            if d.get("dropped") == o["id"]:
                chk("%s (%s)" % (d["id"], d["src"]), "need %s" % d["qty"], "SHORT" if fits(d) else "DROPPED",
                    "dropped from the order (%s)%s" % (o["id"], "" if not fits(d) else " but the design still fits it"))
for d in UNCOVERED:
    if MDF_ONLY.search(d["text"]):
        chk("%s (%s)" % (d["id"], d["src"]), "need %s" % d["qty"], "MDF build only", "%s - not needed for the acrylic build" % core(d["text"]))
    else:
        chk("%s (%s)" % (d["id"], d["src"]), "need %s" % d["qty"], "NOT IN ORDER" if fits(d) else "WARN",
            "%s - not covered by any line of the 31-Oct order" % d["text"])
# inputs that still describe a superseded part (the old wording is not repeated here)
for o in LINES:
    if not o["stale"] or not o["covers"] or o["covers"].startswith("wires:"):
        continue
    srx = re.compile(o["stale"], re.I)
    for src in ("xref", "extra", "spec"):
        for d in matches(o, DESIGN[src]):
            if srx.search(d["text"]):
                chk("%s: %s %s" % (o["item"], d["src"], d["id"]), "-", "WARN",
                    "input text still describes the part replaced by this order line - regenerate that input")

# ---------------------------------------------------------------- write
rows.sort(key=lambda r: r[0])
with open(OUT / "Shopping_List.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["section", "item", "qty", "status", "note"])
    w.writerows(rows)
n_short = sum(1 for c in CHECK if c[2] in ("SHORT", "NOT IN ORDER"))
n_warn = sum(1 for c in CHECK if c[2] == "WARN")
n_hold = sum(1 for c in CHECK if c[2] == "HOLD")
src_txt = ["wiring refs from `%s`" % XREF_SRC, "wires from `%s`" % WL_SRC]
if ADDED:
    src_txt.append("R3.2 parts not in that cross reference yet, from `99_Source_Files/design/electrical_connections.csv`: %s" % ", ".join(ADDED))
if WIRES_ADDED:
    src_txt.append("R3.2 U10 wiring not in that wire list yet (R3.2_CHANGE_REQUEST.md): %s" % ", ".join(WIRES_ADDED))
L = ["# Shopping and make list (R3.2)\n",
     "> R3.2 (3 Nov 2026): regenerated by `99_Source_Files/tools/make_shopping_list.py` from `tunnel_spec.json` (R3.2), the drawing parts "
     "list and the placed 31-Oct order - no hand edits. BMP280 x 2 (U5 in the P10 pod, U10 in the balance box), no wire fan guard, no foam "
     "gasket tape, 32 x M3 x 12 at the flange joints, 4 x M4 x 35 for the fan. No anemometer (airspeed from the BMP280 pair). "
     "Sources: %s.\n" % "; ".join(src_txt),
     "Status words: **TO ORDER** = a line of the order placed on 31 Oct 2026 (the design is frozen to it, no substitutions); "
     "**DROPPED** = removed from the order (R3.2 budget); "
     "**OWNED** = you already have it; **OWNED / BORROW** = owned or borrowed, not bought; **LAB** = sheet stock from the lab; "
     "**PRINT / CUT** = make it from the files; **BORROW** = tools for building and calibrating; **(alt.)** / **MDF build only** = only "
     "for the MDF build; **NOT IN ORDER** = the design uses it but the order does not cover it; **HOLD** (order check) = designed "
     "but not fitted in this build. Prices are listing prices seen on 31-Oct-2026, not the invoice. "
     "Purchase record: `ENR206_Final_Order_31Oct.pdf`; order data: `99_Source_Files/tools/order/order_31oct.csv`. "
     "Generated from the design files (`99_Source_Files/tools/make_shopping_list.py`).\n",
     "Order check: **%d shortfall(s)**, %d warning(s), %d HOLD note(s) - see the last section." % (n_short, n_warn, n_hold)]
sec = None
for s, item, q, st, note in rows:
    if s != sec:
        L += ["", "## " + s.split(" ", 1)[1], "", "| Item | Qty | Status | Note |", "|---|---|---|---|"]
        sec = s
    L.append("| %s | %s | %s | %s |" % (str(item).replace("|", "/"), q, st, str(note).replace("|", "/")))
(OUT / "Shopping_List.md").write_text("\n".join(L) + "\n", encoding="utf-8")

pdf_msg = "order PDF not touched (the order is placed: 07_Shopping_List/ENR206_Final_Order_31Oct.pdf)"

sys.stdout.reconfigure(encoding="utf-8")
print(len(rows), "rows;", pdf_msg)
print("inputs:", "; ".join(src_txt))
print("ORDER CHECK (design need vs ordered):")
for item, q, st, note in CHECK:
    print("  %-14s %-34s %-30s %s" % (st, item[:34], q, note[:150]))
print("RESULT: %d shortfall(s), %d warning(s), %d HOLD note(s)" % (n_short, n_warn, n_hold))
