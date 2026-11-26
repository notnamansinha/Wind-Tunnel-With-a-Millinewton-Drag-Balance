"""ENR206 wiring guide - data model (R3.2: R3.1 final purchased parts + BMP280 #2 U10 for the airspeed pair).

Pin data (labels, functions, nets, status, notes) is read from
design/electrical_connections.csv, the source of truth.  This file only adds the
PHYSICAL layout: physical pin order of each module, which breadboard / perfboard
hole each leg goes into, and which wire joins which point.  validate() proves the
layout reproduces every CSV net exactly (no shorts, no opens).

R3.1 also gives every wire a STOCK item and a length (stock_of()), and checks the
wire stock that was actually bought (budget()): Dupont M-F 30 cm x40 and M-M 20 cm x40
(no F-F), a 140-piece 22 AWG solid U-kit, silicone 22 AWG red 2 m + black 2 m and a
1x40 header strip.  Lengths come from the cable routes in design/tunnel_spec.json
("cables") where one exists, otherwise from the CAD positions below (Manhattan path).

Wire numbers are stable: they are cited in other project documents, so a wire that is
no longer needed keeps its number as "not used" (RETIRED) and new wires are appended.

R3.2 adds U10 (second GY-BMP280 of the 2-pack, address 0x77) in the sealed balance box: W89-W92 (4 x 30 cm M-F
out through the M28 cable hole), W93 / W94 (CSB->VCC and SDO->VCC solder links on the module) and W95 = link L2
a26 -> a28 (SCL bus extended to column 28).  W34 (U5.SCL) moves from a26 to b28.  The first plan's link L1
(a25 -> a24) and the SDA holes b24 / c24 cannot be used: column 24 rows a-e lie under flat wire FJ1 (W17), so W35
stays in a25 and U10.SDA (W92) uses c36, on the SDA strip of U3 LV1 (joined to column 25 by W47).  U10 VCC / GND
(W89 / W90) go to the top rails at column 34: rail column 30 lies under the flat 4-hole rail bridges W19 / W20
(validate() now rejects any hole under a flat U-kit hop, as the R3.1 layout already respected).
"""
import csv
import json
import math
import os
import re
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
CSV_PATH = os.path.join(PROJ, 'design', 'electrical_connections.csv')
SPEC_PATH = os.path.join(PROJ, 'design', 'tunnel_spec.json')

SEVERITY = {'OK': 0, 'HOLD': 1, 'OPTIONAL': 2, 'DNP': 3}


# --------------------------------------------------------------------------- CSV
def _load_rows():
    with open(CSV_PATH, newline='', encoding='utf-8-sig') as f:
        return [{k.strip(): (v or '').strip() for k, v in r.items()} for r in csv.DictReader(f)]


ROWS = _load_rows()
PIN = OrderedDict()      # (ref, pin) -> csv row
PARTS = OrderedDict()    # ref -> summary
for _r in ROWS:
    _k = (_r['ref'], _r['pin'])
    assert _k not in PIN, 'duplicate pin in CSV: %s' % (_k,)
    PIN[_k] = _r
    _p = PARTS.setdefault(_r['ref'], dict(ref=_r['ref'], part=_r['part'], value=_r['value_or_model'],
                                          status=_r['status'], pins=[], notes=[]))
    _p['pins'].append(_r['pin'])
    if _r['notes']:
        _p['notes'].append((_r['pin_label'], _r['notes']))
for _p in PARTS.values():
    # Part status: HOLD if any pin is HOLD (the part waits on that); otherwise the status most of its pins have.
    # An OPTIONAL or DNP pin (e.g. the ESP32's optional GPIO18 servo pin) does not demote an OK part.
    _sts = [PIN[(_p['ref'], _q)]['status'] for _q in _p['pins']]
    _p['status'] = 'HOLD' if 'HOLD' in _sts else Counter(_sts).most_common(1)[0][0]

SPEC = json.load(open(SPEC_PATH, encoding='utf-8'))

# Short display names (presentation only)
SHORT = {
    'J1': 'DC jack', 'F1': '1 A fuse (PCB holder)', 'SW1': 'rocker switch', 'C1': '100 uF cap', 'U7': 'INA219',
    'J2': 'fan header', 'FAN1': 'fan', 'U2': 'LM2596 U2 (5V_AUX)', 'Q1': '2N2222A', 'R1': '1k', 'R2': '10k',
    'R3': '10k', 'U1': 'ESP32', 'U3': 'level converter', 'DS1': 'LCD', 'RV1': 'speed knob',
    'C3': '100 nF', 'U4': 'HX711', 'LC1': 'load cell', 'U5': 'BMP280 #1', 'U10': 'BMP280 #2', 'U6': 'MPU6050',
    'R4': '4.7k DNP', 'R5': '4.7k DNP', 'R10': '4.7k DNP', 'R11': '4.7k DNP', 'R6': '10k', 'RT1': 'ambient NTC', 'C4': '100 nF',
    'R7': '4.7k', 'RT2': 'heated NTC', 'R8': '47k', 'R9': '10k', 'C5': '100 nF',
    'U9': 'LM2596 U9 (SG90 supply)', 'J4': 'SG90 servo', 'D1': '1N5822 diode',
}

NET_DESC = {
    '12V_RAW': '12 V from adapter (before fuse)', '12V_FUSED': '12 V after the 1 A fuse',
    '12V_PROT': '12 V after D1 (to the switch)',
    '12V_SW': 'Switched 12 V', '12V_FAN': '12 V to fan through INA219 shunt', 'GND': 'Common ground',
    '3V3': '3.3 V from ESP32 regulator', '5V_AUX': '5 V auxiliary rail from LM2596 U2',
    '5V_SERVO': 'Servo 5 V from LM2596 U9 (optional SG90 supply)',
    'USB_5V': 'Power + serial from laptop', 'I2C_SDA_3V3': 'I2C data, 3.3 V side',
    'I2C_SCL_3V3': 'I2C clock, 3.3 V side', 'LCD_SDA_5V': 'LCD I2C data, 5 V side',
    'LCD_SCL_5V': 'LCD I2C clock, 5 V side', 'HX_DT_3V3': 'HX711 data, 3.3 V side',
    'HX_SCK_3V3': 'HX711 clock, 3.3 V side', 'HX_DT_5V': 'HX711 data, 5 V side',
    'HX_SCK_5V': 'HX711 clock, 5 V side', 'ESP_PWM': 'Fan PWM from GPIO25 to R1',
    'Q1_BASE': 'Q1 base drive', 'FAN_PWM': 'Fan PWM input (Q1 pulls it low)',
    'FAN_TACH': 'Fan tach pulses to GPIO27', 'POT_ADC': 'Knob voltage to GPIO34',
    'NTC_AMB': 'Ambient NTC voltage to GPIO35', 'HEAT_NODE': 'Heated bead node - up to 12 V, never to a GPIO',
    'NTC_HEAT': 'Heated-probe divided voltage to GPIO32', 'SERVO_3V3': 'Servo signal from GPIO18 (3.3 V, direct)',
    'CELL_E+': 'Bridge excitation +', 'CELL_E-': 'Bridge excitation -',
    'CELL_A+': 'Bridge signal +', 'CELL_A-': 'Bridge signal -', '(J2)': 'Fan plug onto J2',
}

NET_COLOUR = {
    '12V_RAW': 'red', '12V_FUSED': 'red', '12V_PROT': 'red', '12V_SW': 'red', '12V_FAN': 'red', '5V_AUX': 'orange',
    '5V_SERVO': 'orange',
    '3V3': 'white', 'GND': 'black', 'ESP_PWM': 'yellow', 'FAN_PWM': 'yellow', 'FAN_TACH': 'yellow',
    'I2C_SDA_3V3': 'blue', 'LCD_SDA_5V': 'blue', 'I2C_SCL_3V3': 'green', 'LCD_SCL_5V': 'green',
    'HX_DT_3V3': 'purple', 'HX_SCK_3V3': 'purple', 'HX_DT_5V': 'purple', 'HX_SCK_5V': 'purple',
    'POT_ADC': 'grey', 'NTC_AMB': 'grey', 'NTC_HEAT': 'grey', 'HEAT_NODE': 'grey',
    'CELL_E+': 'brown', 'CELL_E-': 'brown', 'CELL_A+': 'brown', 'CELL_A-': 'brown',
    'SERVO_3V3': 'yellow', 'USB_5V': 'usb', 'Q1_BASE': 'grey',
}

# ------------------------------------------------------------- physical pin order
# Entries are CSV pin ids; 'x:LABEL' = a physical pin that the CSV does not use.
ESP_TOP = ['x:VIN', 'GND', 'x:D13', 'x:D12', 'x:D14', 'D27', 'D26', 'D25', 'D33', 'D32', 'D35', 'D34',
           'x:VN', 'x:VP', 'x:EN']                     # breadboard row b, columns 6..20
ESP_BOT = ['3V3', 'x:GND', 'x:D15', 'x:D2', 'x:D4', 'x:RX2', 'x:TX2', 'x:D5', 'D18', 'x:D19', 'D21',
           'x:RX0', 'x:TX0', 'D22', 'x:D23']           # breadboard row j, columns 6..20
ESP_COL0 = 6
U3_COL0 = 36
U3_HV_ROW_ALT = 'h'           # HV row for a converter whose two pin rows are 0.5 in apart (row g = 0.4 in)

