#!/usr/bin/env python3
"""ENR206 Desktop Suction Wind Tunnel - KiCad schematic generator, R3.2 (R3.1 final purchased parts + BMP280 #2 U10).

Adapted from the R1 draft generator
(ENR206_Friend_Handoff_30Oct2026/Experimental_Generation_Scripts/build_circuit.py).

Source of truth: ../design/electrical_connections.csv.  Every reference, pin number,
pin label, value, net and status is read from that file.  The layout code below only
decides WHERE each pin is drawn and HOW it is joined (wire, net label or power symbol);
the generator refuses to write if a drawn connection disagrees with the CSV, if a CSV
pin is not drawn, or if a symbol pin is left neither connected nor no-connect flagged.

Outputs (this folder):
  ENR206_Circuit.kicad_pro / .kicad_sch (root) + 4 child sheets, ENR.kicad_sym,
  sym-lib-table, ENR206_drawing_sheet.kicad_wks (title block with a full-width Rev row),
  pin_netlist.csv
Then (KiCad 10 kicad-cli):
  kicad-cli sch upgrade <file>       for the root and each of the 4 child sheets (KiCad 10 format)
  kicad-cli sym upgrade ENR.kicad_sym   (keeps library and embedded symbols identical)
  kicad-cli sch erc --severity-all --format report -o ENR206_ERC.rpt ENR206_Circuit.kicad_sch
  kicad-cli sch export pdf -o ENR206_Schematic.pdf ENR206_Circuit.kicad_sch
  kicad-cli sch export netlist --format kicadsexpr -o ENR206_Netlist.net ENR206_Circuit.kicad_sch
  python check_netlist.py            (writes netlist_check.md)
This script writes the KiCad 9 format (20250114); the upgrade step above converts it to KiCad 10.
It also checks the CSV against the frozen R3.1 purchase list (PURCHASED below): every reference must
come from a bought or owned part, and no more of a part may be fitted than were bought.
R3.2: the BMP280 is the 2-pack, so U10 (second GY-BMP280, CSB and SDO linked to VCC = 0x77, inside the sealed balance box)
sits on the Sensors sheet on the same 3V3 / GND / I2C_SDA_3V3 / I2C_SCL_3V3 nets as U5 (airspeed pair dp = p_U5 - p_U10).
"""
import csv
import json
import uuid
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE.parent / 'design' / 'electrical_connections.csv'
PROJECT = 'ENR206_Circuit'
PROJECT_TITLE = 'ENR206 Desktop Suction Wind Tunnel'
REVISION = 'R3.2 03-Nov-2026 (final purchased parts + BMP280 #2 U10)'
DATE = '2026-11-03'
BREADBOARD_NOTE = 'Breadboard build - not a PCB'
FILE_VERSION = '20250114'      # KiCad 9 file format; KiCad 10 opens it natively

RAILS = ['12V_RAW', '12V_FUSED', '12V_PROT', '12V_SW', '12V_FAN', '5V_AUX', '5V_SERVO', '3V3', 'USB_5V']
GND = 'GND'
POWER_NETS = set(RAILS) | {GND}
# Nets that are drawn as wires on one sheet and only need a name: local labels.
LOCAL_NETS = {'Q1_BASE', 'FAN_PWM', 'HEAT_NODE', 'CELL_E+', 'CELL_E-', 'CELL_A+',
              'CELL_A-'}

RED = (170, 0, 0)
AMBER = (176, 96, 0)
STATUS_COLOR = {'HOLD': RED, 'DNP': RED, 'OPTIONAL': AMBER}

# --------------------------------------------------------------------------- CSV
ROWS = list(csv.DictReader(CSV_PATH.open(newline='', encoding='utf-8')))
PINS = OrderedDict()                 # (ref, pin) -> row
REFS = OrderedDict()                 # ref -> info
for r in ROWS:
    key = (r['ref'], r['pin'])
    if key in PINS:
        raise SystemExit(f'duplicate CSV pin {key}')
    PINS[key] = r
    info = REFS.setdefault(r['ref'], dict(part=r['part'], value=r['value_or_model'], rows=[]))
    info['rows'].append(r)
for ref, info in REFS.items():
    st = Counter(r['status'] for r in info['rows']).most_common(1)[0][0]
    info['status'] = st
    info['pin_status'] = '; '.join(f"{r['pin']}={r['status']}" for r in info['rows'] if r['status'] != st)

# --------------------------------------------------------------------------- R3.1 / R3.2 purchase list
# Frozen parts (31 Oct 2026).  (item, qty, CSV value must start with, refs that use one each, DNP refs that
# may only use spares).  Every CSV reference must appear exactly once below; parts that were NOT bought
# (second level converter U8, 1000 uF C2, SS34, inline fuse holder) therefore cannot creep back in.
PURCHASED = [
    ('DC jack to screw terminal 5.5 x 2.1', 1, '5.5 x 2.1', ['J1'], []),
    ('1 A 5x20 fuse (+ PCB 5x20 holder with lid)', 3, '1 A 5 x 20', ['F1'], []),
    ('1N5822 Schottky', 1, '1N5822', ['D1'], []),
    ('KCD1-101 rocker', 1, 'KCD1-101', ['SW1'], []),
    ('Rubycon 100 uF 25 V', 1, 'Rubycon 100 uF', ['C1'], []),
    ('INA219 CJMCU-219 (0.1 ohm)', 1, 'INA219', ['U7'], []),
    ('LM2596 buck module (U2 = 5V_AUX, U9 = optional SG90 supply)', 2, 'LM2596', ['U2', 'U9'], []),
    ('2N2222A (ALJ, E-B-C)', 1, '2N2222A', ['Q1'], []),
    ('Resistor 1 k metal film', 1, '1 k', ['R1'], []),
    ('Resistor 10 k metal film', 4, '10 k', ['R2', 'R3', 'R6', 'R9'], []),
    ('Resistor 4.7 k metal film', 4, '4.7 k', ['R7'], ['R4', 'R5', 'R10', 'R11']),
    ('Resistor 47 k metal film', 1, '47 k', ['R8'], []),
    ('Murata 0.1 uF', 3, '100 nF', ['C3', 'C4', 'C5'], []),
    ('10 k pot', 1, '10 k', ['RV1'], []),
    ('HaiWang MF58 10 k B3950 NTC', 1, 'HaiWang MF58', ['RT1'], []),
    ('4-ch level converter, 10 k pull-ups (one board)', 1, 'BSS138', ['U3'], []),
    ('GY-BMP280 6-pin (2-pack, R3.2)', 2, 'BMP280', ['U5', 'U10'], []),
    ('1x40 male header (J2 fan header strip)', 1, '2.54 mm 1x4', ['J2'], []),
    ('Arctic P12 Pro fan', 1, 'ACFAN', ['FAN1'], []),
    ('owned: ESP32 DevKit V1 30-pin', 1, 'ESP32', ['U1'], []),
    ('owned: JHD162A + MH PCF8574 backpack', 1, 'JHD162A', ['DS1'], []),
    ('owned: green HX711 (4-pin)', 1, 'HX711', ['U4'], []),
    ('owned: 1 kg bar load cell', 1, '1 kg', ['LC1'], []),
    ('owned: GY-521 MPU6050', 1, 'MPU6050', ['U6'], []),
    ('owned: SG90 servo', 1, 'SG90', ['J4'], []),
    ('heated-probe NTC (HOLD, type not chosen)', 0, '10 k NTC', ['RT2'], []),
]


def check_purchases():
    errs, seen, lines = [], Counter(), []
    for item, qty, prefix, refs, dnp in PURCHASED:
        for ref in refs + dnp:
            seen[ref] += 1
            if ref not in REFS:
                errs.append(f'{item}: {ref} not in the CSV')
            elif not REFS[ref]['value'].startswith(prefix):
                errs.append(f'{item}: {ref} value {REFS[ref]["value"]!r} does not start with {prefix!r}')
        held = [r for r in refs if r in REFS and REFS[r]['status'] == 'HOLD']
        if qty and len(refs) > qty:
            errs.append(f'{item}: {len(refs)} used but only {qty} bought')
        spare = qty - len(refs)
        if dnp and spare < 2:
            errs.append(f'{item}: DNP pair {dnp} would not fit the {spare} spare(s)')
        if qty:
            lines.append(f'{item}: {qty} bought, {len(refs)} used ({" ".join(refs)})'
                         + (f', {spare} spare' if spare else '')
                         + (f' - DNP {"/".join(dnp)} may use the spares' if dnp else '')
                         + (f' - {" ".join(held)} HOLD' if held else ''))
    for ref in REFS:
        if seen[ref] != 1:
            errs.append(f'{ref} appears {seen[ref]} times in PURCHASED (must be exactly once)')
    if errs:
        raise SystemExit('purchase-list check failed:\n  ' + '\n  '.join(errs))
    return lines


PURCHASE_LINES = check_purchases()


# --------------------------------------------------------------------------- utils
NS = uuid.UUID('6f1d2b52-8a61-4d0e-9b8e-2a0e5c0d2061')
_uid_count = defaultdict(int)


def U(key):
    """Deterministic UUID so regenerating gives stable files."""
    _uid_count[key] += 1
    return str(uuid.uuid5(NS, f'{key}#{_uid_count[key]}'))


def f(v):
    v = round(float(v), 4)
    if abs(v) < 1e-9:
        v = 0.0
    return f'{v:.4f}'.rstrip('0').rstrip('.')


def q(s):
    return json.dumps(str(s), ensure_ascii=False)


def grid(v):
    return round(round(v / 1.27) * 1.27, 4)


def P(x, y):
    return (round(x, 4), round(y, 4))


def eff(size=1.27, justify=None, hide=False, bold=False, color=None):
    font = f'(size {f(size)} {f(size)})'
    if bold:
        font += ' (bold yes)'
    if color:
        font += f' (color {color[0]} {color[1]} {color[2]} 1)'
    s = f'(effects (font {font})'
    if justify:
        s += f' (justify {justify})'
    if hide:
        s += ' (hide yes)'
    return s + ')'


