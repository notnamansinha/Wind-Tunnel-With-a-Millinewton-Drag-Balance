"""Cover / how-to-read page and the system block diagram."""
import wg_model as M
from wg_draw import (PAGE_W, PAGE_H, MARGIN, INK, MUTED, FAINT, RULE, PANEL, WIRE_KEY, WIRE_RGB, STATUS_STYLE,
                     HexColor)

DANGER = HexColor('#B3261E')
DANGER_BG = HexColor('#FDF1F0')


def cover_page(pen):
    pen.text(MARGIN, 30, 'ENR206 Wind Tunnel', 30, 'AB')
    pen.text(MARGIN, 43, 'Wiring guide for the breadboard build', 18, 'A', MUTED)
    n_parts = len(M.PARTS)
    n_pins = len(M.PIN)
    flats = sum(1 for w in M.WIRES if w['kind'] == 'flat')
    pen.text(MARGIN, 53, 'R3.2 final purchased parts  |  %d parts  |  %d CSV pins  |  %d physical wires (W01-W%02d, %d numbers '
             'not used)  |  %d flat wires under the ESP32' % (n_parts, n_pins, len(M.WIRES), M.MAX_NUM, len(M.RETIRED), flats),
             11, 'A', MUTED)
    pen.line(MARGIN, 59, PAGE_W - MARGIN, 59, RULE, 0.6)

    # ---------------- left column: how to read + colour key
    x, y = MARGIN, 70
    pen.text(x, y, 'How to read this guide', 14, 'AB')
    steps = [
        ('Page 2', 'the whole system on one page: power path and every signal into the ESP32.'),
        ('Module pages', 'one part at a time. Every pin is listed in the order it sits on the part, with the wire that leaves it, where it plugs in, and what it does.'),
        ('Breadboard page', 'where every leg and wire end goes. A hole is column + row, e.g. c43 = column 43, row c.'),
        ('Wire table', 'one row per physical wire, W01 to W%02d, grouped by subsystem, with the stock item to use '
                       '(jumper, U-kit, silicone) and its length. Tick them off as you go.' % M.MAX_NUM),
        ('Last page', 'bring-up checklist: meter checks before power, then the expected readings.'),
    ]
    y += 8
    for i, (head, body) in enumerate(steps, 1):
        pen.circle(x + 3, y - 1.3, 3, stroke=None, fill=INK)
        pen.text(x + 3, y - 0.1, str(i), 9, 'AB', HexColor('#FFFFFF'), 'c')
        pen.text(x + 9, y, head, 11, 'AB')
        y = pen.para(x + 9 + pen.width(head, 11, 'AB') + 2, y, body, 192 - pen.width(head, 11, 'AB'), 11, 'A', INK, 4.8)
        y += 2.5
    y += 3
    pen.text(x, y, 'Breadboard basics', 12, 'AB')
    y += 6
    for s in ['Holes a-e in one column are joined; holes f-j in one column are joined. The centre gap separates them.',
              'Rails: top pair = 3V3 (inner, +) and GND (outer, -); bottom pair = 5V (inner, +) and GND (outer, -).',
              'Rails are assumed split at mid-board (between col 31 and 32). Fit the four bridge wires anyway.']:
        y = pen.para(x + 2, y, '-  ' + s, 196, 10.5, 'A', INK, 4.6) + 1

    y += 5
    pen.text(x, y, 'Wire colours', 14, 'AB')
    y += 7
    for colour, meaning in WIRE_KEY:
        pen.swatch(x, y - 2.9, colour, 12, 3.6)
        pen.text(x + 15, y, colour, 10.5, 'AB')
        pen.text(x + 33, y, meaning, 10.5, 'A')
        y += 6.0
    y = pen.para(x, y + 1, 'Drawing colours are a net key. Real wires: silicone is red/black only (signals tape-coded), U-kit '
                 'colours follow the kit length code, jumpers are M-F 30 cm / M-M 20 cm only (no F-F) - see the Stock column.',
                 196, 9.5, 'AI', MUTED, 4.2)

    # ---------------- right column: status + safety + contents
    x2 = 228
    y = 70
    pen.text(x2, y, 'Status labels', 14, 'AB')
    y += 8
    status_rows = [
        ('HOLD', 'Do not build yet: the heated probe (bead power rating unknown). Everything else uses the frozen R3.2 '
                 'parts - still check the pin order printed on YOUR part before wiring.'),
        ('OPTIONAL', 'Only if that feature is fitted (servo, MPU6050). Drawn dashed.'),
        ('DNP', 'Do not populate. Holes are reserved for the I2C pull-ups R4/R5 (3.3 V side) and R10/R11 (LCD 5 V side); '
                'fit only if the I2C scan fails.'),
    ]
    for st, text in status_rows:
        pen.badge(x2, y - 3.6, st, 9)
        y = pen.para(x2 + 26, y, text, 152, 10.5, 'A', INK, 4.6) + 2.5
    pen.text(x2, y, 'No label = OK, wire it.', 10.5, 'AI', MUTED)

    y += 9
    box_h = 80
    pen.rect(x2, y, PAGE_W - MARGIN - x2, box_h, stroke=DANGER, fill=DANGER_BG, lw=1.0, r=2)
    pen.text(x2 + 5, y + 9, 'Safety - read before you plug anything in', 13, 'AB', DANGER)
    rules = [
        'Set the LM2596 output to 5.00 V with a meter BEFORE connecting anything to it.',
        'The ESP32 is powered from the laptop USB only. Leave its VIN pin empty - never 5V_AUX.',
        'Never put 5 V or 12 V on an ESP32 GPIO. The 5 V LCD and HX711 talk only through the level converter; the optional servo takes the 3.3 V GPIO18 signal directly.',
        '12 V stays on the perfboard, behind F1 (1 A fuse in its PCB holder), D1 (1N5822 reverse-polarity diode) and SW1 (rocker). SW1 is the hardware stop for fan and 5 V rails.',
        'If USB or the firmware stops, the fan runs at FULL speed - this is NOT a safe state. Keep fingers and loose wires clear; SW1 is the stop.',
        'One common ground: perfboard GND, both breadboard GND rails and the ESP32 GND are all joined.',
    ]
    yy = y + 17
    for i, r in enumerate(rules, 1):
        pen.text(x2 + 5, yy, '%d' % i, 11, 'AB', DANGER)
        yy = pen.para(x2 + 11, yy, r, PAGE_W - MARGIN - x2 - 16, 10.5, 'A', INK, 4.7) + 2.2

    y += box_h + 9
    pen.text(x2, y, 'Contents', 14, 'AB')
    y += 7
    contents = [('1', 'Cover, how to read, safety'), ('2', 'System block diagram'),
                ('3-14', 'Module pages (pin by pin)'), ('15-16', 'Breadboard layout and 12 V perfboard'),
                ('17-', 'Wire table, cross-reference, bring-up checklist')]
    for pg, t in getattr(pen, 'contents', contents):
        pen.text(x2, y, pg, 10.5, 'AB')
        pen.text(x2 + 16, y, t, 10.5, 'A')
        y += 5.6
    pen.text(MARGIN, PAGE_H - 18, 'Sources: design/electrical_connections.csv (pins, nets, status), design/ELECTRICAL_NOTES.md, '
             'design/tunnel_spec.json (CAD positions). Regenerate with Wiring/make_wiring_guide.py.', 8.5, 'A', FAINT)