FOOTPRINT = {
    'J1': [('Screw terminals', ['1', '2'])],
    'F1': [('PCB holder pins, perfboard B3 / B12 (either way round)', ['1', '2'])],
    'SW1': [('Tabs (SPST, either way round)', ['1', '2'])],
    'C1': [('Leads - observe polarity', ['+', '-'])],
    'U7': [('Header + screw terminal (follow silkscreen)', ['VCC', 'GND', 'SCL', 'SDA', 'VIN-', 'VIN+'])],
    'J2': [('1 x 4 male header', ['1', '2', '3', '4'])],
    'FAN1': [('Fan 4-pin plug (keyed)', ['1-4/1', '1-4/2', '1-4/3', '1-4/4'])],
    'U2': [('Input pads', ['IN+', 'IN-']), ('Output pads', ['OUT+', 'OUT-'])],
    'U9': [('Input pads', ['IN+', 'IN-']), ('Output pads', ['OUT+', 'OUT-'])],
    'Q1': [('TO-92 (ALJ 2N2222A, E-B-C): flat face toward you, legs down', ['E', 'B', 'C'])],
    'U1': [('Top header - breadboard row b, cols 6-20', ESP_TOP),
           ('Bottom header - breadboard row j, cols 6-20', ESP_BOT),
           ('Connector', ['USB'])],
    'U3': [('LV side (3.3 V) - row e, cols 36-41', ['LV1', 'LV2', 'LV', 'GND_LV', 'LV3', 'LV4']),
           ('HV side (5 V) - row g (rows 0.4 in apart) or row h (0.5 in apart)',
            ['HV1', 'HV2', 'HV', 'GND_HV', 'HV3', 'HV4'])],
    'DS1': [('I2C backpack header', ['GND', 'VCC', 'SDA', 'SCL'])],
    'RV1': [('Pins, shaft toward you', ['1', '2', '3'])],
    'U4': [('Logic header (male pins)', ['VCC', 'SCK', 'DT', 'GND']),
           ('Bridge pads', ['E+', 'E-', 'A-', 'A+', 'x:B-', 'x:B+'])],
    'LC1': [('Cell leads', ['RED', 'BLK', 'GRN', 'WHT'])],
    'U5': [('Header', ['VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'])],
    'U10': [('Header', ['VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'])],
    'U6': [('Header', ['VCC', 'GND', 'SCL', 'SDA', 'x:XDA', 'x:XCL', 'AD0', 'x:INT'])],
    'J4': [('Servo plug (onto a 1 x 3 header on the perfboard)', ['BRN', 'RED', 'ORG'])],
    'D1': [('Leads - band = cathode (K)', ['A', 'K'])],
}
for _ref, _p in PARTS.items():
    FOOTPRINT.setdefault(_ref, [('', list(_p['pins']))])

# extra (non-CSV) physical pins: (net it sits on, note)
XINFO = {
    ('U1', 'x:VIN'): ('', 'Leave EMPTY - never connect 5V_AUX here'),
    ('U1', 'x:GND'): ('GND', 'Second GND pin - not needed'),
    ('U4', 'x:B-'): ('', 'Channel B - not used'), ('U4', 'x:B+'): ('', 'Channel B - not used'),
    ('U6', 'x:INT'): ('', 'Interrupt - not used'),
    ('U6', 'x:XDA'): ('', 'Aux I2C - not used'), ('U6', 'x:XCL'): ('', 'Aux I2C - not used'),
}

# connections made INSIDE a module (no wire): (endpoint, endpoint, explanation)
INTERNAL = [
    ('U2.IN-', 'U2.OUT-', 'IN- and OUT- are the same copper on the LM2596 module'),
    ('U9.IN-', 'U9.OUT-', 'IN- and OUT- are the same copper on the LM2596 module'),
    ('U6.AD0', 'U6.GND', 'GY-521 pulls AD0 low on the module (address 0x68) - no wire, W46 not used'),
]


def xinfo(ref, pin):
    return XINFO.get((ref, pin), ('', 'not used'))


def fan_lead_colour(n):
    """Fan lead colour, parsed from the J2 'function' text in the CSV, e.g. '(green)'."""
    m = re.search(r'\(([a-z]+)[^)]*\)', PIN[('J2', str(n))]['function'])
    return m.group(1) if m else ''


def pin_label(ref, pin):
    if pin.startswith('x:'):
        return pin[2:]
    if ref == 'FAN1':
        n = pin.split('/')[1]
        return 'lead %s (%s)' % (n, fan_lead_colour(n))
    return PIN[(ref, pin)]['pin_label']


def csv_key(ep):
    """(ref, csv pin) of a module-pin endpoint, else None."""
    if ':' in ep.split('.')[0]:
        return None
    ref, pin = ep.split('.', 1)
    if pin.startswith('x:'):
        return None
    return (ref, pin.split('/')[0])


# ------------------------------------------------------------------ breadboard
ROWS_TOP, ROWS_BOT = 'abcde', 'fghij'
NCOLS = 63
RAIL_BREAK = 31                      # rails assumed split between col 31 and 32
RAIL_COLS = [c for c in range(2, 61) if (c - 2) % 6 != 5]   # 50 holes, groups of 5
RAILS = ['TOP-GND', 'TOP-3V3', 'BOT-5V', 'BOT-GND']        # outer, inner, inner, outer
RAIL_NET = {'TOP-GND': 'GND', 'TOP-3V3': '3V3', 'BOT-5V': '5V_AUX', 'BOT-GND': 'GND'}
RAIL_TEXT = {'TOP-GND': 'Top rail GND (-)', 'TOP-3V3': 'Top rail 3V3 (+)',
             'BOT-5V': 'Bottom rail 5V (+)', 'BOT-GND': 'Bottom rail GND (-)'}
RAIL_SHORT = {'TOP-GND': 'top GND rail', 'TOP-3V3': 'top 3V3 rail', 'BOT-5V': 'bottom 5V rail',
              'BOT-GND': 'bottom GND rail'}
STRIP_NAME = {'T25': 'SDA bus', 'T26': 'SCL bus', 'T27': 'servo signal node', 'T28': 'SCL bus (via L2)'}
# row positions in hole pitches from the board edge (same numbers as the drawing in wg_layout.py)
BB_ROW_OFF = {'TOP-GND': 1.6, 'TOP-3V3': 2.6, 'a': 4.4, 'b': 5.4, 'c': 6.4, 'd': 7.4, 'e': 8.4,
              'f': 11.4, 'g': 12.4, 'h': 13.4, 'i': 14.4, 'j': 15.4, 'BOT-5V': 17.4, 'BOT-GND': 18.4}


def bb_parse(h):
    if '@' in h:
        rail, col = h.split('@')
        return 'rail', rail, int(col)
    return 'hole', h[0], int(h[1:])


def bb_node(h):
    t, r, c = bb_parse(h)
    if t == 'rail':
        return 'BB:%s:%s' % (r, 'L' if c <= RAIL_BREAK else 'R')
    return 'BB:%s%d' % ('T' if r in ROWS_TOP else 'B', c)


# ------------------------------------------------------------------- perfboard
PB_ROWS = 'ABCDEFGHIJKLMNOPQR'       # 18 rows x 24 cols (46 x 61 mm of holes) on the bought 50 x 70 mm board
PB_NCOLS = 24
PB_TRACKS = OrderedDict([            # solder-bridge tracks; name = the net it must carry
    ('12V_RAW', ['B1', 'B2', 'B3']),                                   # J1 + lead -> fuse-holder pin B3
    ('12V_FUSED', ['%s12' % r for r in 'BCDEF']),                      # fuse-holder pin B12 -> D1 anode F12
    ('12V_PROT', ['F4', 'F5', 'F6']),                                  # D1 cathode F6 -> SW1 COM lead F4
    ('12V_SW', ['H%d' % c for c in range(1, 17)] + ['%s15' % r for r in 'BCDEFG']
     + ['%s1' % r for r in 'IJKLMNOPQ']),
    ('GND', ['R%d' % c for c in range(2, 25)] + ['%s17' % r for r in 'BCDEFGHIJKLMNOPQ']
     + ['%s19' % r for r in 'FGHIJKLMNOPQ'] + ['E19']),
    ('HEAT_NODE', ['L%d' % c for c in range(8, 13)]),
    ('NTC_HEAT', ['P%d' % c for c in range(12, 16)] + ['Q15']),
    ('12V_FAN', ['%s20' % r for r in 'ABCDE']),
    ('FAN_TACH', ['%s21' % r for r in 'EFGH'] + ['H%d' % c for c in range(22, 25)]),
    ('FAN_PWM', ['%s22' % r for r in 'EFG'] + ['G%d' % c for c in range(23, 25)]),
    ('SERVO_GND', ['%s22' % r for r in 'MNOP'] + ['P23', 'P24']),
    ('SERVO_5V_PWR', ['%s23' % r for r in 'MNO'] + ['O24']),
    ('SERVO_SIG', ['M24', 'N24']),
])
PB_TRACK_NET = {'SERVO_GND': 'GND', 'SERVO_5V_PWR': '5V_SERVO', 'SERVO_SIG': 'SERVO_3V3'}
PB_TRACK_OF = {h: t for t, hs in PB_TRACKS.items() for h in hs}


def _pb_rect(r0, r1, c0, c1):
    return {'%s%d' % (r, c) for r in PB_ROWS[PB_ROWS.index(r0):PB_ROWS.index(r1) + 1] for c in range(c0, c1 + 1)}


# holes under part bodies on the component side (legs / wire ends may not go there; tracks underneath are fine)
PB_BODY = OrderedDict([
    ('F1', _pb_rect('A', 'C', 3, 12) - {'B3', 'B12'}),     # 27 x 9.5 mm holder body, pins B3 / B12 (9 holes apart)
    ('D1', _pb_rect('F', 'F', 7, 11)),                      # 1N5822 body (9.5 mm) between F6 and F12
    ('R7', _pb_rect('I', 'K', 8, 8)), ('R8', _pb_rect('M', 'O', 12, 12)),
])
PB_COVERED = {h: ref for ref, hs in PB_BODY.items() for h in hs}


def pb_node(h):
    return 'PB:' + PB_TRACK_OF.get(h, h)


def node_of(ep):
    if ep.startswith('BB:'):
        return bb_node(ep[3:])
    if ep.startswith('PB:'):
        return pb_node(ep[3:])
    if ep.startswith('EXT:'):
        return ep
    ref, pin = ep.split('.', 1)
    if pin.startswith('x:'):
        return 'X:' + ep
    if '/' in pin:
        return 'S:' + ep
    return 'P:' + ep


# ------------------------------------------------------------------ placements
PLACE = []   # (endpoint, board, hole)


def place(ref, board, pairs):
    for pin, hole in pairs:
        PLACE.append(('%s.%s' % (ref, pin), board, hole))