def tw(text, size=1.27):
    """Rough rendered width of KiCad stroke-font text (mm)."""
    return len(text) * size * 0.95


# --------------------------------------------------------------------------- library
DIRV = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}   # pin angle -> outward (screen)


class Pin:
    def __init__(self, num, name, etype, x, y, angle, length, hidden=False):
        self.num, self.name, self.etype = str(num), name, etype
        self.x, self.y, self.angle, self.length, self.hidden = x, y, angle, length, hidden

    def sexpr(self, nsize, numsize):
        h = ' (hide yes)' if self.hidden else ''
        return (f'(pin {self.etype} line (at {f(self.x)} {f(self.y)} {self.angle}) (length {f(self.length)}){h} '
                f'(name {q(self.name)} {eff(nsize)}) (number {q(self.num)} {eff(numsize)}))')


class Sym:
    def __init__(self, name, desc, ref='U', power=False, show_names=True, show_numbers=False,
                 name_offset=1.016, in_bom=True):
        self.name, self.desc, self.ref, self.power = name, desc, ref, power
        self.show_names, self.show_numbers, self.name_offset = show_names, show_numbers, name_offset
        self.in_bom = in_bom
        self.g, self.pins = [], []
        self.fields = {}          # 'Reference'/'Value' -> (x, y, justify, hide, size)
        self.pin_size, self.num_size = 1.27, 1.0

    def pin(self, num):
        for p in self.pins:
            if p.num == str(num):
                return p
        raise KeyError(f'{self.name} has no pin {num}')

    # graphics helpers (library coordinates, y up)
    def rect(self, x1, y1, x2, y2, fill='none', w=0.254):
        self.g.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {f(w)}) (type default)) (fill (type {fill})))')

    def line(self, pts, w=0.254, fill='none'):
        self.g.append('(polyline (pts ' + ' '.join(f'(xy {f(x)} {f(y)})' for x, y in pts) +
                      f') (stroke (width {f(w)}) (type default)) (fill (type {fill})))')

    def circle(self, x, y, r, w=0.254, fill='none'):
        self.g.append(f'(circle (center {f(x)} {f(y)}) (radius {f(r)}) (stroke (width {f(w)}) (type default)) (fill (type {fill})))')

    def arc(self, s, m, e, w=0.254):
        self.g.append(f'(arc (start {f(s[0])} {f(s[1])}) (mid {f(m[0])} {f(m[1])}) (end {f(e[0])} {f(e[1])}) (stroke (width {f(w)}) (type default)) (fill (type none)))')

    def text(self, t, x, y, size=1.27, justify=None):
        self.g.append(f'(text {q(t)} (at {f(x)} {f(y)} 0) {eff(size, justify)})')

    def sexpr(self, full_name=None):
        nm = full_name or self.name
        s = f'(symbol {q(nm)}'
        if self.power:
            s += ' (power)'
        if not self.show_numbers:
            s += ' (pin_numbers (hide yes))'
        s += f' (pin_names (offset {f(self.name_offset)})' + ('' if self.show_names else ' (hide yes)') + ')'
        s += f' (exclude_from_sim no) (in_bom {"yes" if self.in_bom else "no"}) (on_board yes)'
        rx, ry, rj, rh, rs = self.fields.get('Reference', (0, 0, None, True, 1.27))
        vx, vy, vj, vh, vs = self.fields.get('Value', (0, 0, None, False, 1.27))
        s += f' (property "Reference" {q(self.ref)} (at {f(rx)} {f(ry)} 0) {eff(rs, rj, rh)})'
        s += f' (property "Value" {q(self.name)} (at {f(vx)} {f(vy)} 0) {eff(vs, vj, vh)})'
        s += f' (property "Footprint" "" (at 0 0 0) {eff(hide=True)})'
        s += f' (property "Datasheet" "" (at 0 0 0) {eff(hide=True)})'
        s += f' (property "Description" {q(self.desc)} (at 0 0 0) {eff(hide=True)})'
        s += f' (symbol {q(self.name + "_0_1")} ' + ' '.join(self.g) + ')'
        if self.pins:
            s += f' (symbol {q(self.name + "_1_1")} ' + ' '.join(p.sexpr(self.pin_size, self.num_size) for p in self.pins) + ')'
        return s + ' (embedded_fonts no))'


LIB = OrderedDict()


def add(sym):
    LIB[sym.name] = sym
    return sym


# ---- two-pin passives -------------------------------------------------------
def two_pin_v(name, desc, ref, top=('1', '1'), bot=('2', '2'), body='R'):
    s = Sym(name, desc, ref, show_names=False)
    if body in ('R', 'RT', 'POT'):
        s.rect(-1.016, 2.54, 1.016, -2.54)
        tl = bl = 2.54
    elif body == 'C':
        s.line([(-2.032, 0.762), (2.032, 0.762)], w=0.508)
        s.line([(-2.032, -0.762), (2.032, -0.762)], w=0.508)
        tl = bl = 3.048
    elif body == 'CP':
        s.rect(-2.032, 1.016, 2.032, 0.508)
        s.rect(-2.032, -0.508, 2.032, -1.016, fill='outline')
        s.line([(-3.302, 2.286), (-2.286, 2.286)])
        s.line([(-2.794, 2.794), (-2.794, 1.778)])
        tl = bl = 2.794
    if body == 'RT':
        s.line([(-2.286, -3.302), (-1.524, -3.302), (1.778, 3.302)])
        s.text('-t°', -2.54, 2.032, 1.0, 'right')
    yt, yb = (5.08, -5.08) if body in ('R', 'RT', 'POT') else (3.81, -3.81)
    s.pins.append(Pin(top[0], top[1], 'passive', 0, yt, 270, tl))
    s.pins.append(Pin(bot[0], bot[1], 'passive', 0, yb, 90, bl))
    fx = 2.54 if body in ('R', 'RT', 'POT') else 3.556
    s.fields['Reference'] = (fx, 1.27, 'left', False, 1.27)
    s.fields['Value'] = (fx, -1.27, 'left', False, 1.27)
    return add(s)


two_pin_v('R_V', 'Resistor (vertical)', 'R')
two_pin_v('RT_V', 'NTC thermistor (vertical); RT1 = HaiWang MF58 glass axial DO-35', 'RT', body='RT')
two_pin_v('C_V', 'Capacitor, non-polarised (vertical)', 'C', body='C')
two_pin_v('CP_V', 'Capacitor, polarised (vertical); + at top', 'C', top=('+', '+'), bot=('-', '-'), body='CP')

pot = Sym('POT_V', 'Potentiometer; 1 = CCW end, 2 = wiper, 3 = CW end', 'RV', show_names=False)
pot.rect(-1.016, 2.54, 1.016, -2.54)
pot.line([(1.143, 0), (2.159, 0.635), (2.159, -0.635), (1.143, 0)], fill='outline')
pot.text('CW', 0.762, 4.064, 1.0, 'left')
pot.text('CCW', 0.762, -4.064, 1.0, 'left')
pot.pins += [Pin('3', 'CW end', 'passive', 0, 5.08, 270, 2.54),
             Pin('1', 'CCW end', 'passive', 0, -5.08, 90, 2.54),
             Pin('2', 'Wiper', 'passive', 5.08, 0, 180, 2.921)]
pot.fields['Reference'] = (-2.54, 1.27, 'right', False, 1.27)
pot.fields['Value'] = (-2.54, -1.27, 'right', False, 1.27)
add(pot)


def two_pin_h(name, desc, ref, kind, p1=('1', '1'), p2=('2', '2')):
    s = Sym(name, desc, ref, show_names=False)
    if kind == 'R':
        s.rect(-2.54, 1.016, 2.54, -1.016)
    elif kind == 'F':
        s.rect(-2.54, 1.016, 2.54, -1.016)
        s.line([(-2.54, 0), (2.54, 0)])
    elif kind == 'SW':
        s.circle(-2.032, 0, 0.508)
        s.circle(2.032, 0, 0.508)
        s.line([(-1.651, 0.381), (2.286, 2.159)])
    ln = 2.54 if kind != 'SW' else 2.54
    s.pins.append(Pin(p1[0], p1[1], 'passive', -5.08, 0, 0, ln))
    s.pins.append(Pin(p2[0], p2[1], 'passive', 5.08, 0, 180, ln))
    s.fields['Reference'] = (0, 2.54, None, False, 1.27)
    s.fields['Value'] = (0, -2.54, None, False, 1.27)
    return add(s)


two_pin_h('R_H', 'Resistor (horizontal)', 'R', 'R')
two_pin_h('FUSE', 'Fuse 5 x 20 mm in a PCB 5x20 fuse holder with lid, soldered on the 12 V perfboard '
          '(breadboard / perfboard build: no PCB footprint assigned)', 'F', 'F', ('1', 'IN'), ('2', 'OUT'))
two_pin_h('SW_SPST', 'SPST switch; 1 = COM, 2 = NO', 'SW', 'SW', ('1', 'COM'), ('2', 'NO'))

# ---- Schottky diode (horizontal, anode left, cathode bar = band on the right) ----
dsk = Sym('D_SCHOTTKY', 'Schottky diode 1N5822 (axial, on the perfboard); A = anode, K = cathode (band)', 'D',
          show_names=False)
dsk.line([(-1.27, 1.27), (-1.27, -1.27), (1.27, 0), (-1.27, 1.27)])
dsk.line([(1.905, 0.762), (1.905, 1.27), (1.27, 1.27), (1.27, -1.27), (0.635, -1.27), (0.635, -0.762)])
dsk.line([(-1.27, 0), (1.27, 0)])
dsk.text('A', -3.175, 1.016, 1.0)
dsk.text('K', 3.175, 1.016, 1.0)
dsk.pins += [Pin('A', 'Anode', 'passive', -3.81, 0, 0, 2.54),
             Pin('K', 'Cathode (band)', 'passive', 3.81, 0, 180, 2.54)]