# ------------------------------------------------------------------ block diagram
def _box(pen, x, y, w, h, title, sub='', status=None, dashed=False):
    pen.rect(x, y, w, h, stroke=INK, fill=PANEL, lw=0.8, r=1.5, dash=(2.5, 1.5) if dashed else None)
    ty = y + (h / 2 + 1.3 if not sub else h / 2 - 0.6)
    pen.text(x + w / 2, ty, title, 10.5, 'AB', INK, 'c')
    if sub:
        pen.text(x + w / 2, ty + 4.4, sub, 8.5, 'A', MUTED, 'c')
    if status:
        pen.badge(x + w - 1.5, y - 2.4, status, 7.5, anchor='r')


def _lab(pen, x, y, s, anchor='c', size=8.5):
    w = pen.width(s, size, 'M') + 2.4
    x0 = x - w / 2 if anchor == 'c' else (x - w if anchor == 'r' else x)
    pen.rect(x0, y - 3.1, w, 4.2, stroke=None, fill=HexColor('#FFFFFF'))
    pen.text(x0 + 1.2, y, s, size, 'M', MUTED)


def _arrow(pen, x, y, direction, colour):
    rgb = WIRE_RGB[colour]
    s = 1.8
    pts = {'r': [(x, y), (x - s * 1.6, y - s), (x - s * 1.6, y + s)],
           'l': [(x, y), (x + s * 1.6, y - s), (x + s * 1.6, y + s)],
           'd': [(x, y), (x - s, y - s * 1.6), (x + s, y - s * 1.6)],
           'u': [(x, y), (x - s, y + s * 1.6), (x + s, y + s * 1.6)]}[direction]
    pen.poly(pts, INK if colour in ('white', 'yellow') else rgb, 0.4, fill=rgb, close=True)