place('U1', 'BB', [(p, 'b%d' % (ESP_COL0 + i)) for i, p in enumerate(ESP_TOP)])
place('U1', 'BB', [(p, 'j%d' % (ESP_COL0 + i)) for i, p in enumerate(ESP_BOT)])
place('U3', 'BB', [(p, 'e%d' % (U3_COL0 + i)) for i, p in enumerate(FOOTPRINT['U3'][0][1])])
place('U3', 'BB', [(p, 'g%d' % (U3_COL0 + i)) for i, p in enumerate(FOOTPRINT['U3'][1][1])])
place('R1', 'BB', [('1', 'b43'), ('2', 'b47')])
place('Q1', 'BB', [('E', 'c46'), ('B', 'c47'), ('C', 'c48')])
place('R2', 'BB', [('1', 'a47'), ('2', 'TOP-GND@47')])
place('R3', 'BB', [('1', 'TOP-3V3@50'), ('2', 'a50')])
place('C3', 'BB', [('1', 'a53'), ('2', 'TOP-GND@53')])
place('R6', 'BB', [('1', 'TOP-3V3@56'), ('2', 'a56')])
place('C4', 'BB', [('1', 'b56'), ('2', 'TOP-GND@57')])
place('R9', 'BB', [('1', 'a59'), ('2', 'TOP-GND@59')])
place('C5', 'BB', [('1', 'b59'), ('2', 'TOP-GND@60')])
place('R4', 'BB', [('1', 'TOP-3V3@35'), ('2', 'a36')])
place('R5', 'BB', [('1', 'TOP-3V3@36'), ('2', 'a37')])
place('R10', 'BB', [('1', 'BOT-5V@34'), ('2', 'j36')])
place('R11', 'BB', [('1', 'BOT-5V@36'), ('2', 'j37')])
# 12 V perfboard
place('F1', 'PB', [('1', 'B3'), ('2', 'B12')])
place('D1', 'PB', [('A', 'F12'), ('K', 'F6')])
place('C1', 'PB', [('+', 'H16'), ('-', 'H17')])
place('R7', 'PB', [('1', 'H8'), ('2', 'L8')])
place('R8', 'PB', [('1', 'L12'), ('2', 'P12')])
place('J2', 'PB', [('1', 'E19'), ('2', 'E20'), ('3', 'E21'), ('4', 'E22')])
place('J4', 'PB', [('BRN', 'M22'), ('RED', 'M23'), ('ORG', 'M24')])

# ESP32 / module bodies that cover breadboard holes (cannot be used)
COVERED = set()
for _c in range(3, 24):
    for _r in 'cdefghi':
        COVERED.add('%s%d' % (_r, _c))
for _c in range(U3_COL0, U3_COL0 + 6):
    COVERED.add('f%d' % _c)
U3_ALT_HOLES = ['%s%d' % (r, c) for r in ('g', U3_HV_ROW_ALT) for c in range(U3_COL0, U3_COL0 + 6)]

# ----------------------------------------------------------------------- wires
G_POWER = '12 V power path'
G_RAIL = 'Breadboard rails and ESP32 power'
G_FAN = 'Fan driver and tach'
G_I2C = 'I2C bus and 3.3 V sensors'
G_U3 = 'Level converter U3'
G_LCD = 'LCD (5 V side)'
G_HX = 'HX711 and load cell'
G_KNOB = 'Speed knob'
G_NTC = 'Ambient NTC'
G_HEAT = 'Heated probe (HOLD)'
G_SERVO = 'Optional servo'
G_AIR = 'BMP280 #2 (U10, 0x77) - airspeed pair, R3.2'
GROUPS = [G_POWER, G_RAIL, G_FAN, G_I2C, G_U3, G_LCD, G_HX, G_KNOB, G_NTC, G_HEAT, G_SERVO, G_AIR]

WIRES = []


def W(num, group, frm, to, kind='jumper', colour=None, purpose=None, status=None, alias='', path=None, note=''):
    WIRES.append(dict(num=num, group=group, frm=frm, to=to, kind=kind, colour=colour, purpose=purpose,
                      status=status, alias=alias, path=path, note=note))


# Numbers that are no longer used keep their slot (other documents cite W numbers).
RETIRED = OrderedDict([
    (2, (G_POWER, 'not used - was the inline-holder lead F1 OUT -> perfboard; F1 now sits in a PCB holder on the perfboard')),
    (46, (G_I2C, 'not used - was the MPU6050 AD0-GND link; the GY-521 pulls AD0 low on the module (0x68)')),
    (79, (G_SERVO, 'not used - was servo node -> U8 LV1 (second level converter not bought)')),
    (80, (G_SERVO, 'not used - was U8 LV -> 3V3 rail (U8 not bought)')),
    (81, (G_SERVO, 'not used - was U8 GND (LV side) (U8 not bought)')),
    (82, (G_SERVO, 'not used - was U8 GND (HV side) (U8 not bought)')),
    (83, (G_SERVO, 'not used - was U8 HV -> 5V rail (U8 not bought)')),
])

# 12 V power path (12 V never enters the breadboard)
W(1, G_POWER, 'J1.1', 'PB:B1', 'lead', purpose='12 V adapter positive to the fuse holder (12V_RAW track B1-B3)')
W(3, G_POWER, 'PB:F4', 'SW1.1', 'lead')
W(4, G_POWER, 'SW1.2', 'PB:H2', 'lead')
W(5, G_POWER, 'PB:B15', 'U7.VIN+', 'lead', note='INA219 screw terminal VIN+')
W(6, G_POWER, 'PB:Q1', 'U2.IN+', 'lead')
W(7, G_POWER, 'U7.VIN-', 'PB:A20', 'lead', note='INA219 screw terminal VIN-')
W(8, G_POWER, 'J1.2', 'PB:R2', 'lead')
W(9, G_POWER, 'PB:R4', 'U2.IN-', 'lead')
for _n in (1, 2, 3, 4):
    W(9 + _n, G_POWER, 'FAN1.1-4/%d' % _n, 'J2.%d' % _n, 'plug', colour='fan',
      purpose='Fan plug pin %d (%s lead) onto J2' % (_n, fan_lead_colour(_n)))
# breadboard rails
W(14, G_RAIL, 'U1.USB', 'EXT:Laptop USB port', 'cable', purpose='ESP32 power + serial (USB only)')
W(15, G_RAIL, 'U2.OUT+', 'BB:BOT-5V@46', 'lead')
W(16, G_RAIL, 'U2.OUT-', 'BB:BOT-GND@46', 'lead')
W(17, G_RAIL, 'BB:f6', 'BB:TOP-3V3@24', 'flat', alias='FJ1',
  path=[('f', 6), ('f', 24), ('rail', 24)], note='Flat wire laid BEFORE the ESP32: row f to col 24, then up')
W(18, G_RAIL, 'BB:a7', 'BB:TOP-GND@8')
for _i, _r in enumerate(RAILS):
    W(19 + _i, G_RAIL, 'BB:%s@29' % _r, 'BB:%s@33' % _r, purpose='Bridge over the mid-board rail break (fit always)')
W(23, G_RAIL, 'BB:TOP-GND@42', 'BB:BOT-GND@42', purpose='Joins top and bottom GND rails')

# fan driver and tach
W(24, G_FAN, 'BB:a13', 'BB:c43')
W(25, G_FAN, 'BB:a46', 'BB:TOP-GND@46', purpose='Q1 emitter to ground')
W(26, G_FAN, 'PB:G24', 'BB:a48', 'lead', purpose='Fan PWM input to Q1 collector')
W(27, G_FAN, 'PB:H24', 'BB:c50', 'lead', purpose='Fan tach to R3 pull-up / GPIO27')
W(28, G_FAN, 'PB:R24', 'BB:BOT-GND@44', 'lead', purpose='Ground reference for fan PWM/tach - run it with them')
W(29, G_FAN, 'BB:a11', 'BB:b50')

# I2C bus and 3.3 V sensors
W(30, G_I2C, 'BB:g16', 'BB:e25', 'flat', alias='FJ2', path=[('g', 16), ('g', 25), ('e', 25)],
  note='Flat wire laid BEFORE the ESP32: row g to col 25, then up')
W(31, G_I2C, 'BB:h19', 'BB:e26', 'flat', alias='FJ3', path=[('h', 19), ('h', 26), ('e', 26)],
  note='Flat wire laid BEFORE the ESP32: row h to col 26, then up')
W(32, G_I2C, 'U5.VCC', 'BB:TOP-3V3@26', 'lead')
W(33, G_I2C, 'U5.GND', 'BB:TOP-GND@26', 'lead')
W(34, G_I2C, 'U5.SCL', 'BB:b28', 'lead', note='R3.2: moved from a26 (a26 now holds link L2 = W95)')
W(35, G_I2C, 'U5.SDA', 'BB:a25', 'lead')
W(36, G_I2C, 'U5.CSB', 'U5.VCC', 'link', note='Solder on the back pads; raise / insulate this link (it crosses W37)')
W(37, G_I2C, 'U5.SDO', 'U5.GND', 'link', note='Solder on the back pads (address 0x76); crosses W36')
W(38, G_I2C, 'U7.VCC', 'BB:TOP-3V3@27', 'lead')
W(39, G_I2C, 'U7.GND', 'BB:TOP-GND@27', 'lead')
W(40, G_I2C, 'U7.SCL', 'BB:b26', 'lead')
W(41, G_I2C, 'U7.SDA', 'BB:b25', 'lead')
W(42, G_I2C, 'U6.VCC', 'BB:TOP-3V3@28', 'lead')
W(43, G_I2C, 'U6.GND', 'BB:TOP-GND@28', 'lead')
W(44, G_I2C, 'U6.SCL', 'BB:c26', 'lead')
W(45, G_I2C, 'U6.SDA', 'BB:c25', 'lead')

# level converter U3 (LV pins row e; HV pins row g or h - only rows a-d and i-j are used for wires here)
W(47, G_U3, 'BB:d25', 'BB:d36')
W(48, G_U3, 'BB:d26', 'BB:d37')
W(49, G_U3, 'BB:d38', 'BB:TOP-3V3@38')
W(50, G_U3, 'BB:d39', 'BB:TOP-GND@39')
W(51, G_U3, 'BB:j38', 'BB:BOT-5V@38')
W(52, G_U3, 'BB:j39', 'BB:BOT-GND@39')

# LCD
W(53, G_LCD, 'DS1.GND', 'BB:BOT-GND@35', 'lead')
W(54, G_LCD, 'DS1.VCC', 'BB:BOT-5V@35', 'lead')
W(55, G_LCD, 'DS1.SDA', 'BB:i36', 'lead')
W(56, G_LCD, 'DS1.SCL', 'BB:i37', 'lead')

# HX711 + load cell (HX711 inside the sealed balance box; leads out through the M28 cable hole)
W(57, G_HX, 'BB:a14', 'BB:d40')
W(58, G_HX, 'BB:a12', 'BB:d41')
W(59, G_HX, 'U4.GND', 'BB:BOT-GND@40', 'lead')
W(60, G_HX, 'U4.DT', 'BB:i40', 'lead')
W(61, G_HX, 'U4.SCK', 'BB:i41', 'lead')
W(62, G_HX, 'U4.VCC', 'BB:BOT-5V@40', 'lead')
for _i, (_c, _p) in enumerate((('RED', 'E+'), ('BLK', 'E-'), ('GRN', 'A+'), ('WHT', 'A-'))):
    W(63 + _i, G_HX, 'LC1.%s' % _c, 'U4.%s' % _p, 'cell', colour='brown')