dsk.fields['Reference'] = (0, 3.81, None, False, 1.27)
dsk.fields['Value'] = (0, -3.175, None, False, 1.27)
add(dsk)

# ---- NPN transistor ---------------------------------------------------------
q1 = Sym('NPN_EBC', 'NPN transistor 2N2222A (ALJ) TO-92, pinout E-B-C: flat face toward you, legs down: E, B, C',
         'Q', show_names=False)
q1.circle(0.254, 0, 3.175)
q1.line([(-1.27, 1.905), (-1.27, -1.905)], w=0.508)
q1.line([(-1.27, 0.635), (1.27, 2.54)])
q1.line([(-1.27, -0.635), (1.27, -2.54)])
q1.line([(1.27, -2.54), (0.381, -1.27), (-0.127, -2.032), (1.27, -2.54)], fill='outline')
q1.text('B', -3.556, 0.889, 1.0)
q1.text('C', 1.778, 4.064, 1.0, 'left')
q1.text('E', 1.778, -4.064, 1.0, 'left')
q1.pins += [Pin('B', 'B', 'passive', -5.08, 0, 0, 3.81),
            Pin('C', 'C', 'passive', 1.27, 5.08, 270, 2.54),
            Pin('E', 'E', 'passive', 1.27, -5.08, 90, 2.54)]
q1.fields['Reference'] = (4.445, 1.27, 'left', False, 1.27)
q1.fields['Value'] = (4.445, -1.27, 'left', False, 1.27)
add(q1)

# ---- DC barrel jack -----------------------------------------------------------
bj = Sym('BARREL_JACK', 'DC barrel jack; 1 = centre (+), 2 = sleeve (-)', 'J', show_names=False)
bj.rect(-5.08, 5.08, 5.08, -5.08, fill='background')
bj.rect(-3.81, 3.175, -2.54, 1.905, fill='outline')
bj.line([(-2.54, 2.54), (5.08, 2.54)])
bj.line([(5.08, -2.54), (-0.508, -2.54), (-1.27, -1.524), (-2.032, -2.54), (-3.81, -2.54)])
bj.text('+', 3.81, 3.556, 1.27)
bj.text('-', 3.81, -1.524, 1.27)
bj.pins += [Pin('1', '+ (centre)', 'passive', 7.62, 2.54, 180, 2.54),
            Pin('2', '- (sleeve)', 'passive', 7.62, -2.54, 180, 2.54)]
bj.fields['Reference'] = (0, 7.62, None, False, 1.27)
bj.fields['Value'] = (0, -7.62, None, False, 1.27)
add(bj)


# ---- generic module box -------------------------------------------------------
def module(name, desc, left, right, width, title, pitch=5.08, pin_len=2.54, show_numbers=False,
           ref='U', title_x=0.0):
    s = Sym(name, desc, ref, show_numbers=show_numbers)
    n = max(len(left), len(right))
    H = (n + 1) * pitch
    s.rect(-width / 2, H / 2, width / 2, -H / 2, fill='background')
    for side, items in (('L', left), ('R', right)):
        for i, p in enumerate(items):
            if p is None:
                continue
            num, nm, typ = p
            y = H / 2 - pitch * (i + 1)
            x = -width / 2 - pin_len if side == 'L' else width / 2 + pin_len
            s.pins.append(Pin(num, nm, typ, x, y, 0 if side == 'L' else 180, pin_len))
    lines = title.split('\n')
    for k, t in enumerate(lines):
        y = (len(lines) - 1) * 1.27 - k * 2.54
        s.text(t, title_x, y, 1.27)
    s.H, s.W = H, width
    s.fields['Reference'] = (0, H / 2 + 2.54, None, False, 1.27)
    s.fields['Value'] = (0, -H / 2 - 2.54, None, False, 1.27)
    return add(s)


PI, PO, BI, IN, OUT, PAS, OC = 'power_in', 'power_out', 'bidirectional', 'input', 'output', 'passive', 'open_collector'

module('ESP32_DEVKIT_V1_30', 'ESP32 DevKit V1, 30-pin (classic ESP32-WROOM-32); numbers = silkscreen, names = GPIO',
       left=[('EN', 'EN', IN), ('VP', 'GPIO36', IN), ('VN', 'GPIO39', IN), ('D34', 'GPIO34', IN),
             ('D35', 'GPIO35', IN), ('D32', 'GPIO32', BI), ('D33', 'GPIO33', BI), ('D25', 'GPIO25', BI),
             ('D26', 'GPIO26', BI), ('D27', 'GPIO27', BI), ('D14', 'GPIO14', BI), ('D12', 'GPIO12', BI),
             ('D13', 'GPIO13', BI), ('GND2', 'GND', PAS), ('VIN', 'VIN', PI), None, ('USB', 'USB', PI)],
       right=[('D23', 'GPIO23', BI), ('D22', 'GPIO22', BI), ('TX0', 'GPIO1', BI), ('RX0', 'GPIO3', BI),
              ('D21', 'GPIO21', BI), ('D19', 'GPIO19', BI), ('D18', 'GPIO18', BI), ('D5', 'GPIO5', BI),
              ('TX2', 'GPIO17', BI), ('RX2', 'GPIO16', BI), ('D4', 'GPIO4', BI), ('D2', 'GPIO2', BI),
              ('D15', 'GPIO15', BI), ('GND', 'GND', PI), ('3V3', '3V3', PO)],
       width=45.72, pin_len=6.35, show_numbers=True,
       title='ESP32 DevKit V1\nWROOM-32, 30-pin\n\nUSB = micro-USB\nto laptop')
module('BSS138_4CH', 'BSS138 4-channel bidirectional level converter, 10 k pull-ups on both sides (pins in board order)',
       left=[('LV1', 'LV1', BI), ('LV2', 'LV2', BI), ('LV', 'LV', PI), ('GND_LV', 'GND', PI), ('LV3', 'LV3', BI), ('LV4', 'LV4', BI)],
       right=[('HV1', 'HV1', BI), ('HV2', 'HV2', BI), ('HV', 'HV', PI), ('GND_HV', 'GND', PI), ('HV3', 'HV3', BI), ('HV4', 'HV4', BI)],
       width=25.4, title='BSS138\n4-ch\n3.3 V | 5 V')
module('LCD1602_I2C', '16x2 LCD JHD162A with black MH PCF8574 I2C backpack (own pull-ups)',
       left=[('GND', 'GND', PI), ('VCC', 'VCC', PI), ('SDA', 'SDA', BI), ('SCL', 'SCL', IN)],
       right=[], width=25.4, title='LCD 16x2\nI2C backpack', title_x=4.445)
module('HX711_MODULE', 'HX711 load-cell amplifier module (green, 4-pin header VCC / SCK / DT / GND)',
       left=[('GND', 'GND', PI), ('DT', 'DT (DOUT)', OUT), ('SCK', 'SCK (PD_SCK)', IN), ('VCC', 'VCC', PI)],
       right=[('E+', 'E+', PAS), ('E-', 'E-', PAS), ('A-', 'A-', PAS), ('A+', 'A+', PAS), ('B-', 'B-', PAS), ('B+', 'B+', PAS)],
       width=33.02, title='HX711')
module('LOAD_CELL_4W', 'Bar load cell 1 kg, 4-wire full bridge: red E+, black E-, green A+ (S+), white A- (S-)',
       left=[('RED', 'Red (E+)', PAS), ('BLK', 'Black (E-)', PAS), ('WHT', 'White (A-)', PAS), ('GRN', 'Green (A+)', PAS)],
       right=[], width=30.48, title='Load cell\n4-wire bridge', title_x=6.35, ref='LC')
module('INA219_MODULE', 'INA219 current/power module (CJMCU-219), 0.1 ohm shunt',
       left=[('VCC', 'VCC', PI), ('GND', 'GND', PI), ('SCL', 'SCL', IN), ('SDA', 'SDA', BI)],
       right=[('VIN+', 'VIN+', PAS), ('VIN-', 'VIN-', PAS)], width=25.4, title='INA219\n0x40')
module('LM2596_MODULE', 'LM2596 adjustable buck module (IN- and OUT- are the same copper)',
       left=[('IN+', 'IN+', PI), ('IN-', 'IN-', PI)], right=[('OUT+', 'OUT+', PO), ('OUT-', 'OUT-', PAS)],
       width=25.4, title='LM2596\nset 5.00 V')
module('BMP280_MODULE', 'GY-BMP280 6-pin 3.3 V pressure / temperature module (CSB-VCC, SDO-GND linked on the module)',
       left=[('VCC', 'VCC', PI), ('GND', 'GND', PI), ('SCL', 'SCL', IN), ('SDA', 'SDA', BI), ('CSB', 'CSB', IN), ('SDO', 'SDO', IN)],
       right=[], width=22.86, title='BMP280\n0x76', title_x=3.81)
module('BMP280_MODULE_0x77', 'GY-BMP280 6-pin 3.3 V pressure / temperature module, 2nd of the pack (CSB-VCC and SDO-VCC '
       'linked on the module = address 0x77; the links do not cross)',
       left=[('VCC', 'VCC', PI), ('GND', 'GND', PI), ('SCL', 'SCL', IN), ('SDA', 'SDA', BI), ('CSB', 'CSB', IN), ('SDO', 'SDO', IN)],
       right=[], width=22.86, title='BMP280\n0x77', title_x=3.81)
module('MPU6050_MODULE', 'GY-521 MPU6050 module (AD0 pulled low on the module = 0x68)',
       left=[('VCC', 'VCC', PI), ('GND', 'GND', PI), ('SCL', 'SCL', IN), ('SDA', 'SDA', BI), ('XDA', 'XDA', BI),
             ('XCL', 'XCL', OUT), ('AD0', 'AD0', IN), ('INT', 'INT', OUT)],
       right=[], width=22.86, title='MPU6050\n0x68', title_x=3.81)