def block_page(pen):
    pen.header('System block diagram', 'Power path on top (12 V side, perfboard). Signals below, all into the ESP32. '
               'Labels are the net names used everywhere in this guide.')
    W = pen.wire
    # ---- power row
    yb, h = 44, 17
    cy = yb + h / 2
    _box(pen, 14, yb, 30, h, '12 V adapter', 'regulated, 2 A')
    _box(pen, 54, yb, 26, h, 'J1 DC jack', 'centre +')
    _box(pen, 92, yb, 26, h, 'F1 fuse 1 A', 'PCB holder')
    _box(pen, 130, yb, 28, h, 'D1 1N5822', 'reverse block')
    _box(pen, 170, yb, 26, h, 'SW1 KCD1-101', 'hardware OFF')
    _box(pen, 236, yb, 44, h, 'U7 INA219', 'shunt 0.1 ohm, 0x40')
    _box(pen, 330, yb, 76, h, 'FAN1 on J2', 'Arctic P12 Pro, 12 V 0.33 A')
    W([(44, cy), (54, cy)], 'red', 2)
    W([(80, cy), (92, cy)], 'red', 2); _lab(pen, 86, yb + h + 4.5, '12V_RAW')
    W([(118, cy), (130, cy)], 'red', 2); _lab(pen, 124, yb + h + 4.5, '12V_FUSED')
    W([(158, cy), (170, cy)], 'red', 2); _lab(pen, 164, yb + h + 4.5, '12V_PROT')
    W([(196, cy), (236, cy)], 'red', 2); _lab(pen, 222, cy - 3, '12V_SW')
    W([(280, cy), (330, cy)], 'red', 2); _lab(pen, 305, cy - 3, '12V_FAN'); _arrow(pen, 330, cy, 'r', 'red')
    # 12V_SW branches
    jx = 212
    pen.circle(jx, cy, 1.2, stroke=None, fill=WIRE_RGB['red'])
    W([(jx, cy), (jx, 100), (236, 100)], 'red', 2)
    _box(pen, 150, 74, 42, 14, 'C1 100 uF', 'at J2, 12V_SW to GND')
    W([(192, 81), (jx, 81)], 'red', 2)
    pen.circle(jx, 81, 1.2, stroke=None, fill=WIRE_RGB['red'])
    _box(pen, 236, 92, 44, h, 'U2 LM2596', '5V_AUX, set 5.00 V')
    pen.circle(jx, 100, 1.2, stroke=None, fill=WIRE_RGB['red'])
    W([(jx, 100), (jx, 124), (17, 124), (17, 240.5), (24, 240.5)], 'red', 1.4, dash=(2.5, 1.5))
    _arrow(pen, 24, 240.5, 'r', 'red')
    _lab(pen, 120, 124, '12V_SW to heated probe (HOLD) and LM2596 U9, SG90 supply (OPTIONAL)')
    # 5V_AUX rail
    W([(280, 100.5), (300, 100.5), (300, 118)], 'orange', 2)
    _lab(pen, 300, 110, '5V_AUX')
    W([(300, 118), (300, 136)], 'orange', 2)
    pen.text(304, 128, '5V_AUX: LCD, HX711, U3 HV', 8.5, 'A', MUTED)

    # ---- ESP32
    ex, ey, ew, eh = 172, 146, 66, 116
    pen.rect(ex, ey, ew, eh, stroke=INK, fill=HexColor('#EEF1F4'), lw=1.0, r=2)
    pen.text(ex + ew / 2, ey + 7, 'U1 ESP32 DevKit V1', 11, 'AB', INK, 'c')
    pen.text(ex + ew / 2, ey + 11.5, 'classic WROOM-32, 30-pin', 8.5, 'A', MUTED, 'c')
    # USB
    _box(pen, ex + 8, 274, 50, 9, 'Laptop USB', '')
    W([(ex + ew / 2, ey + eh), (ex + ew / 2, 274)], 'usb', 2)
    _lab(pen, ex + ew / 2 + 12, 269, 'USB_5V')
    # pin labels inside ESP32 box
    left = [('GPIO21 SDA', 164, 'blue'), ('GPIO22 SCL', 171, 'green'), ('3V3 out', 188, 'white'),
            ('GPIO34 knob', 206, 'grey'), ('GPIO35 NTC', 222, 'grey'), ('GPIO32 heated', 240, 'grey')]
    right = [('GPIO25 PWM', 164, 'yellow'), ('GPIO27 TACH', 176, 'yellow'), ('GPIO21/22 I2C', 196, 'blue'),
             ('GPIO33 HX DT', 212, 'purple'), ('GPIO26 HX SCK', 220, 'purple'), ('GPIO18 servo', 244, 'yellow')]
    for t, yy, c in left:
        pen.text(ex + 2.5, yy + 1.2, t, 8.5, 'M', INK)
    for t, yy, c in right:
        pen.text(ex + ew - 2.5, yy + 1.2, t, 8.5, 'M', INK, 'r')

    # ---- left: I2C sensors
    _box(pen, 24, 150, 54, 13, 'U5 + U10 BMP280 pair', '0x76 / 0x77: p, T, airspeed dp')
    _box(pen, 24, 167, 54, 13, 'U7 INA219 (logic)', '0x40, fan power')
    _box(pen, 24, 184, 54, 13, 'U6 MPU6050', '0x68, fan vibration', 'OPTIONAL', dashed=True)
    bx = 100
    W([(78, 156), (bx, 156)], 'blue', 1.4); W([(78, 173), (bx, 173)], 'blue', 1.4)
    W([(78, 190), (bx, 190)], 'blue', 1.4, dash=(2.5, 1.5))
    W([(bx, 156), (bx, 190)], 'blue', 1.4)
    W([(bx, 164), (ex, 164)], 'blue', 1.6)
    W([(78, 159), (bx + 4, 159)], 'green', 1.4); W([(78, 176), (bx + 4, 176)], 'green', 1.4)
    W([(78, 193), (bx + 4, 193)], 'green', 1.4, dash=(2.5, 1.5))
    W([(bx + 4, 159), (bx + 4, 193)], 'green', 1.4)
    W([(bx + 4, 171), (ex, 171)], 'green', 1.6)
    _lab(pen, 140, 161.5, 'I2C_SDA_3V3'); _lab(pen, 140, 176.5, 'I2C_SCL_3V3')
    # 3V3 out
    W([(ex, 188), (118, 188), (118, 200)], 'white', 1.6)
    _arrow(pen, 118, 200, 'd', 'white')
    pen.text(120, 199, '3V3 to sensors', 8.5, 'A', MUTED)
    # analog
    _box(pen, 24, 200, 54, 13, 'RV1 knob + C3', '10k pot, 100 nF')
    W([(78, 206.5), (ex, 206.5)], 'grey', 1.6); _arrow(pen, ex, 206.5, 'r', 'grey'); _lab(pen, 140, 203.5, 'POT_ADC')
    _box(pen, 24, 216, 54, 13, 'R6 + RT1 + C4', 'ambient NTC divider')
    W([(78, 222.5), (ex, 222.5)], 'grey', 1.6); _arrow(pen, ex, 222.5, 'r', 'grey'); _lab(pen, 140, 219.5, 'NTC_AMB')
    _box(pen, 24, 233, 54, 15, 'R7 RT2 R8 R9 C5', 'heated probe divider', 'HOLD', dashed=True)
    W([(78, 240.5), (ex, 240.5)], 'grey', 1.6, dash=(2.5, 1.5)); _arrow(pen, ex, 240.5, 'r', 'grey')
    _lab(pen, 140, 237.5, 'NTC_HEAT')

    # ---- right: fan driver, tach, U3, LCD, HX711, servo
    _box(pen, 266, 152, 56, 15, 'R1 + Q1 + R2', 'open-collector driver')
    W([(ex + ew, 164), (266, 164)], 'yellow', 1.6); _lab(pen, 252, 161, 'ESP_PWM')
    W([(322, 159.5), (368, 159.5), (368, 61)], 'yellow', 1.6); _arrow(pen, 368, 61, 'u', 'yellow')
    _lab(pen, 368, 120, 'FAN_PWM')
    _box(pen, 266, 171, 56, 11, 'R3 10k to 3V3', 'tach pull-up')
    W([(386, 61), (386, 176.5), (322, 176.5)], 'yellow', 1.6)
    W([(266, 176.5), (ex + ew, 176.5)], 'yellow', 1.6); _arrow(pen, ex + ew, 176.5, 'l', 'yellow')
    _lab(pen, 386, 130, 'FAN_TACH'); _lab(pen, 252, 173.5, 'FAN_TACH')
    _box(pen, 266, 190, 56, 36, 'U3 level converter', 'ch1-2 I2C, ch3-4 HX711')
    W([(ex + ew, 196), (266, 196)], 'blue', 1.6)
    W([(ex + ew, 212), (266, 212)], 'purple', 1.6); W([(ex + ew, 220), (266, 220)], 'purple', 1.6)
    _lab(pen, 252, 209, 'HX_DT_3V3'); _lab(pen, 252, 224, 'HX_SCK_3V3')
    _box(pen, 346, 186, 60, 13, 'DS1 LCD JHD162A', 'MH backpack 0x27 / 0x3F, 5 V')
    W([(322, 193), (346, 193)], 'blue', 1.6); _lab(pen, 334, 190, 'LCD_SDA/SCL_5V', size=7.5)
    _box(pen, 346, 207, 60, 13, 'U4 HX711', '5 V, inside the balance box')
    W([(322, 215), (346, 215)], 'purple', 1.6); _lab(pen, 334, 212, 'HX_*_5V', size=7.5)
    _box(pen, 346, 228, 60, 13, 'LC1 load cell 1 kg', 'red E+ black E- green A+ white A-')
    W([(376, 220), (376, 228)], 'brown', 2)
    _box(pen, 266, 236, 56, 13, 'U9 LM2596', 'SG90 supply, 5.0 V', 'OPTIONAL', dashed=True)
    W([(ex + ew, 244), (252, 244), (252, 266), (340, 266), (340, 258), (346, 258)], 'yellow', 1.6, dash=(2.5, 1.5))
    _lab(pen, 300, 266, 'SERVO_3V3 (GPIO18, 3.3 V direct)')
    _box(pen, 346, 248, 60, 13, 'J4 SG90 servo', 'signal 3.3 V: bench-check', 'OPTIONAL', dashed=True)
    W([(322, 242.5), (334, 242.5), (334, 252), (346, 252)], 'orange', 1.6, dash=(2.5, 1.5))
    _lab(pen, 334, 247, '5V_SERVO')
    W([(300, 136), (300, 140), (404, 140), (404, 186)], 'orange', 1.6)
    pen.text(PAGE_W - MARGIN, 284, 'Never join 5V_AUX to the ESP32 VIN pin. Common GND everywhere (not drawn).', 9, 'AI', MUTED, 'r')