# knob
W(67, G_KNOB, 'BB:a17', 'BB:b53')
W(68, G_KNOB, 'RV1.1', 'BB:TOP-GND@54', 'lead')
W(69, G_KNOB, 'RV1.2', 'BB:c53', 'lead')
W(70, G_KNOB, 'RV1.3', 'BB:TOP-3V3@54', 'lead')

# ambient NTC
W(71, G_NTC, 'BB:a16', 'BB:c56')
W(72, G_NTC, 'RT1.1', 'BB:d56', 'lead')
W(73, G_NTC, 'RT1.2', 'BB:TOP-GND@58', 'lead')

# heated probe (HOLD - do not fit until the bead power rating is confirmed)
W(74, G_HEAT, 'BB:a15', 'BB:c59')
W(75, G_HEAT, 'PB:Q15', 'BB:d59', 'lead', purpose='Divided heated-probe voltage to R9/C5 and GPIO32')
W(76, G_HEAT, 'RT2.1', 'PB:L10', 'lead')
W(77, G_HEAT, 'RT2.2', 'PB:R10', 'lead')

# optional servo: own LM2596 (U9) on switched 12 V, signal straight from GPIO18
W(78, G_SERVO, 'BB:i14', 'BB:e27', 'flat', alias='FJ4', path=[('i', 14), ('i', 27), ('e', 27)],
  note='Optional flat wire laid BEFORE the ESP32: row i to col 27, then up')
W(84, G_SERVO, 'U9.OUT+', 'PB:O24', 'lead', purpose='Servo +5 V from U9 OUT+ (twisted pair with the next wire)')
W(85, G_SERVO, 'U9.OUT-', 'PB:P24', 'lead', purpose='Servo ground back to U9 OUT- (twisted pair)')
W(86, G_SERVO, 'BB:d27', 'PB:N24', 'lead', purpose='Servo signal: GPIO18 (3.3 V) straight to the J4 header')
W(87, G_SERVO, 'U2.IN+', 'U9.IN+', 'lead', purpose='U9 input: second wire on the U2 IN+ pad (switched 12 V)')
W(88, G_SERVO, 'U2.IN-', 'U9.IN-', 'lead', purpose='U9 input ground: second wire on the U2 IN- pad')

# R3.2: BMP280 #2 (U10, 0x77) foam-taped inside the +Y balance-box wall M28, above its cable hole; its 4 leads leave
# through the M28 cable hole with the HX711 leads.  Column 24 (a-e) lies under FJ1, so the SDA lead uses c36 (SDA via W47);
# rail column 30 lies under the flat rail bridges W19 / W20, so VCC / GND use rail column 34.
W(89, G_AIR, 'U10.VCC', 'BB:TOP-3V3@34', 'lead', note='out through the M28 cable hole with the HX711 leads; Blu-Tack seal')
W(90, G_AIR, 'U10.GND', 'BB:TOP-GND@34', 'lead', note='out through the M28 cable hole with the HX711 leads')
W(91, G_AIR, 'U10.SCL', 'BB:c28', 'lead', note='SCL bus on column 28 (link L2 = W95)')
W(92, G_AIR, 'U10.SDA', 'BB:c36', 'lead', note='SDA strip of U3 LV1, joined to column 25 by W47 (column 24 lies under FJ1)')
W(93, G_AIR, 'U10.CSB', 'U10.VCC', 'link', note='Solder on the back pads (I2C mode); runs beside W94, no crossing')
W(94, G_AIR, 'U10.SDO', 'U10.VCC', 'link', note='Solder on the back pads: SDO high = address 0x77 (U5: SDO-GND = 0x76)')
W(95, G_AIR, 'BB:a26', 'BB:a28', alias='L2', purpose='SCL bus extension: column 26 -> column 28 (hops over a27)',
  note='U-kit link; makes room for W34 (b28) and W91 (c28)')

GROUP_STATUS = {G_HEAT: 'HOLD', G_SERVO: 'OPTIONAL'}

WIRES.sort(key=lambda w: w['num'])
for _w in WIRES:
    _w['id'] = 'W%02d' % _w['num']
WIRE_BY_ID = {w['id']: w for w in WIRES}
MAX_NUM = max(w['num'] for w in WIRES)


def wire_rows():
    """Every wire number in order: ('wire', w) or ('retired', dict(id, num, group, reason))."""
    out = []
    for n in range(1, MAX_NUM + 1):
        w = WIRE_BY_ID.get('W%02d' % n)
        if w:
            out.append(('wire', w))
        else:
            g, why = RETIRED[n]
            out.append(('retired', dict(id='W%02d' % n, num=n, group=g, reason=why)))
    return out


def wid(ep):
    """Id of the first wire that has this endpoint."""
    for w in WIRES:
        if ep in (w['frm'], w['to']):
            return w['id']
    return '?'


def wids_where(pred):
    return [w['id'] for w in WIRES if pred(w)]


# ---------------------------------------------------------------- connectivity
class _UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


UF = _UF()
for _ep, _b, _h in PLACE:
    UF.union(node_of(_ep), node_of('%s:%s' % (_b, _h)))
for _w in WIRES:
    UF.union(node_of(_w['frm']), node_of(_w['to']))
for _a, _b, _t in INTERNAL:
    UF.union(node_of(_a), node_of(_b))
MEMBERS = defaultdict(list)          # root -> CSV pins in that connected group
for (_ref, _pin) in PIN:
    if _ref != 'FAN1':
        MEMBERS[UF.find('P:%s.%s' % (_ref, _pin))].append((_ref, _pin))


def comp(ep):
    return UF.find(node_of(ep))


def root_net(root):
    nets = {PIN[k]['net'] for k in MEMBERS.get(root, [])}
    return nets.pop() if len(nets) == 1 else None


def ep_net(ep):
    k = csv_key(ep)
    if k and k[0] != 'FAN1':
        return PIN[k]['net']
    return root_net(comp(ep))


def _occupancy():
    occ = defaultdict(list)
    for ep, b, h in PLACE:
        occ[(b, h)].append(('leg', ep))
    for w in WIRES:
        for ep in (w['frm'], w['to']):
            if ep[:3] in ('BB:', 'PB:'):
                occ[(ep[:2], ep[3:])].append(('wire', w['id']))
    return occ


OCC = _occupancy()


def flat_blocked(w):
    """Holes a flat wire lies over (cannot be used)."""
    rows = 'abcdefghij'
    (r0, c0), (_, c1), last = w['path']
    out = ['%s%d' % (r0, c) for c in range(c0 + 1, c1 + 1)]
    end_i = -1 if last[0] == 'rail' else rows.index(last[0])
    out += ['%s%d' % (rows[i], c1) for i in range(rows.index(r0) - 1, end_i, -1)]
    return out


def hop_covered(w):
    """Holes under a breadboard U-kit hop that lies FLAT (piece length = span, straight along a row or a column);
    a longer piece is arched and covers nothing.  Same rule the R3.1 layout kept by hand (e.g. TOP-3V3@39 under W50)."""
    if w['kind'] == 'flat' or not (w['frm'].startswith('BB:') and w['to'].startswith('BB:')):
        return []
    s = stock_of(w)
    if s['stock'] != 'U-kit' or abs(s['piece'] - _span_pitches(w)) > 0.3:
        return []
    (ta, ra, ca), (tb, rb, cb) = bb_parse(w['frm'][3:]), bb_parse(w['to'][3:])
    order = ['TOP-GND', 'TOP-3V3'] + list(ROWS_TOP + ROWS_BOT) + ['BOT-5V', 'BOT-GND']
    out = []
    if ra == rb:
        for c in range(min(ca, cb) + 1, max(ca, cb)):
            if ta == 'rail':
                if c in RAIL_COLS:
                    out.append('%s@%d' % (ra, c))
            else:
                out.append('%s%d' % (ra, c))
    elif ca == cb:
        ia, ib = order.index(ra), order.index(rb)
        for i in range(min(ia, ib) + 1, max(ia, ib)):
            r = order[i]
            out.append('%s@%d' % (r, ca) if '-' in r else '%s%d' % (r, ca))
    return out


def strip_members(board, hole):
    """CSV pins whose legs sit in the same strip / track as this hole (rails excluded)."""
    if board == 'BB' and '@' in hole:
        return []
    n = node_of('%s:%s' % (board, hole))
    return [csv_key(e) for e, b, h in PLACE if csv_key(e) and node_of('%s:%s' % (b, h)) == n]


def endpoint_pins(ep):
    k = csv_key(ep)
    if k:
        return [k]
    if ep[:3] in ('BB:', 'PB:'):
        return strip_members(ep[:2], ep[3:])
    return []


def wire_net(w):
    return ep_net(w['frm']) or ep_net(w['to'])


def wire_colour(w):
    return w['colour'] or NET_COLOUR.get(wire_net(w), 'grey')


def wire_status(w):
    """Status from the CSV pins the wire itself serves: its own pin ends, or (for a breadboard
    hole) the legs in that strip - DNP strip-mates are ignored, perfboard tracks are buses."""
    if w['status']:
        return w['status']
    if w['group'] in GROUP_STATUS:
        return GROUP_STATUS[w['group']]
    st = 'OK'
    for ep in (w['frm'], w['to']):
        if ep.startswith('PB:'):
            continue
        ks = endpoint_pins(ep)
        if not csv_key(ep):
            ks = [k for k in ks if PIN[k]['status'] != 'DNP']
        for k in ks:
            s_ = PIN[k]['status']
            if SEVERITY[s_] > SEVERITY[st]:
                st = s_
    return st


def wire_purpose(w):
    if w['purpose']:
        return w['purpose']
    cands = [k for k in (csv_key(w['frm']), csv_key(w['to'])) if k]
    if not cands:
        for ep in (w['frm'], w['to']):
            cands += endpoint_pins(ep)
        cands.sort(key=lambda k: k[0] != 'U1')
    for k in cands:
        if PIN[k]['function']:
            return PIN[k]['function']
    return NET_DESC.get(wire_net(w), wire_net(w) or '')


MODULE_REFS = {'U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7', 'U9', 'U10', 'DS1', 'J1', 'J2', 'J4', 'LC1', 'FAN1',
               'SW1', 'F1'}


def pin_name(k):
    ref, pin = k
    lab = PIN[k]['pin_label']
    if ref == 'U1':
        return 'ESP32 ' + lab
    if ref in MODULE_REFS:
        return '%s %s' % (SHORT.get(ref, ref), lab)
    return '%s.%s' % (ref, lab)