module('SG90_SERVO', 'SG90 micro servo lead (Brown / Red / Orange)',
       left=[('ORG', 'Orange', IN), ('RED', 'Red', PI), ('BRN', 'Brown', PI)],
       right=[], width=22.86, title='SG90\nservo', title_x=3.81, ref='J')
module('FAN_HEADER_4', '4-pin PWM fan header, 2.54 mm 1x4 male strip',
       left=[('1', 'GND', PAS), ('2', '+12V', PAS), ('3', 'TACH', PAS), ('4', 'PWM', PAS)],
       right=[], width=15.24, title='', show_numbers=True, ref='J')

# fan: graphic only, no electrical pins (CSV: FAN1 pins 1-4 plug onto J2)
fan = Sym('FAN_4PIN_PLUG', 'PWM fan; its 4-pin plug mates with header J2 (no separate nets)', 'FAN', show_names=False)
fan.rect(-10.16, 10.16, 10.16, -10.16, fill='background')
fan.circle(0, 0, 8.636)
fan.circle(0, 0, 1.524)
for k in range(3):
    import math
    a0 = math.radians(90 + k * 120)
    s0 = (1.524 * math.cos(a0), 1.524 * math.sin(a0))
    m0 = (5.0 * math.cos(a0 + math.radians(28)), 5.0 * math.sin(a0 + math.radians(28)))
    e0 = (7.9 * math.cos(a0 + math.radians(70)), 7.9 * math.sin(a0 + math.radians(70)))
    fan.arc(s0, m0, e0)
fan.fields['Reference'] = (0, 12.7, None, False, 1.27)
fan.fields['Value'] = (0, -12.7, None, False, 1.27)
add(fan)


# ---- power symbols -------------------------------------------------------------
def power_symbol(net, d):
    nm = ('PWR_' if net != GND else '') + net + '_' + d
    s = Sym(nm, f'Power symbol: global net {net}', '#PWR', power=True, show_names=False, name_offset=0)
    ang = {'U': 90, 'D': 270, 'L': 180, 'R': 0}[d]
    s.pins.append(Pin('1', net, 'power_in', 0, 0, ang, 0, hidden=True))
    sx, sy = {'U': (0, 1), 'D': (0, -1), 'L': (-1, 0), 'R': (1, 0)}[d]
    px, py = -sy, sx           # perpendicular
    if net == GND:
        s.line([(0, 0), (1.27 * sx, 1.27 * sy)])
        for k, half in enumerate((1.27, 0.762, 0.254)):
            c = 1.27 + 0.508 * k
            s.line([(c * sx + half * px, c * sy + half * py), (c * sx - half * px, c * sy - half * py)])
        tx, ty = 3.302 * sx, 3.302 * sy
    else:
        s.line([(0, 0), (1.27 * sx, 1.27 * sy)])
        s.line([(1.27 * sx + 1.016 * px, 1.27 * sy + 1.016 * py), (1.27 * sx - 1.016 * px, 1.27 * sy - 1.016 * py)], w=0.3)
        tx, ty = 2.286 * sx, 2.286 * sy
    j = {'U': 'bottom', 'D': 'top', 'L': 'right', 'R': 'left'}[d]
    s.fields['Reference'] = (0, 0, None, True, 1.27)
    s.fields['Value'] = (tx, ty, j, False, 1.27)
    s.name_for_value = net
    s.sexpr_name = nm
    return add(s)


for _net in RAILS + [GND]:
    for _d in 'UDLR':
        power_symbol(_net, _d)


def pwr_flag(d):
    s = Sym('PWR_FLAG_' + d, 'Power flag: declares where power enters a net through a passive part', '#FLG',
            power=True, show_names=False, name_offset=0)
    sg = 1 if d == 'U' else -1
    s.pins.append(Pin('1', 'pwr', 'power_out', 0, 0, 90 if d == 'U' else 270, 0, hidden=True))
    s.line([(0, 0), (0, 1.27 * sg), (-1.016, 1.905 * sg), (0, 2.54 * sg), (1.016, 1.905 * sg), (0, 1.27 * sg)])
    s.fields['Reference'] = (0, 0, None, True, 1.27)
    s.fields['Value'] = (0, 3.302 * sg, 'bottom' if d == 'U' else 'top', False, 1.0)
    return add(s)


pwr_flag('U')
pwr_flag('D')


# --------------------------------------------------------------------------- schematic
ROOT_UUID = U('root')
SHEETS = []
USED_PINS = set()          # (ref, pin) drawn
PWR_COUNT = [0]
FLG_COUNT = [0]
LABEL_SHEETS = defaultdict(set)


class Part:
    def __init__(self, sheet, sym, ref, x, y):
        self.sheet, self.sym, self.ref, self.x, self.y = sheet, sym, ref, x, y

    def p(self, num):
        pn = self.sym.pin(num)
        return P(self.x + pn.x, self.y - pn.y)

    def d(self, num):
        return DIRV[self.sym.pin(num).angle]