def hole_desc(board, hole):
    """Short description of what a hole is connected to."""
    if board == 'PB':
        t = PB_TRACK_OF.get(hole)
        if t:
            return '%s track' % t
        legs = [e for e, b, h in PLACE if b == 'PB' and h == hole and csv_key(e)]
        return pin_name(csv_key(legs[0])) if legs else 'pad'
    t, r, c = bb_parse(hole)
    if t == 'rail':
        return '%s, col %d' % (RAIL_TEXT[r], c)
    node = bb_node(hole)[3:]
    if node in STRIP_NAME:
        return STRIP_NAME[node]
    ks = strip_members(board, hole)
    if any(PIN[k]['status'] != 'DNP' for k in ks):
        ks = [k for k in ks if PIN[k]['status'] != 'DNP']     # do not name DNP strip-mates
    u1 = [k for k in ks if k[0] == 'U1']
    if u1:
        return 'ESP32 ' + PIN[u1[0]]['pin_label']
    if ks:
        return ' / '.join(sorted({pin_name(k) for k in ks}))
    return root_net(comp('%s:%s' % (board, hole))) or ''


def ep_text(ep):
    """(primary, secondary) display text for a wire end."""
    if ep.startswith('EXT:'):
        return ep[4:], 'off-board'
    if ep[:3] in ('BB:', 'PB:'):
        board, hole = ep[:2], ep[3:]
        if board == 'BB' and '@' in hole:
            rail, col = hole.split('@')
            return 'BB ' + RAIL_SHORT[rail], 'col %s' % col
        return '%s %s' % (board, hole), hole_desc(board, hole)
    ref, pin = ep.split('.', 1)
    return '%s.%s' % (ref, pin_label(ref, pin)), SHORT.get(ref, '')


def reaches(ref, pin):
    """Where the signal finally goes (other CSV pins on the same net)."""
    if pin.startswith('x:'):
        return ''
    root = comp('%s.%s' % (ref, pin))
    net = root_net(root)
    if net == 'GND':
        return 'common GND'
    if net == '3V3':
        return 'all 3.3 V parts (top rail)' if ref == 'U1' else 'ESP32 3V3 (top rail)'
    if net == '5V_AUX':
        return 'LCD, HX711, U3 HV (bottom rail)' if ref == 'U2' else 'LM2596 U2 OUT+ (bottom rail)'
    others = [m for m in MEMBERS.get(root, []) if m[0] != ref and PIN[m]['status'] != 'DNP']
    others.sort(key=lambda m: (m[0] != 'U1', re.sub(r'\d+', lambda d: '%03d' % int(d.group()), m[0])))   # U10 after U7
    names = [pin_name(m) for m in others]
    if len(names) > 3:
        return ', '.join(names[:3]) + ' +%d more' % (len(names) - 3)
    return ', '.join(names)


def connections(ref, pin):
    ep = '%s.%s' % (ref, pin)
    out = []
    for e, b, h in PLACE:
        if e == ep:
            out.append(dict(kind='leg', board=b, hole=h, ep=ep))
    for w in WIRES:
        if ep in (w['frm'], w['to']):
            out.append(dict(kind='wire', wire=w, other=w['to'] if w['frm'] == ep else w['frm']))
    for a, b, text in INTERNAL:
        if ep in (a, b):
            out.append(dict(kind='internal', other=b if ep == a else a, text=text))
    return out


# ------------------------------------------------------------------ validation
def validate():
    errs = []
    for ref, sides in FOOTPRINT.items():
        fp = [p.split('/')[0] for _, ps in sides for p in ps if not p.startswith('x:')]
        if ref not in PARTS:
            errs.append('footprint for %s, which is not in the CSV' % ref)
            continue
        for p in fp:
            if (ref, p) not in PIN:
                errs.append('footprint pin %s.%s is not in the CSV' % (ref, p))
        for p in PARTS[ref]['pins']:
            if p not in fp:
                errs.append('CSV pin %s.%s missing from the physical pin order' % (ref, p))
    used = set()
    for ep, b, h in PLACE:
        if csv_key(ep):
            used.add(csv_key(ep))
    for w in WIRES:
        for ep in (w['frm'], w['to']):
            if csv_key(ep):
                used.add(csv_key(ep))
    for a, b, _ in INTERNAL:
        used.add(csv_key(a))
        used.add(csv_key(b))
    for k, r in PIN.items():
        if r['status'] != 'DNP' and k not in used:
            errs.append('unconnected CSV pin %s.%s' % k)
    net_roots = defaultdict(set)
    for root, ks in MEMBERS.items():
        nets = {PIN[k]['net'] for k in ks}
        if len(nets) > 1:
            errs.append('SHORT between nets %s: %s' % (sorted(nets), ks))
        for n in nets:
            net_roots[n].add(root)
    for n, roots in net_roots.items():
        if len(roots) > 1:
            errs.append('OPEN: net %s is split into %d groups' % (n, len(roots)))
    for rail, net in RAIL_NET.items():
        for side in 'LR':
            rn = root_net(UF.find('BB:%s:%s' % (rail, side)))
            if rn != net:
                errs.append('rail %s (%s half) carries %s' % (rail, side, rn))
    for t in PB_TRACKS:
        if root_net(UF.find('PB:' + t)) != PB_TRACK_NET.get(t, t):
            errs.append('perfboard track %s carries %s' % (t, root_net(UF.find('PB:' + t))))
    seen = Counter(h for hs in PB_TRACKS.values() for h in hs)
    errs += ['perfboard hole %s is in two tracks' % h for h, n in seen.items() if n > 1]
    blocked = {}
    for w in WIRES:
        if w['kind'] == 'flat':
            for h in flat_blocked(w):
                blocked[h] = w['alias']
    flat_ends = {w['frm'][3:] for w in WIRES if w['kind'] == 'flat'}
    for w in WIRES:                       # holes under a flat U-kit hop (e.g. rail cols 30/32 under the bridges W19-W22)
        for h in hop_covered(w):
            if OCC.get(('BB', h)):
                errs.append('%s lies under the flat U-kit hop %s but holds %s' % (h, w['id'], [x for _, x in OCC[('BB', h)]]))
    for (board, hole), items in OCC.items():
        if len(items) > 1:
            errs.append('hole %s %s used twice: %s' % (board, hole, items))
        if board == 'BB':
            t, r, c = bb_parse(hole)
            if t == 'rail':
                if c not in RAIL_COLS:
                    errs.append('no rail hole at col %d (%s)' % (c, hole))
                continue
            if not 1 <= c <= NCOLS:
                errs.append('column out of range: ' + hole)
            if hole in blocked:
                errs.append('%s lies under flat wire %s' % (hole, blocked[hole]))
            if hole in COVERED and hole not in flat_ends:
                errs.append('%s is covered by a module body' % hole)
        else:
            if hole[0] not in PB_ROWS or not 1 <= int(hole[1:]) <= PB_NCOLS:
                errs.append('perfboard hole out of range: ' + hole)
            if hole in PB_COVERED:
                errs.append('perfboard %s is under the %s body' % (hole, PB_COVERED[hole]))
    # level converter: rows g AND h of its columns must be free for either pin-row pitch
    for h in U3_ALT_HOLES:
        for kind, x in OCC.get(('BB', h), []):
            if not (kind == 'leg' and x.split('.')[0] == 'U3'):
                errs.append('%s must stay free for the 0.4 / 0.5 in level converter, but holds %s' % (h, x))
    # wire numbers: each number exactly once (wire or retired), groups in number order
    nums = [w['num'] for w in WIRES]
    if len(nums) != len(set(nums)):
        errs.append('duplicate wire numbers')
    for n in range(1, MAX_NUM + 1):
        if (n in nums) == (n in RETIRED):
            errs.append('W%02d must be either a wire or retired (not both / neither)' % n)
    order = [GROUPS.index(item['group']) for kind, item in wire_rows()]
    if order != sorted(order):
        errs.append('wire groups are not contiguous in number order')
    for w in WIRES:
        s = stock_of(w)
        if s['stock'] == 'U-kit' and s['piece'] is None:
            errs.append('%s: no U-kit piece long enough' % w['id'])
    return errs


# ===================================================================== wire stock
# Stock actually bought / owned (R3.1; R3.2 adds no wire stock).  Jumpers are Dupont 30 cm M-F and 20 cm M-M ONLY (no F-F).
STOCK_ITEMS = OrderedDict([
    ('M-F 30 cm', (40, 'pcs')), ('M-M 20 cm', (40, 'pcs')), ('U-kit', (140, 'pcs')),
    ('silicone red', (2000, 'mm')), ('silicone black', (2000, 'mm')), ('header pins', (40, 'pins')),
])
JUMPER_MM = {'M-F 30 cm': 300, 'M-M 20 cm': 200}
CHAIN_LOSS = 10           # mm lost in each male-into-female joint of a chained jumper
# 140-piece pre-cut U-kit: assumed 14 spans x 10 pieces, spans in hole pitches (0.1 in ... 5 in = 2 ... 125 mm)
UKIT_SPANS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50]
UKIT_EACH = 10
SLACK = 1.10              # +10 % on every off-board run
END_JUMPER = 20           # mm for the two ends of a Dupont jumper (bends at the pins)
END_SOLDER = 30           # mm for strip + solder + bend at the two ends of a silicone lead
SIL_MIN_RUN = 200         # rule: BMP280 / NTC / MPU6050 runs longer than 20 cm use silicone
SENSOR_SILICONE = {'U5', 'U10', 'U6', 'RT1', 'RT2'}
SENSOR_CHAIN_FIX = {'U5', 'U10', 'U6'}      # proposed fix: these runs on chained 30 cm M-F jumpers instead
SERVO_POWER = {84, 85, 87, 88}       # silicone power leads of the optional servo supply
SIL_SIGNAL = {   # silicone is red / black only: signals are tape-coded at both ends
    'I2C_SDA_3V3': ('red', 'blue tape'), 'I2C_SCL_3V3': ('black', 'green tape'),
    'NTC_AMB': ('red', 'grey tape'), 'HEAT_NODE': ('red', 'grey tape'),
}

# CAD anchor points of the wire ends that sit on modules (global mm; R3.1 CAD / change request)
HX_BOX_HOLE = (341.0, 38.0, 42.5)    # cable hole in the +Y balance-box wall M28
ANCHOR = {
    'J1': (663.5, 86.5, 10.0),                  # R10 DC jack screw-terminal adapter (X 657-670)
    'SW1': (440.0, 127.0, 50.0),                # R09 rocker on the control panel
    'U7.VIN+': (464.0, 106.0, 8.0), 'U7.VIN-': (464.0, 106.0, 8.0),   # INA219 screw terminal (R13, X 462-488)
    'U7': (486.0, 106.0, 8.0),                  # INA219 logic header
    'U2.IN+': (522.0, 108.0, 8.0), 'U2.IN-': (522.0, 108.0, 8.0),     # R12 LM2596 (X 520-563)
    'U2.OUT+': (561.0, 108.0, 8.0), 'U2.OUT-': (561.0, 108.0, 8.0),
    'U9.IN+': (502.0, 55.0, 20.0), 'U9.IN-': (502.0, 55.0, 20.0),     # U9 = second R12 instance in the CAD: X 500-543, Y 44-65, on the M04 splice
    'U9.OUT+': (541.0, 55.0, 20.0), 'U9.OUT-': (541.0, 55.0, 20.0),
    'U5': (35.0, 84.0, 122.0),                  # R3.1 holder; R3.2: replaced below by the start of its cable route (P10 pod)
    'U10': (343.0, 33.0, 64.0),                 # R3.2 BMP280 #2 header inside the +Y balance-box wall (X 336-351, Z 52-63.5)
    'U6': (585.9, 12.0, 40.0),                  # MPU6050 on fan saddle S5 (cable start)
    'RT1': (274.66, -18.0, 133.0),              # ambient bead, 22 mm below the lid
    'RT2': (289.66, 18.0, 133.0),               # heated bead
    'U4': (334.0, 33.0, 22.0),                  # HX711 header (+X end); module vertical on the inside of
    'U4.E+': (300.0, 33.0, 22.0), 'U4.E-': (300.0, 33.0, 22.0),       # wall M28 at X 300-334, Y 31-35, Z 12-33;
    'U4.A+': (300.0, 33.0, 22.0), 'U4.A-': (300.0, 33.0, 22.0),       # bridge pads at the -X end
    'LC1': (319.7, -69.5, 63.6),                # load-cell cable exit at the fixed end (Y -67.5)
    'DS1': (295.0, 106.0, 56.0),                # LCD backpack header (LCD on the control panel)
    'RV1': (400.0, 117.0, 50.0),                # knob on the control panel
    'FAN1': (567.37, 60.0, 120.0),
}
ROUTES = {'U5': 'BMP280 -> breadboard', 'U10': 'BMP280 #2 (balance box) -> breadboard', 'U6': 'MPU6050 -> breadboard', 'RT1': 'NTC probes -> breadboard',
          'RT2': 'NTC probes -> breadboard', 'DS1': '5 V / I2C -> LCD', 'SW1': '12 V: jack -> fuse -> switch',
          'FAN1': 'Fan -> perfboard J2', 'LC1': 'Load cell -> HX711', 'U4': 'HX711 -> breadboard'}


def _cable(name):
    for item in SPEC.get('cables', []):          # exact name, else same first words (routes get renamed)
        if item[0] == name or item[0].split(' -> ')[0] == name.split(' -> ')[0]:
            return [tuple(float(v) for v in p) for p in item[1]]
    return None


# BMP280 cable starts follow the CAD (R3.2: U5 sits in the sealed P10 pod, U10 in the balance box)
for _ref in ('U5', 'U10'):
    _pts = _cable(ROUTES[_ref])
    if _pts:
        ANCHOR[_ref] = _pts[0]


def _man(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def _plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


PB_ORIGIN, PB_SIZE, PB_TOP_Z = (568.0, 76.0), (70.0, 50.0), 12.6
PB_X_COL1 = PB_ORIGIN[0] + PB_SIZE[0] - (PB_SIZE[0] - 2.54 * PB_NCOLS) / 2 - 1.27        # 632.23
PB_Y_ROWA = PB_ORIGIN[1] + PB_SIZE[1] - (PB_SIZE[1] - 2.54 * len(PB_ROWS)) / 2 - 1.27    # 122.59
# component bodies on the perfboard: (pin hole a, pin hole b, length along the pins, width, height) in mm
PB_PARTS_3D = {'F1': ('B3', 'B12', 27.0, 9.5, 14.0), 'D1': ('F12', 'F6', 9.5, 5.3, 5.3)}


def cad_box(ref):
    """CAD body box (min x, min y, board top z) and size (dx, dy, dz) matching the perfboard hole plan."""
    a, b, ln, wd, ht = PB_PARTS_3D[ref]
    (xa, ya, z), (xb, yb, _) = pb_xyz(a), pb_xyz(b)
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    if abs(ya - yb) < 1e-6:       # pins along X
        return (round(cx - ln / 2, 2), round(cy - wd / 2, 2), z), (ln, wd, ht)
    return (round(cx - wd / 2, 2), round(cy - ln / 2, 2), z), (wd, ln, ht)


def cad_box_text(ref):
    (x, y, z), (dx, dy, dz) = cad_box(ref)
    return 'X %.1f-%.1f, Y %.1f-%.1f, Z %.1f (body %g x %g x %g)' % (x, x + dx, y, y + dy, z, dx, dy, dz)


def bb_xyz(h):
    """Breadboard hole in CAD (R06 at X 290-455, Y 60-115; columns along +X, row a toward -Y)."""
    t, r, c = bb_parse(h)
    return (291.2 + 2.54 * c, 61.0 + 2.54 * BB_ROW_OFF[r], 12.5)


def pb_xyz(h):
    """Perfboard hole centre in CAD, in the suggested orientation: column 1 toward the DC jack (+X), row A toward
    the control panel (+Y).  R24 = 70 x 50 mm at X 568-638, Y 76-126, top Z 12.6; the 24 x 18 hole field is centred."""
    c, i = int(h[1:]), PB_ROWS.index(h[0])
    return (PB_X_COL1 - 2.54 * (c - 1), PB_Y_ROWA - 2.54 * i, PB_TOP_Z)


def _xyz(ep):
    if ep.startswith('BB:'):
        return bb_xyz(ep[3:])
    if ep.startswith('PB:'):
        return pb_xyz(ep[3:])
    if ep.startswith('EXT:'):
        return None
    for e, b, h in PLACE:                     # a part leg soldered into a board (e.g. J2 on the perfboard)
        if e == ep:
            return bb_xyz(h) if b == 'BB' else pb_xyz(h)
    key = ep.split('/')[0]
    return ANCHOR.get(key) or ANCHOR.get(key.split('.')[0])


def run_mm(w):
    """Estimated routed length of an off-board wire (mm), and how it was found."""
    a, b = _xyz(w['frm']), _xyz(w['to'])
    if a is None or b is None:
        return 0.0, ''
    for ep, p, q in ((w['frm'], a, b), (w['to'], b, a)):
        ref = ep.split('.')[0]
        if ref == 'U4' and csv_key(ep)[1] not in ('VCC', 'SCK', 'DT', 'GND'):
            continue                              # bridge pads: the load-cell route is taken from the LC1 end
        if ref in ROUTES and _cable(ROUTES[ref]):
            pts = pts_all = _cable(ROUTES[ref])
            if _man(p, pts[-1]) < _man(p, pts[0]):
                pts = pts[::-1]
            k = min(range(len(pts)), key=lambda i: _man(pts[i], q))
            pts = pts[:k + 1]
            name = next(it[0] for it in SPEC['cables'] if [tuple(float(v) for v in x) for x in it[1]] in (pts_all, pts_all[::-1]))
            return _man(p, pts[0]) + _plen(pts) + _man(pts[-1], q), 'route "%s"' % name
    return _man(a, b), 'CAD positions (Manhattan)'


def _ceil10(v):
    return int(math.ceil(v / 10.0) * 10)


def _bb_pitch(h):
    t, r, c = bb_parse(h)
    return c, BB_ROW_OFF[r]


def _span_pitches(w):
    if w['kind'] == 'flat':
        pts = [(c, BB_ROW_OFF['TOP-3V3'] if r == 'rail' else BB_ROW_OFF[r]) for r, c in w['path']]
        return sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(pts, pts[1:]))
    if w['kind'] == 'link':
        ref = w['frm'].split('.')[0]
        order = [p for _, ps in FOOTPRINT[ref] for p in ps]
        return abs(order.index(w['frm'].split('.')[1]) - order.index(w['to'].split('.')[1]))
    (c1, r1), (c2, r2) = _bb_pitch(w['frm'][3:]), _bb_pitch(w['to'][3:])
    return math.hypot(c2 - c1, r2 - r1)


def ukit_piece(p):
    for s in UKIT_SPANS:
        if s >= p - 0.25:
            return s
    return None


def _esp32_arc(w):
    if not (w['frm'].startswith('BB:') and w['to'].startswith('BB:')):
        return False
    for a, b in ((w['frm'][3:], w['to'][3:]), (w['to'][3:], w['frm'][3:])):
        t, r, c = bb_parse(a)
        if t == 'hole' and r == 'a' and ESP_COL0 <= c < ESP_COL0 + 15 and abs(bb_parse(b)[2] - c) > 10:
            return True
    return False