class Sheet:
    def __init__(self, fname, title, paper, page):
        self.fname, self.title, self.paper, self.page = fname, title, paper, page
        self.uuid = U('sheetfile-' + fname)
        self.block_uuid = U('sheetblock-' + fname)
        self.items, self.parts, self.used = [], [], set()
        self.wires = []                       # (p1, p2)
        self.pinpts = defaultdict(list)       # point -> [(ref, pin)]
        self.labelpts = defaultdict(list)     # point -> [net]
        self.ncpts = set()
        self.notes = None
        SHEETS.append(self)

    # ---- symbols
    def place(self, symname, ref, x, y, ref_at=None, val_at=None, status_at=None, part_at=None,
              value=None, show_part=False, dnp=False):
        sym = LIB[symname]
        x, y = grid(x), grid(y)
        part = Part(self, sym, ref, x, y)
        self.parts.append(part)
        self.used.add(symname)
        info = REFS.get(ref)
        if info is None:
            raise SystemExit(f'{ref} not in CSV')
        val = value or info['value']
        status = info['status']

        def fpos(key, override):
            if override is not None:
                return override
            fx, fy, fj, fh, fs = sym.fields[key]
            return (fx, -fy, fj)
        rx, ry, rj = fpos('Reference', ref_at)
        vx, vy, vj = fpos('Value', val_at)
        props = [f'(property "Reference" {q(ref)} (at {f(x + rx)} {f(y + ry)} 0) {eff(1.27, rj)})',
                 f'(property "Value" {q(val)} (at {f(x + vx)} {f(y + vy)} 0) {eff(1.27, vj)})',
                 f'(property "Footprint" "" (at {f(x)} {f(y)} 0) {eff(hide=True)})',
                 f'(property "Datasheet" "" (at {f(x)} {f(y)} 0) {eff(hide=True)})',
                 f'(property "Description" {q(sym.desc)} (at {f(x)} {f(y)} 0) {eff(hide=True)})']
        if part_at is None:
            part_at = (vx, vy + 2.54, vj)
        props.append(f'(property "Part" {q(info["part"])} (at {f(x + part_at[0])} {f(y + part_at[1])} 0) '
                     f'{eff(1.0, part_at[2], hide=not show_part)})')
        if status_at is None:
            status_at = (rx + tw(ref) / 2 + 1.27 if rj is None else rx + (tw(ref) + 1.27 if rj == 'left' else 1.27), ry, 'left')
            if rj == 'right':
                status_at = (rx - tw(ref) - 1.27, ry, 'right')
        props.append(f'(property "Status" {q(status)} (at {f(x + status_at[0])} {f(y + status_at[1])} 0) '
                     f'{eff(1.27, status_at[2], hide=(status == "OK"), bold=True, color=STATUS_COLOR.get(status))})')
        if info['pin_status']:
            props.append(f'(property "Pin_status" {q(info["pin_status"])} (at {f(x)} {f(y)} 0) {eff(1.0, hide=True)})')
        pins = ' '.join(f'(pin {q(p.num)} (uuid "{U(ref + p.num)}"))' for p in sym.pins)
        dnp_s = 'yes' if (dnp or status == 'DNP') else 'no'
        self.items.append(
            f'(symbol (lib_id {q("ENR:" + symname)}) (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) '
            f'(in_bom yes) (on_board yes) (dnp {dnp_s}) (uuid "{U("sym-" + ref)}") ' + ' '.join(props) + ' ' + pins +
            f' (instances (project {q(PROJECT)} (path "/{ROOT_UUID}/{self.block_uuid}" (reference {q(ref)}) (unit 1)))))')
        for pn in sym.pins:
            self.pinpts[part.p(pn.num)].append((ref, pn.num))
        return part

    def _virtual(self, symname, ref, x, y, value, val_hide=False):
        sym = LIB[symname]
        self.used.add(symname)
        fx, fy, fj, fh, fs = sym.fields['Value']
        self.items.append(
            f'(symbol (lib_id {q("ENR:" + symname)}) (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) '
            f'(in_bom yes) (on_board yes) (dnp no) (uuid "{U("v-" + ref)}") '
            f'(property "Reference" {q(ref)} (at {f(x)} {f(y)} 0) {eff(hide=True)}) '
            f'(property "Value" {q(value)} (at {f(x + fx)} {f(y - fy)} 0) {eff(fs, fj, hide=val_hide)}) '
            f'(property "Footprint" "" (at {f(x)} {f(y)} 0) {eff(hide=True)}) '
            f'(property "Datasheet" "" (at {f(x)} {f(y)} 0) {eff(hide=True)}) '
            f'(property "Description" {q(sym.desc)} (at {f(x)} {f(y)} 0) {eff(hide=True)}) '
            f'(pin "1" (uuid "{U("vp-" + ref)}")) '
            f'(instances (project {q(PROJECT)} (path "/{ROOT_UUID}/{self.block_uuid}" (reference {q(ref)}) (unit 1)))))')

    def pwr(self, net, pt, d):
        PWR_COUNT[0] += 1
        ref = f'#PWR{PWR_COUNT[0]:03d}'
        nm = ('PWR_' if net != GND else '') + net + '_' + d
        self._virtual(nm, ref, pt[0], pt[1], net)
        self.labelpts[pt].append(net)

    def flag(self, pt, d='U'):
        FLG_COUNT[0] += 1
        self._virtual('PWR_FLAG_' + d, f'#FLG{FLG_COUNT[0]:02d}', pt[0], pt[1], 'PWR_FLAG')
        self.labelpts[pt].append(None)

    # ---- connectivity primitives
    def w(self, *pts):
        for a, b in zip(pts, pts[1:]):
            a, b = P(*a), P(*b)
            if a[0] != b[0] and a[1] != b[1]:
                raise SystemExit(f'diagonal wire {a}->{b} on {self.fname}')
            self.wires.append((a, b))
            self.items.append(f'(wire (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) '
                              f'(stroke (width 0) (type default)) (uuid "{U("w-" + self.fname)}"))')

    def glabel(self, net, pt, d):
        ang, j = (180, 'right') if d == 'L' else (0, 'left')
        self.items.append(f'(global_label {q(net)} (shape passive) (at {f(pt[0])} {f(pt[1])} {ang}) '
                          f'(fields_autoplaced yes) {eff(1.27, j)} (uuid "{U("gl-" + net)}") '
                          f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {f(pt[0])} {f(pt[1])} 0) {eff(1.27, j, hide=True)}))')
        self.labelpts[P(*pt)].append(net)
        LABEL_SHEETS[net].add(self.fname)

    def llabel(self, net, pt, d):
        """Local label at pt, text running in direction d ('L' or 'R') above the wire."""
        ang, j = (180, 'right bottom') if d == 'L' else (0, 'left bottom')
        self.items.append(f'(label {q(net)} (at {f(pt[0])} {f(pt[1])} {ang}) (fields_autoplaced yes) '
                          f'{eff(1.27, j)} (uuid "{U("ll-" + net)}"))')
        self.labelpts[P(*pt)].append(net)
        LABEL_SHEETS[net].add(self.fname)

    def nc(self, part, num):
        if (part.ref, str(num)) in PINS:
            raise SystemExit(f'{part.ref}.{num} is in the CSV but was marked no-connect')
        pt = part.p(num)
        self.items.append(f'(no_connect (at {f(pt[0])} {f(pt[1])}) (uuid "{U("nc-" + part.ref)}"))')
        self.ncpts.add(pt)

    def net_of(self, part, num):
        row = PINS.get((part.ref, str(num)))
        if row is None:
            raise SystemExit(f'{part.ref}.{num} not in CSV')
        USED_PINS.add((part.ref, str(num)))
        return row['net']

    def stub(self, part, num, length=2.54, label=True):
        """Short wire from the pin, ending in a power symbol or a net label (net from the CSV)."""
        net = self.net_of(part, num)
        a = part.p(num)
        dx, dy = part.d(num)
        b = P(a[0] + dx * length, a[1] + dy * length)
        self.w(a, b)
        d = {(-1, 0): 'L', (1, 0): 'R', (0, -1): 'U', (0, 1): 'D'}[(dx, dy)]
        if net in POWER_NETS:
            self.pwr(net, b, d)
        elif label:
            if d not in 'LR':
                raise SystemExit(f'vertical label stub {part.ref}.{num}')
            if net in LOCAL_NETS:
                self.llabel(net, b, 'R' if d == 'L' else 'L')
            else:
                self.glabel(net, b, d)
        return b

    def use(self, part, num, net=None):
        """Mark a pin as connected by explicit wiring; returns its CSV net."""
        n = self.net_of(part, num)
        if net is not None and n != net:
            raise SystemExit(f'{part.ref}.{num}: drawn on {net}, CSV says {n}')
        return n

    # ---- annotation
    def text(self, t, x, y, size=1.27, bold=False, justify='left', color=None):
        self.items.append(f'(text {q(t)} (exclude_from_sim no) (at {f(x)} {f(y)} 0) '
                          f'{eff(size, justify, bold=bold, color=color)} (uuid "{U("t-" + self.fname)}"))')

    def heading(self, t, x, y):
        self.text(t, x, y, 1.778, bold=True, justify='left bottom')

    def box(self, x1, y1, x2, y2, color=RED):
        self.items.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) '
                          f'(stroke (width 0.254) (type dash) (color {color[0]} {color[1]} {color[2]} 1)) '
                          f'(fill (type none)) (uuid "{U("r-" + self.fname)}"))')

    def note_block(self, x, y, lines):
        assert 3 <= len(lines) <= 5, 'notes block must be 3-5 lines'
        self.text('NOTES', x, y, 1.524, bold=True, justify='left bottom')
        body = '\n'.join(f'{i + 1}. {t}' for i, t in enumerate(lines))
        self.text(body, x, y + 1.9, 1.27, justify='left top')

    # ---- checks + output
    def finish(self):
        # 1. no connection point may sit inside a wire (KiCad would not join it)
        pts = set(self.pinpts) | set(self.labelpts) | self.ncpts
        for a, b in self.wires:
            pts.add(a)
            pts.add(b)
        for a, b in self.wires:
            for p in pts:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]) or \
                   a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    raise SystemExit(f'{self.fname}: point {p} lies inside wire {a}-{b}')
        # 2. grid
        for p in pts:
            for v in p:
                if abs(v / 1.27 - round(v / 1.27)) > 1e-3:
                    raise SystemExit(f'{self.fname}: point {p} off the 1.27 mm grid')
        # 3. junction dots where three or more items meet
        cnt = Counter()
        for a, b in self.wires:
            cnt[a] += 1
            cnt[b] += 1
        for p, lst in self.pinpts.items():
            if cnt[p]:
                cnt[p] += len(lst)
        for p, lst in self.labelpts.items():
            if cnt[p]:
                cnt[p] += sum(1 for n in lst if n is None or n in POWER_NETS)
        for p, c in sorted(cnt.items()):
            if c >= 3:
                self.items.append(f'(junction (at {f(p[0])} {f(p[1])}) (diameter 0) (color 0 0 0 0) (uuid "{U("j-" + self.fname)}"))')
        # 4. every symbol pin is either wired (CSV) or no-connect flagged
        wired = set()
        for a, b in self.wires:
            wired.add(a)
            wired.add(b)
        for part in self.parts:
            for pn in part.sym.pins:
                pt = part.p(pn.num)
                key = (part.ref, pn.num)
                if key in PINS:
                    if key not in USED_PINS:
                        raise SystemExit(f'{part.ref}.{pn.num} in CSV but not drawn')
                    if pt not in wired and len(self.pinpts[pt]) < 2:
                        raise SystemExit(f'{part.ref}.{pn.num} not attached to a wire')
                elif pt not in self.ncpts:
                    raise SystemExit(f'{part.ref}.{pn.num} not in CSV and not flagged no-connect')
                if key in PINS and PINS[key]['pin_label'] != pn.name:
                    raise SystemExit(f'{part.ref}.{pn.num}: symbol pin name {pn.name!r} != CSV {PINS[key]["pin_label"]!r}')

    def connectivity(self):
        """Union-find over this sheet; returns {(ref,pin): set(names)}."""
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            parent[find(a)] = find(b)
        for a, b in self.wires:
            union(a, b)
        names = defaultdict(set)
        for p, lst in self.labelpts.items():
            for n in lst:
                if n:
                    names[find(p)].add(n)
        res = {}
        for p, lst in self.pinpts.items():
            for key in lst:
                res[key] = names.get(find(p), set())
        return res

    def write(self):
        title_block = (f'(title_block (title {q(self.title)}) (date {q(DATE)}) (rev {q(REVISION)}) '
                       f'(company {q(PROJECT_TITLE)}) (comment 1 {q(BREADBOARD_NOTE)}) '
                       f'(comment 2 "Generated by build_circuit.py from design/electrical_connections.csv"))')
        libs = ' '.join(LIB[n].sexpr('ENR:' + n) for n in sorted(self.used))
        s = (f'(kicad_sch (version {FILE_VERSION}) (generator "eeschema") (generator_version "9.0") '
             f'(uuid "{self.uuid}") (paper {q(self.paper)}) {title_block} (lib_symbols {libs}) ' +
             '\n'.join(self.items) + ' (embedded_fonts no))\n')
        (HERE / self.fname).write_text(s, encoding='utf-8')


# =========================================================================== SHEET 1
s1 = Sheet('01_Power_and_Fan.kicad_sch', 'Power input, 5 V rail and fan control', 'A3', 2)
s1.heading('12 V INPUT - FUSE F1 - REVERSE-POLARITY DIODE D1 - MASTER SWITCH SW1', 20.32, 30.48)
J1 = s1.place('BARREL_JACK', 'J1', 30.48, 50.8, val_at=(0, 8.89, None))
F1 = s1.place('FUSE', 'F1', 78.74, 48.26, ref_at=(0, -3.175, None), val_at=(0, 3.175, None))
D1 = s1.place('D_SCHOTTKY', 'D1', 124.46, 48.26, ref_at=(0, -3.81, None), val_at=(0, 3.175, None))
SW1 = s1.place('SW_SPST', 'SW1', 170.18, 48.26, ref_at=(0, -3.81, None), val_at=(0, 3.175, None))
for part, pin in ((J1, '1'), (F1, '1'), (F1, '2'), (D1, 'A'), (D1, 'K'), (SW1, '1'), (SW1, '2'), (J1, '2')):
    s1.use(part, pin)
N1, N2, N3, N4, N5, N6, N7, N8 = (P(x, 48.26) for x in (50.8, 63.5, 96.52, 109.22, 142.24, 154.94, 187.96, 200.66))
s1.w(J1.p('1'), N1, N2, F1.p('1'))
s1.w(F1.p('2'), N3, N4, D1.p('A'))
s1.w(D1.p('K'), N5, N6, SW1.p('1'))
s1.w(SW1.p('2'), N7, N8)
s1.pwr('12V_RAW', N1, 'U'); s1.flag(N2)
s1.pwr('12V_FUSED', N3, 'U'); s1.flag(N4)
s1.pwr('12V_PROT', N5, 'U'); s1.flag(N6)
s1.pwr('12V_SW', N7, 'U'); s1.flag(N8)
G1, G2 = P(50.8, 53.34), P(63.5, 53.34)
s1.w(J1.p('2'), G1, G2)
s1.pwr(GND, G1, 'D'); s1.flag(G2, 'D')
s1.text('F1: PCB 5x20 holder with lid, on the perfboard', 71.12, 59.69, 1.0, justify='left')
s1.text('D1: axial, on the perfboard', 115.57, 59.69, 1.0, justify='left')

s1.heading('5 V AUXILIARY RAIL - LM2596 U2', 20.32, 83.82)
U2 = s1.place('LM2596_MODULE', 'U2', 76.2, 101.6, show_part=True)
for pin in ('IN+', 'IN-', 'OUT+', 'OUT-'):
    s1.stub(U2, pin)

s1.heading('FAN POWER MEASUREMENT - INA219 U7', 241.3, 30.48)
U7 = s1.place('INA219_MODULE', 'U7', 276.86, 50.8, show_part=True)
for pin in ('VCC', 'GND', 'SCL', 'SDA', 'VIN+'):
    s1.stub(U7, pin)
s1.use(U7, 'VIN-')
a = U7.p('VIN-')
nf = P(a[0] + 5.08, a[1])
s1.w(a, nf, P(a[0] + 10.16, a[1]))
s1.flag(nf, 'D')
s1.pwr('12V_FAN', P(a[0] + 10.16, a[1]), 'R')

s1.heading('FAN HEADER J2 - OPEN-COLLECTOR PWM DRIVER Q1 - TACH PULL-UP R3', 20.32, 137.16)
ox = -121.92        # horizontal offset of the fan block (keeps it under its heading)
J2 = s1.place('FAN_HEADER_4', 'J2', 304.8 + ox, 160.02)
FAN1 = s1.place('FAN_4PIN_PLUG', 'FAN1', 340.36 + ox, 160.02, show_part=True,
                val_at=(0, 12.7, None), part_at=(0, 15.24, None))
s1.text('Plugs onto J2 (pins 1-4)', 340.36 + ox, 180.34, 1.27, justify=None)
s1.stub(J2, '1')
s1.stub(J2, '2')
R3 = s1.place('R_V', 'R3', 256.54 + ox, 154.94)
T = P(256.54 + ox, 162.56)
s1.use(J2, '3'); s1.use(R3, '2')
s1.w(J2.p('3'), T)
s1.w(R3.p('2'), T)
s1.w(T, P(248.92 + ox, 162.56))
s1.glabel('FAN_TACH', P(248.92 + ox, 162.56), 'L')
s1.use(R3, '1')
s1.w(R3.p('1'), P(256.54 + ox, 147.32))
s1.pwr('3V3', P(256.54 + ox, 147.32), 'U')

Q1 = s1.place('NPN_EBC', 'Q1', 200.66 + ox, 182.88)
s1.use(Q1, 'C'); s1.use(J2, '4')
corner = P(Q1.p('C')[0], J2.p('4')[1])
s1.w(Q1.p('C'), corner, J2.p('4'))
s1.llabel('FAN_PWM', J2.p('4'), 'L')
s1.use(Q1, 'E')
s1.w(Q1.p('E'), P(Q1.p('E')[0], 190.5))
s1.pwr(GND, P(Q1.p('E')[0], 190.5), 'D')
R1 = s1.place('R_H', 'R1', 180.34 + ox, 182.88, ref_at=(0, -5.08, None), val_at=(0, -2.54, None))
R2 = s1.place('R_V', 'R2', 185.42 + ox, 187.96)
NB = R1.p('2')
assert NB == R2.p('1')
s1.use(R1, '2'); s1.use(R2, '1'); s1.use(Q1, 'B')
s1.w(NB, Q1.p('B'))
s1.llabel('Q1_BASE', Q1.p('B'), 'L')
s1.stub(R1, '1')
s1.use(R2, '2')
s1.w(R2.p('2'), P(185.42 + ox, 195.58))
s1.pwr(GND, P(185.42 + ox, 195.58), 'D')
C1 = s1.place('CP_V', 'C1', 276.86 + ox, 185.42)
s1.stub(C1, '+')
s1.stub(C1, '-')
s1.text('C1 close to J2', 276.86 + ox + 3.556, 190.5, 1.0, justify='left')

s1.note_block(20.32, 226.06, [
    'Adapter: RIVER FOX 12 V / 2 A, 5.5 x 2.1, centre-positive (check with a meter). D1 1N5822 blocks a reversed adapter (~0.4 V).',
    'F1 1 A 5x20 sits in a PCB holder with lid on the perfboard (no inline holder). SW1 KCD1-101 is the hardware stop for fan and 5 V rails.',
    'Set U2 to 5.00 V with a meter BEFORE connecting loads. Never connect 5V_AUX to the ESP32 VIN pin; the ESP32 runs from laptop USB.',
    'GPIO25 high = Q1 on = fan PWM low (duty inverted). 2N2222A (ALJ) pinout E-B-C: flat face toward you, legs down: E, B, C.',
    'PWR_FLAG marks where power enters through a passive part (adapter, fuse, diode, switch, shunt).'])
s1.finish()

# =========================================================================== SHEET 2
s2 = Sheet('02_Controller_Display_Force.kicad_sch', 'ESP32 controller, LCD, load cell and speed knob', 'A3', 3)
s2.heading('CONTROLLER - ESP32 DEVKIT V1 U1 (LAPTOP USB POWER)', 20.32, 35.56)
U1 = s2.place('ESP32_DEVKIT_V1_30', 'U1', 114.3, 99.06, show_part=True)
for pin in ('D34', 'D35', 'D32', 'D33', 'D25', 'D26', 'D27', 'D22', 'D21', 'D18', 'GND', '3V3'):
    s2.stub(U1, pin)
for pin in ('EN', 'VP', 'VN', 'D14', 'D12', 'D13', 'GND2', 'VIN', 'D23', 'TX0', 'RX0', 'D19', 'D5',
            'TX2', 'RX2', 'D4', 'D2', 'D15'):
    s2.nc(U1, pin)
vin = U1.p('VIN')
s2.text('VIN: leave open (never 5V_AUX)', vin[0] - 2.54, vin[1], 1.0, justify='right')
d18 = U1.p('D18')
s2.text('OPTIONAL', d18[0] + 2.54 + tw('SERVO_3V3') + 4.5, d18[1], 1.27, bold=True, justify='left', color=AMBER)
s2.use(U1, 'USB')
usb = U1.p('USB')
nu = P(usb[0] - 5.08, usb[1])
s2.w(usb, nu, P(usb[0] - 10.16, usb[1]))
s2.flag(nu, 'D')
s2.pwr('USB_5V', P(usb[0] - 10.16, usb[1]), 'L')

s2.heading('LEVEL SHIFTER U3 (I2C TO LCD, HX711 DT/SCK)', 205.74, 53.34)
U3 = s2.place('BSS138_4CH', 'U3', 243.84, 81.28, show_part=True)
for pin in ('LV1', 'LV2', 'LV', 'GND_LV', 'LV3', 'LV4', 'HV1', 'HV2', 'HV', 'GND_HV', 'HV3', 'HV4'):
    s2.stub(U3, pin)
s2.heading('LCD PULL-UPS R10 / R11 (DNP)', 284.48, 53.34)
for ref, x in (('R10', 287.02), ('R11', 317.5)):
    r = s2.place('R_V', ref, x, 76.2)
    s2.use(r, '1'); s2.use(r, '2')
    s2.w(r.p('1'), P(x, 63.5)); s2.pwr(PINS[(ref, '1')]['net'], P(x, 63.5), 'U')
    s2.w(r.p('2'), P(x, 88.9), P(x + 5.08, 88.9))
    s2.glabel(PINS[(ref, '2')]['net'], P(x + 5.08, 88.9), 'R')
s2.heading('LCD DS1', 345.44, 53.34)
DS1 = s2.place('LCD1602_I2C', 'DS1', 370.84, 76.2, show_part=True)
for pin in ('GND', 'VCC', 'SDA', 'SCL'):
    s2.stub(DS1, pin)

s2.heading('LOAD CELL LC1 AND HX711 U4', 205.74, 116.84)
U4 = s2.place('HX711_MODULE', 'U4', 246.38, 142.24, show_part=True)
for pin in ('GND', 'DT', 'SCK', 'VCC'):
    s2.stub(U4, pin)
s2.nc(U4, 'B-'); s2.nc(U4, 'B+')
LC1 = s2.place('LOAD_CELL_4W', 'LC1', 320.04, 137.16, show_part=True)
for hp, lp in (('E+', 'RED'), ('E-', 'BLK'), ('A-', 'WHT'), ('A+', 'GRN')):
    net = s2.use(U4, hp)
    s2.use(LC1, lp, net)
    s2.w(U4.p(hp), LC1.p(lp))
    s2.llabel(net, LC1.p(lp), 'L')