def stock_of(w, plan='active'):
    """Stock item for one wire.  plan='active' = what the guide and wire_list.csv use: the R3.1 rules except that
    the BMP280 / MPU6050 runs are chained 30 cm M-F jumpers (DEVIATION from the silicone rule, because the bought
    2 m + 2 m of silicone cannot cover them - approved by the team on 31 Oct 2026); plan='rule' = the rules taken literally.  Returns dict(stock, qty, mm, piece, colour, hdr, how, label)."""
    k = w['kind']
    refs = {ep.split('.')[0] for ep in (w['frm'], w['to']) if csv_key(ep) or ep.split('.')[0] in ANCHOR}
    net = wire_net(w) or ''
    d = dict(stock='', qty=0, mm=0, piece=None, colour='', hdr=0, how='', label='')
    if k in ('plug', 'cell'):
        run, how = run_mm(w)
        d.update(stock='own lead', mm=_ceil10(run), how=how,
                 label='fan cable' if k == 'plug' else 'cell lead',
                 colour='fan lead' if k == 'plug' else 'cell lead')
        return d
    if k == 'cable':
        d.update(stock='USB cable', label='USB cable', colour='-')
        return d
    if k in ('flat', 'link') or (k == 'jumper' and not _esp32_arc(w)):
        sp = _span_pitches(w)
        piece = ukit_piece(sp)
        d.update(stock='U-kit', qty=1, piece=piece, mm=round((piece or 0) * 2.54),
                 colour='kit colour', how='span %.1f holes' % sp,
                 label='U-kit %d-hole%s' % (piece or 0, ' (solder)' if k == 'link' else ''))
        return d
    if k == 'jumper':                          # ESP32 row-a exit: arcs over the board
        sp = math.hypot(*[x - y for x, y in zip(_bb_pitch(w['frm'][3:]), _bb_pitch(w['to'][3:]))]) * 2.54
        need = _ceil10(sp * SLACK + 40)
        d.update(stock='M-M 20 cm', qty=1, mm=need, colour='any (net colour if left)', how='span %.0f mm + arc' % sp,
                 label='M-M 20 cm')
        return d
    # off-board leads
    run, how = run_mm(w)
    bb_end = any(ep.startswith('BB:') for ep in (w['frm'], w['to']))
    if w['group'] == G_POWER or w['num'] in SERVO_POWER:
        col = 'black' if net == 'GND' else 'red'
        mm = _ceil10(run * SLACK + END_SOLDER)
        d.update(stock='silicone ' + col, qty=1, mm=mm, colour=col, hdr=int(bb_end), how=how,
                 label='silicone %s %d mm' % (col, mm))
        return d
    sensor = refs & SENSOR_SILICONE
    if sensor and run > SIL_MIN_RUN and not (plan == 'active' and sensor & SENSOR_CHAIN_FIX):
        if net == 'GND':
            col, tape = 'black', ''
        elif net in SIL_SIGNAL:
            col, tape = SIL_SIGNAL[net]
        else:
            col, tape = 'red', ''
        mm = _ceil10(run * SLACK + END_SOLDER)
        d.update(stock='silicone ' + col, qty=1, mm=mm, colour=col + (' + ' + tape if tape else ''),
                 hdr=int(bb_end), how=how, label='silicone %s %d mm%s' % (col, mm, ' + tape' if tape else ''))
        return d
    if 'RV1' in refs:
        need = _ceil10(run * SLACK + END_JUMPER)
        d.update(stock='M-M 20 cm', qty=1 if need <= 200 else math.ceil(need / (200 - CHAIN_LOSS)), mm=need,
                 colour='any (net colour if left)', how=how + '; one end cut and soldered to the pot lug',
                 label='M-M 20 cm (cut 1 end)')
        return d
    need = _ceil10(run * SLACK + END_JUMPER)
    n = 1 if need <= JUMPER_MM['M-F 30 cm'] else math.ceil(need / (JUMPER_MM['M-F 30 cm'] - CHAIN_LOSS))
    pad_end = any(ep.startswith('PB:') or ep.split('.')[0] in ('U2', 'U9') for ep in (w['frm'], w['to']))
    d.update(stock='M-F 30 cm', qty=n, mm=need, colour='any (net colour if left)', hdr=int(pad_end), how=how,
             label='M-F 30 cm' if n == 1 else '%dx M-F 30 cm chained' % n)
    return d


# header pins cut from the 1x40 strip for parts (not wires): J2 1x4 fan header, J4 1x3 servo header
PART_HEADER_PINS = {'J2': 4, 'J4': 3}
SCENARIOS = [('base build', {'OK'}), ('+ OPTIONAL (servo, MPU6050)', {'OK', 'OPTIONAL'}),
             ('+ HOLD heated probe', {'OK', 'OPTIONAL', 'HOLD'})]


def budget(plan='rule'):
    """Stock used per scenario: {scenario: {item: used}}, plus U-kit use per span and PASS/FAIL lines."""
    res = OrderedDict()
    spans = OrderedDict()
    for name, sts in SCENARIOS:
        use = Counter()
        span_use = Counter()
        for w in WIRES:
            if wire_status(w) not in sts:
                continue
            s = stock_of(w, plan)
            if s['stock'] in ('M-F 30 cm', 'M-M 20 cm', 'U-kit'):
                use[s['stock']] += s['qty']
            elif s['stock'].startswith('silicone'):
                use[s['stock']] += s['mm']
            use['header pins'] += s['hdr']
            if s['stock'] == 'U-kit':
                span_use[s['piece']] += 1
        for ref, n in PART_HEADER_PINS.items():
            if PARTS[ref]['status'] in sts:
                use['header pins'] += n
        res[name] = use
        spans[name] = span_use
    verdict = OrderedDict()
    for name, use in res.items():
        bad = [item for item, (have, _) in STOCK_ITEMS.items() if use[item] > have]
        bad += ['U-kit %d-hole pieces' % s for s, n in spans[name].items() if n > UKIT_EACH]
        verdict[name] = bad
    return res, spans, verdict


def budget_report():
    """Text lines for the console and the guide."""
    lines = []
    for plan, title in (('rule', 'literal wiring rule (silicone for BMP280/MPU6050 runs > 20 cm)'),
                        ('active', 'ACTIVE plan (deviation: BMP280 + MPU6050 on chained M-F)')):
        res, spans, verdict = budget(plan)
        lines.append('Wire stock budget - %s' % title)
        for name in res:
            use = res[name]
            parts = ['%s %d/%d' % (item, use[item], have) for item, (have, _) in STOCK_ITEMS.items()]
            lines.append('  %-30s %s  ->  %s' % (name, ', '.join(parts),
                                                  'PASS' if not verdict[name] else 'FAIL: ' + ', '.join(verdict[name])))
    return lines


def fix_text():
    """Plain-language fix for whatever fails under the rule plan."""
    res, spans, verdict = budget('rule')
    fres, fspans, fverdict = budget('active')
    out = []
    if any(verdict.values()):
        moved = [w['id'] for w in WIRES if stock_of(w, 'rule')['stock'] != stock_of(w, 'active')['stock']]
        out.append("DEVIATION from the wiring rule - approved by the team on 31 Oct 2026. Taken literally (silicone for the BMP280 / "
                   "MPU6050 runs over 20 cm) the base build needs %.2f m of red silicone, but 2.0 m red + 2.0 m black "
                   "were bought. The ACTIVE plan (wire table, wire_list.csv) therefore runs the BMP280 (W32-W35) and "
                   "MPU6050 (W42-W45) leads on two 30 cm M-F jumpers each, chained male into female (tape every joint, "
                   "label both ends); silicone stays for the 12 V leads and the NTC. Wires affected: %s."
                   % (res[SCENARIOS[0][0]]['silicone red'] / 1000.0, ', '.join(moved)))
        hold_bad = fverdict[SCENARIOS[2][0]]
        if hold_bad:
            need_r = fres[SCENARIOS[2][0]]['silicone red'] - STOCK_ITEMS['silicone red'][0]
            need_b = fres[SCENARIOS[2][0]]['silicone black'] - STOCK_ITEMS['silicone black'][0]
            more = [('%.1f m more red' % (need_r / 1000.0)) if need_r > 0 else '',
                    ('%.1f m more black' % (need_b / 1000.0)) if need_b > 0 else '']
            tot = fres[SCENARIOS[2][0]]['silicone red'] + fres[SCENARIOS[2][0]]['silicone black']
            out.append('The heated probe (HOLD, not built now) still does not fit: its two leads (W76, W77) need '
                       '%s silicone. Buy about 1 m more before that build (red + black together need %.1f m of the '
                       '4.0 m, so re-colouring alone does not help).' % (' and '.join(m for m in more if m), tot / 1000.0))
    return out


# ------------------------------------------------------------- cross reference
CAD_INST = {
    'J1': 'R10 DC jack screw-terminal adapter', 'SW1': 'R09 Power switch',
    'C1': 'C1 100 uF 25 V', 'U7': 'R13 INA219 module', 'FAN1': 'R01 Fan P12 Pro',
    'U2': 'R12 LM2596 buck module', 'Q1': 'Q1 2N2222 TO-92', 'R1': 'R1 Resistor 1k', 'R2': 'R2 Resistor 10k',
    'R3': 'R3 Resistor 10k (tach)', 'U1': 'R05 ESP32 DevKit V1 30-pin',
    'U3': 'R16 Logic level converter BSS138 4-ch', 'DS1': 'R07 LCD 1602 + I2C backpack',
    'RV1': 'R08 Speed knob', 'C3': 'C3 100 nF (knob)', 'U4': 'R04 HX711 module', 'LC1': 'R03 Load cell',
    'U5': 'R14 BMP280 module', 'U10': 'R14 BMP280 #2 (U10, 0x77) in the balance box', 'U6': 'R15 MPU6050 GY-521', 'R6': 'R6 Resistor 10k (NTC)',
    'RT1': 'R17 NTC probe', 'C4': 'C4 100 nF (NTC)', 'RT2': 'R18 NTC probe',
    'BB': 'R06 Breadboard 830-pt', 'PB': 'R24 Perfboard 70 x 50', 'J2': 'J2 Fan header 1x4',
    'R7': 'R7 Resistor 4.7k', 'R8': 'R8 Resistor 47k', 'R9': 'R9 Resistor 10k', 'C5': 'C5 100 nF',
}
# R3.1 positions given by the change request; used when tunnel_spec.json does not (yet) agree
CAD_EXPECT = {
    'F1': ('PCB 5x20 fuse holder with lid on perfboard R24',) + tuple(
        (cad_box('F1')[0][i], cad_box('F1')[0][i] + cad_box('F1')[1][i]) for i in (0, 1)) + (cad_box_text('F1'),),
    'D1': ('D1 1N5822 axial on perfboard R24',) + tuple(
        (cad_box('D1')[0][i], cad_box('D1')[0][i] + cad_box('D1')[1][i]) for i in (0, 1)) + (cad_box_text('D1'),),
    'U4': ('R04 HX711 module in the sealed balance box', (300, 334), (31, 35),
           'X 300-334, Y 31-35, Z 12-33 (vertical on the inside of wall M28)'),
}
NOT_MODELLED = {'J4', 'U9', 'R4', 'R5', 'R10', 'R11'}   # deliberately not in CAD
CAD_NOTE = {}

_SIM_DIR = os.path.join(PROJ, 'Simulation', 'SPICE', 'decks')
if not os.path.isdir(_SIM_DIR):        # hand-over package layout: the decks live in 06_Simulations
    _SIM_DIR = os.path.join(os.path.dirname(PROJ), '06_Simulations', '2_SPICE_circuit', 'decks')
_DECK11 = any(f.startswith('11') and f.endswith('.cir') for f in os.listdir(_SIM_DIR)) if os.path.isdir(_SIM_DIR) else False
_BENCH = 'Bench test only'
_PB = 'Power-budget calculation (deck 08)'
_C1 = _PB + (' + SPICE deck 11 (inrush)' if _DECK11 else '; inrush: bench test only')
_D11 = (lambda txt: 'SPICE deck 11 (inrush): ' + txt) if _DECK11 else (lambda txt: _BENCH)
# Only representations that exist in Simulation/ (SPICE decks 01-11, Wokwi diagram.json); else bench test only.
SIM = {
    'J1': _BENCH + ' (decks use an ideal 12 V source)', 'F1': _D11('holder + fuse resistance only; fusing is bench test'),
    'D1': _D11('1N5822 model'), 'SW1': _D11('ideal switch closing'),
    'U2': _BENCH + ' (decks use an ideal 5 V source)', 'C1': _C1, 'U9': _D11('servo-supply load (cases 3-6, 8)'),
    'U7': 'Wokwi custom-chip mock (INA219)', 'U5': 'Wokwi custom-chip mock (BMP280)',
    'U10': _BENCH + ' (R3.2: Wokwi 0x77 mock written; Wokwi and ngspice decks 06 / 07 runs still to do)',
    'J2': _BENCH, 'FAN1': 'SPICE deck 01/09: fan PWM-input model only (no motor); Wokwi clock generator = tach stimulus',
    'Q1': 'SPICE deck 01 (+ 09 re-run)', 'R1': 'SPICE deck 01 (+ 09 re-run)', 'R2': 'SPICE deck 01 (+ 09 re-run)',
    'R3': 'SPICE deck 02 (tach input)', 'U1': 'Wokwi ESP32 DevKit V1',
    'U3': 'SPICE deck 07 (one BSS138 channel)', 'DS1': 'Wokwi LCD1602 I2C',
    'RV1': 'Wokwi potentiometer; SPICE deck 05 (10 k pot)', 'C3': 'SPICE deck 05 (RC filter)',
    'U4': 'Wokwi HX711; SPICE deck 07 (DT/SCK via converter)', 'LC1': 'Wokwi load cell (5 kg part)',
    'U6': 'Wokwi MPU6050', 'R4': 'SPICE deck 06 (case C, 4.7 k fitted)', 'R5': 'SPICE deck 06 (case C, 4.7 k fitted)',
    'R10': 'SPICE decks 06/07 (4.7 k cases: fit only if the backpack has no pull-ups)', 'R11': 'SPICE decks 06/07 (4.7 k cases: fit only if the backpack has no pull-ups)',
    'R6': 'SPICE deck 03', 'RT1': 'SPICE deck 03; Wokwi NTC temperature sensor module', 'C4': 'SPICE deck 03 / 05',
    'R7': 'SPICE deck 04 (+ 10 re-run)', 'RT2': 'SPICE deck 04 (+ 10 re-run)', 'R8': 'SPICE deck 04 (+ 10 re-run)',
    'R9': 'SPICE deck 04 (+ 10 re-run)', 'C5': 'SPICE deck 04', 'J4': _BENCH + ' (not in the Wokwi project)',
    'BB': '-', 'PB': '-',
}


def _find_instance(ref):
    insts = SPEC['instances']
    if ref == 'F1':
        for inst in insts:
            nm = inst['name'].lower()
            if 'fuse holder' in nm and 'inline' not in nm:
                return inst
        return None
    name = CAD_INST.get(ref)
    for inst in insts:
        if name and inst['name'] == name:
            return inst
    for inst in insts:          # renamed in CAD: fall back to the electrical body part 'B_<ref>' - never a name
        if inst.get('part') == 'B_' + ref:      # prefix, because CAD part ids R01-R24 collide with resistor refs
            return inst
    return None


STALE_CAD_WORDS = ('SS34', 'Inline', 'inline')    # parts that were not bought


def cad_lookup(ref):
    inst = _find_instance(ref)
    if ref in CAD_EXPECT:
        name, (x0, x1), (y0, y1), text = CAD_EXPECT[ref]
        if inst:
            x, y = inst['origin'][0], inst['origin'][1]
            stale = any(s in inst['name'] for s in STALE_CAD_WORDS)
            if abs(x - x0) <= 1.0 and abs(y - y0) <= 1.0 and not stale:    # instance origin = body min corner
                return inst['name'], '%g, %g, %g' % tuple(inst['origin'])
            CAD_NOTE[ref] = ('position from the perfboard hole plan; design/tunnel_spec.json still has "%s" at %s'
                             % (inst['name'], '%g, %g, %g' % tuple(inst['origin'])))
        else:
            CAD_NOTE[ref] = 'position from the perfboard hole plan; not yet in design/tunnel_spec.json'
        return name, text
    if inst:
        return inst['name'], '%g, %g, %g' % tuple(inst['origin'])
    if ref in NOT_MODELLED:
        return 'optional / DNP - not modelled', ''
    if ref in CAD_INST:
        return CAD_INST[ref] + ' (not found)', ''
    return '', ''


def _ranges(ids):
    nums = sorted(int(i[1:]) for i in ids)
    out, start, prev = [], None, None
    for n in nums + [None]:
        if start is None:
            start = prev = n
        elif n is not None and n == prev + 1:
            prev = n
        else:
            out.append('W%02d' % start if start == prev else 'W%02d-W%02d' % (start, prev))
            start = prev = n
    return ', '.join(out)


def physical_text(ref):
    if ref == 'U1':
        return 'BB rows b + j, cols 6-20; USB to laptop'
    if ref == 'U3':
        c0 = U3_COL0
        return 'BB e%d-e%d (LV) / g%d-g%d (HV, 0.4 in) or h%d-h%d (HV, 0.5 in)' % (c0, c0 + 5, c0, c0 + 5, c0, c0 + 5)
    holes = ['%s %s' % (b, h.replace('@', ' col ')) for e, b, h in PLACE if e.split('.')[0] == ref]
    wires = sorted({w['id'] for w in WIRES for ep in (w['frm'], w['to']) if ep.split('.')[0] == ref})
    if ref == 'U10':
        wires = sorted(set(wires) | {'W95'})       # W95 (L2) extends the SCL bus to column 28 for U10 and U5: part of the U10 job
    parts = []
    if holes:
        parts.append(', '.join(holes))
    if wires:
        parts.append('wires ' + _ranges(wires))
    if ref in ('U4', 'U10'):
        parts.append('inside the balance box')
    return '; '.join(parts)


def cross_reference():
    rows = []
    for ref, p in PARTS.items():
        name, xyz = cad_lookup(ref)
        rows.append(dict(item='%s, %s' % (p['part'], p['value']), ref=ref, status=p['status'],
                         physical=physical_text(ref), sim=SIM.get(ref, ''), cad=name or 'not in CAD',
                         xyz=xyz, note=CAD_NOTE.get(ref, '')))
    name, xyz = cad_lookup('BB')
    rows.append(dict(item='Breadboard 830-point (owned)', ref='-', status='OK', physical='holds U1, U3 and small parts',
                     sim='-', cad=name, xyz=xyz, note=''))
    name, xyz = cad_lookup('PB')
    rows.append(dict(item='Perfboard 5 x 7 cm (12 V side)', ref='-', status='OK',
                     physical='holds F1 (PCB holder), D1, J2, C1, J4 (optional), R7/R8 (HOLD) and the 12 V / GND tracks',
                     sim='-', cad=name, xyz=xyz, note=''))
    return rows


# --------------------------------------------------------------------- exports
def write_csvs(outdir):
    with open(os.path.join(outdir, 'wire_list.csv'), 'w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f)
        wr.writerow(['wire', 'alias', 'group', 'from', 'from_detail', 'to', 'to_detail', 'net', 'colour',
                     'kind', 'status', 'stock', 'qty', 'length_mm', 'stock_colour', 'header_pins', 'length_basis',
                     'literal_rule_stock', 'purpose', 'note'])
        for kind, item in wire_rows():
            if kind == 'retired':
                wr.writerow([item['id'], '', item['group'], '', '', '', '', '', '', 'not used', 'NOT USED',
                             'none', 0, 0, '', 0, '', '', item['reason'], 'number kept so other documents stay valid'])
                continue
            w = item
            a, b = ep_text(w['frm']), ep_text(w['to'])
            s, fx = stock_of(w), stock_of(w, 'rule')
            fix = fx['label'] if fx['label'] != s['label'] else ''
            wr.writerow([w['id'], w['alias'], w['group'], a[0], a[1], b[0], b[1], wire_net(w), wire_colour(w),
                         w['kind'], wire_status(w), s['stock'], s['qty'], s['mm'], s['colour'], s['hdr'], s['how'],
                         fix, wire_purpose(w), w['note']])
    with open(os.path.join(outdir, 'breadboard_holes.csv'), 'w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f)
        wr.writerow(['board', 'hole', 'connected_group', 'item', 'ref', 'pin', 'pin_label', 'net', 'status',
                     'wire', 'note'])

        def sort_key(k):
            board, hole = k
            if board == 'BB':
                t, r, c = bb_parse(hole)
                return (0, c, r if t == 'hole' else '~' + r)
            return (1, int(hole[1:]), hole[0])

        for (board, hole) in sorted(OCC, key=sort_key):
            grp = hole_desc(board, hole)
            for kind, x in OCC[(board, hole)]:
                if kind == 'leg':
                    ref, pin = x.split('.', 1)
                    k = csv_key(x)
                    note = ''
                    if ref == 'U3' and hole[0] == 'g':
                        note = 'level converter with 0.5 in between its pin rows: this leg goes in %s%s instead' \
                               % (U3_HV_ROW_ALT, hole[1:])
                    if board == 'PB' and ref in PB_BODY:
                        note = 'body covers %s' % ', '.join(sorted(PB_BODY[ref], key=lambda h: (h[0], int(h[1:]))))
                    if k:
                        r = PIN[k]
                        wr.writerow([board, hole, grp, 'part leg', ref, pin, r['pin_label'], r['net'], r['status'], '', note])
                    else:
                        net, note = xinfo(ref, pin)
                        wr.writerow([board, hole, grp, 'part leg (unused pin)', ref, pin[2:], pin[2:], net,
                                     PARTS[ref]['status'], '', note])
                else:
                    w = WIRE_BY_ID[x]
                    other = w['to'] if w['frm'][3:] == hole and w['frm'][:2] == board else w['frm']
                    o = ep_text(other)
                    item = 'flat wire end (%s)' % w['alias'] if w['kind'] == 'flat' else 'wire end'
                    wr.writerow([board, hole, grp, item, '', '', '', wire_net(w), wire_status(w), w['id'],
                                 'other end: %s (%s)%s' % (o[0], o[1], ('; ' + w['note']) if w['note'] else '')])
    with open(os.path.join(outdir, 'cross_reference.csv'), 'w', newline='', encoding='utf-8') as f:
        wr = csv.writer(f)
        wr.writerow(['bom_item', 'ref', 'status', 'physical_connection', 'simulation_representation',
                     'cad_instance', 'cad_origin_xyz_mm', 'note'])
        for r in cross_reference():
            wr.writerow([r['item'], r['ref'], r['status'], r['physical'], r['sim'], r['cad'], r['xyz'], r['note']])


if __name__ == '__main__':
    e = validate()
    print('\n'.join(e) if e else 'layout OK: %d wires, %d placed legs' % (len(WIRES), len(PLACE)))
    print('\n'.join(budget_report()))
    print('\n'.join(fix_text()))