s2.heading('SPEED KNOB RV1 (OFF-AT-START INTERLOCK)', 20.32, 170.18)
RV1 = s2.place('POT_V', 'RV1', 50.8, 190.5)
s2.use(RV1, '3'); s2.use(RV1, '1'); s2.use(RV1, '2')
s2.w(RV1.p('3'), P(50.8, 182.88)); s2.pwr('3V3', P(50.8, 182.88), 'U')
s2.w(RV1.p('1'), P(50.8, 198.12)); s2.pwr(GND, P(50.8, 198.12), 'D')
W = P(66.04, 190.5)
C3 = s2.place('C_V', 'C3', 66.04, 194.31)
assert C3.p('1') == W
s2.use(C3, '1')
s2.w(RV1.p('2'), W)
s2.w(W, P(78.74, 190.5))
s2.glabel('POT_ADC', P(78.74, 190.5), 'R')
s2.stub(C3, '2')

s2.note_block(20.32, 226.06, [
    'ESP32 DevKit V1 30-pin (micro-USB, classic WROOM-32) is powered from laptop USB only.',
    'LCD JHD162A + MH PCF8574 backpack (0x27 or 0x3F) and the green HX711 run at 5 V; their logic passes through U3 ch 1-4.',
    'HX711 (inside the balance box) PD_SCK high time < 50 us. 1 kg load cell: red E+, black E-, green A+, white A-.',
    'Knob interlock: the fan stays off until RV1 has been turned to zero once after start-up.',
    'R10 / R11 4.7 k are DNP: the MH backpack already has pull-ups (fitting both would exceed the 3 mA I2C sink).'])
s2.finish()

# =========================================================================== SHEET 3
s3 = Sheet('03_Sensors.kicad_sch', 'I2C sensors and NTC temperature channels', 'A3', 4)
s3.heading('PRESSURE / TEMPERATURE - BMP280 #1 U5 (0x76)', 20.32, 30.48)
U5 = s3.place('BMP280_MODULE', 'U5', 66.04, 60.96, show_part=True)
for pin in ('VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'):
    s3.stub(U5, pin)
s3.heading('VIBRATION - MPU6050 U6 (ON FAN SADDLE)', 124.46, 30.48)
U6 = s3.place('MPU6050_MODULE', 'U6', 165.1, 66.04, show_part=True)
for pin in ('VCC', 'GND', 'SCL', 'SDA', 'AD0'):
    s3.stub(U6, pin)
for pin in ('XDA', 'XCL', 'INT'):
    s3.nc(U6, pin)

s3.heading('I2C PULL-UPS R4 / R5 (DNP)', 223.52, 30.48)
for ref, x in (('R4', 233.68), ('R5', 274.32)):
    r = s3.place('R_V', ref, x, 60.96)
    s3.use(r, '1'); s3.use(r, '2')
    s3.w(r.p('1'), P(x, 53.34)); s3.pwr('3V3', P(x, 53.34), 'U')
    net = PINS[(ref, '2')]['net']
    s3.w(r.p('2'), P(x, 71.12), P(x + 5.08, 71.12))
    s3.glabel(net, P(x + 5.08, 71.12), 'R')

s3.heading('AMBIENT NTC RT1 MF58 (ADC GPIO35)', 20.32, 116.84)
R6 = s3.place('R_V', 'R6', 50.8, 137.16)
RT1 = s3.place('RT_V', 'RT1', 50.8, 157.48)
C4 = s3.place('C_V', 'C4', 91.44, 157.48)
for part, pin in ((R6, '1'), (R6, '2'), (RT1, '1'), (RT1, '2'), (C4, '1')):
    s3.use(part, pin)
A_, B_ = P(50.8, 147.32), P(91.44, 147.32)
s3.w(R6.p('1'), P(50.8, 129.54)); s3.pwr('3V3', P(50.8, 129.54), 'U')
s3.w(R6.p('2'), A_, RT1.p('1'))
s3.w(A_, B_, C4.p('1'))
s3.w(B_, P(104.14, 147.32)); s3.glabel('NTC_AMB', P(104.14, 147.32), 'R')
s3.w(RT1.p('2'), P(50.8, 167.64)); s3.pwr(GND, P(50.8, 167.64), 'D')
s3.stub(C4, '2')

s3.heading('HEATED PROBE RT2 (ADC GPIO32)', 129.54, 116.84)
s3.box(124.46, 120.65, 251.46, 182.88, RED)
s3.text('HOLD - bead power rating unknown; do not fit until confirmed', 127, 180.34, 1.27, bold=True, color=RED)
R7 = s3.place('R_V', 'R7', 139.7, 137.16)
RT2 = s3.place('RT_V', 'RT2', 139.7, 157.48)
R8 = s3.place('R_H', 'R8', 172.72, 147.32, ref_at=(0, -6.35, None), val_at=(0, -3.81, None), status_at=(0, 3.175, None))
R9 = s3.place('R_V', 'R9', 195.58, 157.48)
C5 = s3.place('C_V', 'C5', 218.44, 157.48)
for part, pin in ((R7, '1'), (R7, '2'), (RT2, '1'), (RT2, '2'), (R8, '1'), (R8, '2'), (R9, '1'), (R9, '2'), (C5, '1')):
    s3.use(part, pin)
H_, N_, M_ = P(139.7, 147.32), P(195.58, 147.32), P(218.44, 147.32)
s3.w(R7.p('1'), P(139.7, 129.54)); s3.pwr('12V_SW', P(139.7, 129.54), 'U')
s3.w(R7.p('2'), H_, RT2.p('1'))
s3.w(H_, R8.p('1'))
s3.llabel('HEAT_NODE', R8.p('1'), 'L')
s3.w(R8.p('2'), N_, R9.p('1'))
s3.w(N_, M_, C5.p('1'))
s3.w(M_, P(231.14, 147.32)); s3.glabel('NTC_HEAT', P(231.14, 147.32), 'R')
s3.w(RT2.p('2'), P(139.7, 167.64)); s3.pwr(GND, P(139.7, 167.64), 'D')
s3.w(R9.p('2'), P(195.58, 167.64)); s3.pwr(GND, P(195.58, 167.64), 'D')
s3.stub(C5, '2')

# R3.2 airspeed pair: U10 = second BMP280 (0x77) in the sealed balance box, same I2C / 3V3 / GND nets as U5
s3.heading('AIRSPEED PAIR - BMP280 #2 U10 (0x77, BALANCE BOX)', 309.88, 30.48)
U10 = s3.place('BMP280_MODULE_0x77', 'U10', 355.6, 60.96, show_part=True)
for pin in ('VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'):
    s3.stub(U10, pin)
s3.text('In the sealed balance box: test-section static pressure through the Ø8 mm sting hole.', 309.88, 92.71, 1.0)
s3.text('CSB and SDO linked to VCC on the back pads = 0x77. dp = p_U5 - p_U10 gives the airspeed.', 309.88, 95.25, 1.0)

s3.note_block(20.32, 210.82, [
    'GY-BMP280 x2: U5 (settling-chamber pod) CSB-VCC + SDO-GND links (they cross: insulate one) = 0x76; '
    'U10 (balance box) CSB-VCC + SDO-VCC = 0x77.',
    'MPU6050 (GY-521) is OPTIONAL; AD0 is pulled low on the module (0x68, no wire). Bus also has INA219 0x40 and the LCD via U3.',
    'R4 / R5 are DNP: U3 (10 k) and the modules already pull the bus up. Fit 4.7 k only if an I2C scan fails.',
    'Open-NTC worst case at the GPIO32 ADC: 12 x 10 / (4.7 + 47 + 10) = 1.945 V (< 3.3 V).',
    'RT1 = HaiWang MF58 10 k, B = 3950 K (glass DO-35 axial). Measure R6 for calibration.'])
s3.finish()

# =========================================================================== SHEET 4
s4 = Sheet('04_Optional_Servo.kicad_sch', 'Optional SG90 servo interface', 'A4', 5)
s4.heading('OPTIONAL SG90 SERVO J4 - LM2596 U9 = OPTIONAL SG90 SUPPLY', 20.32, 30.48)
s4.box(17.78, 40.64, 228.6, 119.38, AMBER)
s4.text('OPTIONAL - fit U9 and J4 only if the SG90 is used', 20.32, 116.84, 1.27, bold=True, color=AMBER)
U9 = s4.place('LM2596_MODULE', 'U9', 76.2, 78.74, show_part=True)
for pin in ('IN+', 'IN-', 'OUT+', 'OUT-'):
    s4.stub(U9, pin)
s4.text('Set U9 to 5.0 V before connecting J4', 76.2, 96.52, 1.0, justify=None)
J4 = s4.place('SG90_SERVO', 'J4', 177.8, 76.2, show_part=True)
for pin in ('ORG', 'RED', 'BRN'):
    s4.stub(J4, pin)
s4.text('Signal straight from GPIO18 (3.3 V)', 165.1, 93.98, 1.0, justify='left')
s4.text('bench-check: 3.3 V signal is not guaranteed by the SG90 listing', 165.1, 96.52, 1.0, bold=True,
        justify='left', color=AMBER)

s4.note_block(20.32, 137.16, [
    'LM2596 U9 = optional SG90 supply (U2 = 5V_AUX; 2 bought) on switched 12 V: set 5.0 V BEFORE J4 is connected; its capacitors replace C2.',
    'Servo signal straight from GPIO18 (3.3 V, no level converter). Bench-check: 3.3 V is not guaranteed by the SG90 listing.',
    'Servo current returns to U9 OUT- only - never through the breadboard rails or the HX711 / load-cell wiring.',
    'Firmware drives GPIO18 LOW while the servo is disabled. SW1 also switches the servo supply off.'])
s4.finish()

# =========================================================================== checks
missing = [k for k, r in PINS.items() if k not in USED_PINS and not r['net'].startswith('(')]
if missing:
    raise SystemExit(f'CSV pins not drawn: {missing}')
drawn = {}
for sh in SHEETS:
    for key, names in sh.connectivity().items():
        drawn[key] = names
errors = []
for key, r in PINS.items():
    if r['net'].startswith('('):
        continue
    names = drawn.get(key, set())
    if names != {r['net']}:
        errors.append(f'{key}: drawn {sorted(names)} vs CSV {r["net"]}')
for net in LOCAL_NETS:
    if len(LABEL_SHEETS[net]) > 1:
        errors.append(f'local net {net} used on several sheets')
if errors:
    raise SystemExit('connectivity self-check failed:\n  ' + '\n  '.join(errors))
placed = {p.ref for sh in SHEETS for p in sh.parts}
if placed != set(REFS):
    raise SystemExit(f'refs placed vs CSV differ: {sorted(placed ^ set(REFS))}')

# =========================================================================== write
for sh in SHEETS:
    sh.write()

root_items = []
root_items.append(f'(text {q("ENR206 DESKTOP SUCTION WIND TUNNEL - ELECTRONICS (R3.2, FINAL PURCHASED PARTS + BMP280 #2 U10)")} '
                  f'(exclude_from_sim no) (at 20.32 27.94 0) '
                  f'{eff(2.54, "left bottom", bold=True)} (uuid "{U("rt")}"))')
CONTENTS = {
    1: 'J1 jack, F1 fuse (PCB 5x20 holder), D1 1N5822, SW1 KCD1-101, LM2596 U2 = 5V_AUX,\nU7 INA219, J2 fan header + FAN1, Q1/R1/R2 PWM driver, R3 tach pull-up, C1',
    2: 'U1 ESP32 DevKit V1, U3 level converter, R10/R11 (DNP), DS1 LCD + MH backpack,\nU4 HX711 + LC1 1 kg load cell, RV1 knob + C3',
    3: 'U5 + U10 BMP280 pair (0x76 / 0x77, airspeed), U6 MPU6050 (OPTIONAL), R4/R5 (DNP),\nR6/RT1 MF58/C4 ambient NTC, R7/RT2/R8/R9/C5 heated probe (HOLD)',
    4: 'LM2596 U9 = optional SG90 supply (5V_SERVO) and J4 SG90 (all OPTIONAL)'}
for i, sh in enumerate(SHEETS):
    x, y, w_, h_ = 25.4, 45.72 + i * 27.94, 101.6, 15.24
    root_items.append(f'(text {q(CONTENTS[i + 1])} (exclude_from_sim no) (at {f(x + 2.54)} {f(y + 3.81)} 0) '
                      f'{eff(1.27, "left top")} (uuid "{U("rt")}"))')
    root_items.append(
        f'(sheet (at {f(x)} {f(y)}) (size {f(w_)} {f(h_)}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
        f'(fields_autoplaced yes) (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid "{sh.block_uuid}") '
        f'(property "Sheetname" {q(sh.title)} (at {f(x)} {f(y - 0.7116)} 0) {eff(1.27, "left bottom")}) '
        f'(property "Sheetfile" {q(sh.fname)} (at {f(x)} {f(y + h_ + 0.5846)} 0) {eff(1.27, "left top")}) '
        f'(instances (project {q(PROJECT)} (path "/{ROOT_UUID}" (page {q(str(sh.page))})))))')
legend = ('Status shown beside each symbol:\n'
          'HOLD = do not build until confirmed (heated probe)\n'
          'DNP = do not populate (R4, R5, R10, R11)\n'
          'OPTIONAL = fit only if used (MPU6050, SG90 branch)')
root_items.append(f'(text {q(legend)} (exclude_from_sim no) (at 142.24 50.8 0) {eff(1.27, "left top")} (uuid "{U("rt")}"))')
bought = 'Purchased / owned parts used (R3.2, checked by build_circuit.py):\n' + '\n'.join(PURCHASE_LINES)
root_items.append(f'(text {q(bought)} (exclude_from_sim no) (at 142.24 68.58 0) {eff(1.0, "left top")} (uuid "{U("rt")}"))')
root_items.append(f'(text "NOTES" (exclude_from_sim no) (at 20.32 158.12 0) {eff(1.524, "left bottom", bold=True)} (uuid "{U("rt")}"))')
arch = ('1. 12 V adapter -> J1 -> F1 1 A (PCB holder) -> D1 1N5822 -> SW1 -> 12V_SW; INA219 measures fan power only.\n'
        '2. LM2596 U2 = 5V_AUX (LCD, HX711, converter HV); LM2596 U9 = optional SG90 supply (5V_SERVO). ESP32 on USB; common GND.\n'
        '3. 3.3 V devices run from the ESP32 3V3 pin. I2C on GPIO21 SDA / GPIO22 SCL.\n'
        '4. Same-name net labels and power symbols connect across all sheets.\n'
        '5. Master pin list: design/electrical_connections.csv (source of truth).')
root_items.append(f'(text {q(arch)} (exclude_from_sim no) (at 20.32 160.02 0) {eff(1.27, "left top")} (uuid "{U("rt")}"))')
root = (f'(kicad_sch (version {FILE_VERSION}) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") '
        f'(paper "A4") (title_block (title "Overview and sheet index") (date {q(DATE)}) (rev {q(REVISION)}) '
        f'(company {q(PROJECT_TITLE)}) (comment 1 {q(BREADBOARD_NOTE)}) '
        f'(comment 2 "Generated by build_circuit.py from design/electrical_connections.csv")) (lib_symbols) ' +
        '\n'.join(root_items) + ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n')
(HERE / f'{PROJECT}.kicad_sch').write_text(root, encoding='utf-8')

(HERE / 'ENR.kicad_sym').write_text(
    '(kicad_symbol_lib (version 20241209) (generator "build_circuit.py") (generator_version "9.0")\n' +
    '\n'.join(LIB[n].sexpr() for n in LIB) + ')\n', encoding='utf-8')
(HERE / 'sym-lib-table').write_text(
    '(sym_lib_table\n  (version 7)\n  (lib (name "ENR")(type "KiCad")(uri "${KIPRJMOD}/ENR.kicad_sym")(options "")'
    '(descr "ENR206 module and circuit symbols"))\n)\n', encoding='utf-8')
WKS = 'ENR206_drawing_sheet.kicad_wks'
(HERE / WKS).write_text('''(page_layout
  (setup (textsize 1.5 1.5) (linewidth 0.15) (textlinewidth 0.15)
    (left_margin 10) (right_margin 10) (top_margin 10) (bottom_margin 10))
  (rect (comment "rect around the title block") (linewidth 0.15) (start 110 31) (end 2 2))
  (rect (start 0 0 ltcorner) (end 0 0 rbcorner) (repeat 2) (incrx 2) (incry 2))
  (line (start 50 2 ltcorner) (end 50 0 ltcorner) (repeat 30) (incrx 50))
  (tbtext "1" (pos 25 1 ltcorner) (font (size 1.3 1.3)) (repeat 100) (incrx 50))
  (line (start 50 2 lbcorner) (end 50 0 lbcorner) (repeat 30) (incrx 50))
  (tbtext "1" (pos 25 1 lbcorner) (font (size 1.3 1.3)) (repeat 100) (incrx 50))
  (line (start 0 50 ltcorner) (end 2 50 ltcorner) (repeat 30) (incry 50))
  (tbtext "A" (pos 1 25 ltcorner) (font (size 1.3 1.3)) (justify center) (repeat 100) (incry 50))
  (line (start 0 50 rtcorner) (end 2 50 rtcorner) (repeat 30) (incry 50))
  (tbtext "A" (pos 1 25 rtcorner) (font (size 1.3 1.3)) (justify center) (repeat 100) (incry 50))
  (tbtext "%K" (comment "KiCad version") (pos 109 4.1))
  (tbtext "Id: %S/%N" (comment "Sheet id") (pos 24 4.1))
  (line (start 26 5.5) (end 26 2))
  (line (start 110 5.5) (end 2 5.5))
  (tbtext "Size: %Z" (comment "Paper format name") (pos 109 6.9))
  (tbtext "Date: %D" (pos 87 6.9))
  (line (start 90 8.5) (end 90 5.5))
  (line (start 110 8.5) (end 2 8.5))
  (tbtext "Rev: %R" (comment "Full-width revision row") (pos 109 10) (font bold))
  (line (start 110 11.5) (end 2 11.5))
  (tbtext "Title: %T" (pos 109 13.5) (font bold italic (size 2 2)))
  (line (start 110 15.5) (end 2 15.5))
  (tbtext "File: %F" (pos 109 17.1))
  (tbtext "Sheet: %P" (pos 109 19.9))
  (line (start 110 21.5) (end 2 21.5))
  (tbtext "%Y" (comment "Company name = project") (pos 109 23.1) (font bold))
  (tbtext "%C0" (comment "Comment 1") (pos 109 26.1))
  (tbtext "%C1" (comment "Comment 2") (pos 109 29.1))
)
''', encoding='utf-8')
pro = {'meta': {'filename': f'{PROJECT}.kicad_pro', 'version': 3},
       'erc': {'rule_severities': {   # KiCad ignores these four by default; run them as warnings
           'single_global_label': 'warning', 'four_way_junction': 'warning',
           'simulation_model_issue': 'warning', 'footprint_filter': 'warning'}},
       'schematic': {'legacy_lib_dir': '', 'legacy_lib_list': [], 'page_layout_descr_file': WKS},
       'sheets': [[ROOT_UUID, 'Root']] + [[sh.block_uuid, sh.title] for sh in SHEETS],
       'text_variables': {}}
(HERE / f'{PROJECT}.kicad_pro').write_text(json.dumps(pro, indent=2) + '\n', encoding='utf-8')

with (HERE / 'pin_netlist.csv').open('w', newline='', encoding='utf-8') as fh:
    wr = csv.writer(fh)
    wr.writerow(['sheet', 'ref', 'pin', 'pin_label', 'net', 'status'])
    sheet_of = {p.ref: sh.fname for sh in SHEETS for p in sh.parts}
    for (ref, pin), r in PINS.items():
        wr.writerow([sheet_of[ref], ref, pin, r['pin_label'], r['net'], r['status']])
print(f'{len(SHEETS)} child sheets + root written; {len(PINS)} CSV pin rows, {len(REFS)} refs; self-check OK')
