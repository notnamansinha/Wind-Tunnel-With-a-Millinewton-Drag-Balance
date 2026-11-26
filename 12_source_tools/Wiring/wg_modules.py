"""Module pages: every pin of every part, in physical order, with the wire that leaves it."""
import wg_model as M
from wg_draw import (Pen, PAGE_W, PAGE_H, MARGIN, INK, MUTED, FAINT, RULE, ZEBRA, PANEL, WIRE_RGB, OUTLINED,
                     STATUS_STYLE)


def draw_colour(w):
    """Colour key used to draw a wire (fan plug leads use the fan's own colours)."""
    if w['colour'] == 'fan':
        n = (w['frm'] if w['frm'].startswith('FAN1') else w['to']).split('/')[1]
        return M.fan_lead_colour(n)
    return M.wire_colour(w)


def colour_name(w):
    if w['colour'] == 'fan':
        return 'fan lead: ' + draw_colour(w)
    if w['colour'] == 'brown':
        ep = w['frm'] if w['frm'].startswith('LC1') else w['to']
        return "cell lead: " + M.PIN[M.csv_key(ep)]['pin_label'].split(' ')[0].lower()
    c = M.wire_colour(w)
    return {'usb': 'USB cable'}.get(c, c)


def cad_text(ref):
    name, xyz = M.cad_lookup(ref)
    if not name:
        return 'Not in CAD'
    if not xyz:
        return 'CAD: ' + name
    return 'CAD: %s  (X, Y, Z = %s mm)' % (name, xyz)


# column layout as fractions of the table width
COLS_FULL = [('Pin', 0.115), ('Wire', 0.095), ('Goes to (plug into)', 0.205), ('Then reaches', 0.20),
             ('Net', 0.11), ('What it does', 0.275)]


def _row_cells(ref, pin):
    """Return dict with the text for one pin row."""
    if pin.startswith('x:'):
        net, note = M.xinfo(ref, pin)
        return dict(label=pin[2:], conns=[], reach='', net=net, what=note, note='', status='UNUSED')
    k = M.csv_key('%s.%s' % (ref, pin))
    r = M.PIN[k]
    what = r['function'] or M.NET_DESC.get(r['net'], '')
    status = r['status']
    return dict(label=M.pin_label(ref, pin), conns=M.connections(ref, pin), reach=M.reaches(ref, pin),
                net=r['net'] if ref != 'FAN1' else M.ep_net('%s.%s' % (ref, pin)), what=what,
                note=r['notes'] if ref != 'FAN1' else '', status=status)


def _leg_secondary(board, hole, ep):
    """What else shares the strip / track this leg sits in."""
    node = M.node_of('%s:%s' % (board, hole))
    items = []
    if board == 'PB' and hole in M.PB_TRACK_OF:
        items.append('%s track' % M.PB_TRACK_OF[hole])
    for e, b, h in M.PLACE:
        if e != ep and M.node_of('%s:%s' % (b, h)) == node and M.csv_key(e):
            items.append(M.pin_name(M.csv_key(e)))
    for w in M.WIRES:
        for a, o in ((w['frm'], w['to']), (w['to'], w['frm'])):
            if a[:3] in ('BB:', 'PB:') and M.node_of(a) == node:
                op, os_ = M.ep_text(o)
                use_sec = o.startswith('BB:') and '@' not in o and os_
                items.append('%s to %s' % (w['id'], os_ if use_sec else op))
    return ('shares with: ' + ', '.join(items)) if items else ''


def _goes_to(conn):
    """(primary, secondary, colour key or None, tag)"""
    if conn['kind'] == 'leg':
        b, h = conn['board'], conn['hole']
        if b == 'BB' and '@' in h:
            rail, col = h.split('@')
            prim = '%s, col %s' % (M.RAIL_TEXT[rail], col)
            sec = 'leg straight into the rail'
        else:
            prim = '%s hole %s' % ('Breadboard' if b == 'BB' else 'Perfboard', h)
            sec = _leg_secondary(b, h, conn['ep'])
        return prim, sec, None, 'leg'
    if conn['kind'] == 'internal':
        ref, pin = conn['other'].split('.', 1)
        return 'on the module: joined to %s' % M.pin_label(ref, pin), conn['text'], None, 'module'
    w = conn['wire']
    p, s = M.ep_text(conn['other'])
    tag = w['id'] + (' ' + w['alias'] if w['alias'] else '')
    if w['kind'] == 'link':
        s = 'link soldered on the module'
    else:
        s = (s + '  |  ' if s else '') + M.stock_of(w)['label']
    return p, s, draw_colour(w), tag


def row_height(pen, cells, widths, size):
    n_goes = max(1, len(cells['conns']))
    lines = max(2 * n_goes,
                pen.lines_needed(cells['reach'] or '-', widths[3] - 2, size),
                pen.lines_needed(cells['what'], widths[5] - 2, size) + (
                    pen.lines_needed(cells['note'], widths[5] - 2, size - 1) if cells['note'] else 0))
    h = max(8.4, 3.75 * lines + 1.6)
    if n_goes > 2:                      # e.g. U10 VCC: rail lead + two on-module links; each entry is 8.4 mm tall
        h = max(h, 8.4 * n_goes + 1.2)
    return h


def pin_table(pen, x, y, w, ref, size=9.5, header=True, max_y=None):
    """Draw one part's pin table at (x, y) top; returns the y below it."""
    part = M.PARTS[ref]
    widths = [w * f for _, f in COLS_FULL]
    xs = [x]
    for wd in widths[:-1]:
        xs.append(xs[-1] + wd)
    # part header
    title = '%s   %s' % (ref, part['part'])
    pen.text(x, y + 5.2, ref, 12.5, 'AB')
    tx = x + pen.width(ref, 12.5, 'AB') + 3
    rest = '%s  |  %s' % (part['part'], part['value'])
    rest = pen.clip(rest, w * 0.55, 10.5, 'A')
    pen.text(tx, y + 5.2, rest, 10.5, 'A', INK)
    bx = tx + pen.width(rest, 10.5, 'A') + 3
    pen.badge(bx, y + 1.8, part['status'], 8.5)
    pen.text(x + w, y + 5.2, pen.clip(cad_text(ref), w * 0.36, 8.5, 'A'), 8.5, 'A', MUTED, 'r')
    y += 8
    if header:
        for (name, _), cx in zip(COLS_FULL, xs):
            pen.text(cx + 1, y + 3.6, name.upper(), 7.5, 'AB', FAINT)
        y += 5
    pen.line(x, y, x + w, y, RULE, 0.5)
    for side_name, pins in M.FOOTPRINT[ref]:
        if side_name:
            pen.text(x + 1, y + 3.9, side_name, 8.5, 'AI', MUTED)
            y += 5.2
        body_top = y
        for i, pin in enumerate(pins):
            cells = _row_cells(ref, pin)
            h = row_height(pen, cells, widths, size)
            if i % 2 == 1:
                pen.rect(x, y, w, h, stroke=None, fill=ZEBRA)
            muted = cells['status'] in ('UNUSED', 'DNP')
            col = MUTED if muted else INK
            # pin label + stub
            pen.text(xs[1] - 4, y + 5.4, cells['label'], size + 0.5, 'AB', col, 'r')
            pen.rect(xs[1] - 2.6, y + h / 2 - 1.1, 2.2, 2.2, stroke=INK if not muted else FAINT,
                     fill=PANEL, lw=0.5)
            # connections
            yy = y
            if not cells['conns']:
                txt = 'do not fit' if cells['status'] == 'DNP' else 'not connected'
                pen.line(xs[1] + 0.5, y + h / 2, xs[1] + 5, y + h / 2, FAINT, 0.6, dash=(1, 1))
                pen.text(xs[2] + 1, y + 5.4, txt, size, 'AI', MUTED)
            for conn in cells['conns']:
                prim, sec, colour, tag = _goes_to(conn)
                ly = yy + 4.2 if len(cells['conns']) > 1 else y + h / 2
                if colour:
                    pen.wire([(xs[1] - 0.3, ly), (xs[2] - 2, ly)], colour, 1.8,
                             dash=(2.2, 1.4) if cells['status'] in ('OPTIONAL',) else None)
                    pen.text(xs[1] + 2, ly - 1.3, tag, 7.2, 'AB', MUTED)
                else:
                    pen.line(xs[1] - 0.3, ly, xs[2] - 2, ly, FAINT, 0.9, dash=(1, 1) if tag == 'module' else None)
                    pen.text(xs[1] + 2, ly - 1.3, 'on module' if tag == 'module' else 'leg', 7.2, 'AI', MUTED)
                pen.text(xs[2] + 1, yy + 4.6, pen.clip(prim, widths[2] - 2, size, 'AB'), size, 'AB', col)
                pen.text(xs[2] + 1, yy + 8.1, pen.clip(sec, widths[2] - 2, size - 1.5, 'A'), size - 1.5,
                         'A', MUTED)
                yy += 8.4
            pen.para(xs[3] + 1, y + 4.6, cells['reach'] or '-', widths[3] - 2, size - 0.5, 'A', col)
            pen.text(xs[4] + 1, y + 4.6, pen.clip(cells['net'], widths[4] - 2, size - 0.5, 'M'),
                     size - 0.5, 'M', col)
            ny = pen.para(xs[5] + 1, y + 4.6, cells['what'], widths[5] - 2, size - 0.5, 'A', col)
            if cells['note']:
                pen.para(xs[5] + 1, ny, cells['note'], widths[5] - 2, size - 1.5, 'AI', MUTED)
            y += h
        # module body outline along the pin column
        pen.rect(x + 0.3, body_top + 0.6, xs[1] - x - 2.2, y - body_top - 1.2, stroke=FAINT, lw=0.5, r=1.5)
    pen.line(x, y, x + w, y, RULE, 0.5)
    return y + 6


def table_height(pen, ref, w, size=9.5, header=True):
    widths = [w * f for _, f in COLS_FULL]
    h = 8 + (5 if header else 0)
    for side_name, pins in M.FOOTPRINT[ref]:
        if side_name:
            h += 5.2
        for pin in pins:
            h += row_height(pen, _row_cells(ref, pin), widths, size)
    return h + 6


# ------------------------------------------------------------------ page specs
MODULE_PAGES = [
    ('Power entry: J1, F1, D1, SW1, C1',
     'Adapter -> jack -> 1 A fuse in a PCB 5x20 holder with lid ON the perfboard -> D1 1N5822 (reverse-polarity block, '
     '~0.4 V) -> rocker switch -> 12V_SW. All of this stays off the breadboard.',
     ['J1', 'F1', 'D1', 'SW1', 'C1'], None),
    ('LM2596 U2 (5V_AUX) and INA219 fan-power monitor',
     'LM2596 U2 makes 5V_AUX (2 bought: U2 = 5V_AUX, U9 = optional SG90 supply). Set U2 to 5.00 V before connecting loads. '
     'INA219 measures fan power only.',
     ['U2', 'U7'], None),
    ('Fan (FAN1) and its 4-pin header J2',
     'J2 is a 1 x 4 male header soldered on the 12 V perfboard; the fan plug pushes onto it (key/ridge toward pin 1 side).',
     ['J2', 'FAN1'], None),
    ('Fan PWM driver Q1 (R1, R2) and tach pull-up R3',
     '2N2222A from ALJ, pinout E-B-C: flat face towards you, legs down: E, B, C. Q1 only pulls the fan PWM pin low '
     '(duty inverted); R3 pulls tach up to 3.3 V.',
     ['Q1', 'R1', 'R2', 'R3'], None),
    ('Level converter U3 and the I2C pull-ups',
     'Measure the row spacing first: LV pins always row e; HV pins row g if the rows are 0.4 in apart, row h if 0.5 in. '
     'Ch 1-2 = LCD I2C, ch 3-4 = HX711.',
     ['U3', 'R4', 'R5'], None),
    ('LCD (DS1) and its 5 V-side pull-ups R10/R11',
     'JHD162A + black MH PCF8574 backpack (0x27 or 0x3F) at 5 V behind U3 ch 1-2. The backpack has pull-ups: R10/R11 stay off. 100 kHz.',
     ['DS1', 'R10', 'R11'], None),
    ('Speed knob: RV1 and C3',
     'Knob gives 0-3.3 V on GPIO34 (ADC1). The fan stays off until the knob has been turned to zero once (interlock).',
     ['RV1', 'C3'], None),
    ('BMP280 #1 (U5) and MPU6050 (U6) on the 3.3 V I2C bus',
     'BMP280 #1 in the sealed P10 pod over the settling-chamber static tap. CSB-VCC and SDO-GND links on the back pads cross, '
     'so raise / insulate one (I2C, 0x76). GY-521: AD0 low on the module (0x68), no wire. U5 keeps its I2C pull-ups unless the bus '
     'check (bring-up A) reads under 2.2 kOhm - then lift them too.',
     ['U5', 'U6'], None),
    ('BMP280 #2 (U10, 0x77): airspeed pair, inside the balance box',
     'Airspeed pair (dp = p_U5 - p_U10), 0x77 via CSB-VCC + SDO-VCC links. BEFORE fitting: lift its SDA / SCL pull-ups (see below).',
     ['U10'], None),
    ('HX711 (U4) and load cell (LC1)',
     'HX711 inside the balance box on wall M28 (X 300-334 mm, Y 31-35 mm); 4 x 30 cm M-F jumpers out through the Ø6 mm M28 hole '
     '(X 341, Y 38, Z 42.5 mm), shared with the 4 U10 leads. 5 V; DT/SCK via U3 ch 3-4.',
     ['U4', 'LC1'], None),
    ('Ambient NTC divider: R6, RT1, C4',
     '3V3 -> R6 10k -> NTC_AMB (GPIO35) -> RT1 HaiWang MF58 10 k B3950 (glass axial) -> GND; C4 100 nF. About 1.65 V at 25 C.',
     ['R6', 'RT1', 'C4'], None),
    ('Heated probe: R7, RT2, R8, R9, C5',
     'HOLD - build only after the bead power rating is confirmed. 12 V parts (R7, R8) live on the perfboard; R9/C5 sit at the ESP32.',
     ['R7', 'RT2', 'R8', 'R9', 'C5'], 'HOLD'),
    ('Optional servo: LM2596 U9 (SG90 supply) and SG90 (J4)',
     'LM2596 U9 (2nd of the 2 bought) set to 5.0 V on switched 12 V; its capacitors replace C2. GPIO18 signal direct (3.3 V) - bench-check: '
     '3.3 V signal is not guaranteed by the SG90 listing.',
     ['U9', 'J4'], 'OPTIONAL'),
]


def _hole(ep):
    """Breadboard hole at the far end of the first wire leaving a module pin, e.g. 'c28' or 'TOP-3V3@34'."""
    w = M.WIRE_BY_ID[M.wid(ep)]
    return (w['to'] if w['frm'] == ep else w['frm'])[3:]


# extra notes printed under a part's pin table (R3.2: where U10 sits and how it is wired)
def _u10_notes():
    hx = M.wids_where(lambda w: w['frm'].startswith('U4.') and M.csv_key(w['frm'])[1] in ('VCC', 'SCK', 'DT', 'GND'))
    lead = lambda pin: M.wid('U10.' + pin)
    l2 = M.WIRE_BY_ID[M.wid('BB:a28')]
    return [
        'Address: solder links %s (CSB -> VCC, I2C mode) and %s (SDO -> VCC) on the back pads give 0x77. U5 keeps SDO -> GND '
        '(0x76). The I2C scan must show both 0x76 and 0x77.' % (lead('CSB'), lead('SDO')),
        'Where: foam-taped to the inside of the +Y balance-box wall M28 at X 336-351 mm, Y 32-35 mm, Z 52-63.5 mm (just above '
        'the Ø6 mm cable hole), header up. It reads the test-section static pressure through the Ø8 mm sting hole.',
        'Leads: %s-%s are 30 cm M-F jumpers; they leave through the Ø6 mm M28 cable hole together with the HX711 leads (%s-%s). '
        'Seal the hole with Blu-Tack: the box must stay airtight except for the sting hole.' % (lead('VCC'), lead('SDA'), hx[0], hx[-1]),
        'Breadboard: VCC / GND on the top rails at column %s (rail column 30 lies under the flat rail bridges %s / %s); SCL in %s '
        '(SCL bus carried to column 28 by link %s = %s, a26 -> a28); SDA in %s, the SDA strip of U3 LV1 (joined to column 25 by %s). '
        'Column 24 is not usable: it lies under flat wire %s.'
        % (_hole('U10.VCC').split('@')[1], M.wid('BB:TOP-GND@29'), M.wid('BB:TOP-3V3@29'), _hole('U10.SCL'), l2['alias'], l2['id'],
           _hole('U10.SDA'), M.wid('BB:d36'), M.WIRE_BY_ID[M.wid('BB:TOP-3V3@24')]['alias']),
        'Pull-ups (R3.2, PENDING_CHANGES row 6): with every module keeping its pull-ups the LCD lines would sink 3.22 mA through U3 '
        '(limit 3 mA). So, module unpowered: meter on 20 kOhm, find the resistor that joins SDA to VCC (about 10 kOhm) and the one that '
        'joins SCL to VCC, and lift both (iron + tweezers, or break them off with a craft knife). Leave the CSB / SDO resistors. Check: '
        'SDA-VCC and SCL-VCC now read far above 10 kOhm. Then do the bus check in bring-up section A (2.2-4.0 kOhm).',
        'Airspeed: dp = p_U5 - p_U10 = DP_K x 0.5 rho v^2 (DP_K = 1.05). The firmware learns the dp zero with the fan stopped; '
        'bench test B6 in Calibration_and_Uncertainty.md.',
    ]


def _spec_inst(name):
    return next(i for i in M.SPEC['instances'] if i['name'] == name)


def _spec_box(inst):
    """(x0, z0, dx, dz) of a box part placed with u = +X (CAD global mm), as seen on an X-Z view."""
    d = M.SPEC['parts'][inst['part']]['features'][0]['d']
    return inst['origin'][0], inst['origin'][2], d[0], d[2]


def _dim(pen, x1, y1, x2, y2, text, side=1, off=4.0):
    """Dimension line with end ticks and a label (text must carry its unit)."""
    from wg_draw import HexColor as _H
    col = _H('#B3261E')
    if abs(y1 - y2) < 1e-6:                 # horizontal
        y = y1 + side * off
        pen.line(x1, y1, x1, y + side * 1.2, col, 0.3)
        pen.line(x2, y2, x2, y + side * 1.2, col, 0.3)
        pen.line(x1, y, x2, y, col, 0.4)
        for x in (x1, x2):
            pen.line(x - 0.8, y + 0.8, x + 0.8, y - 0.8, col, 0.5)
        pen.text((x1 + x2) / 2, y - 0.9 if side < 0 else y + 3.0, text, 7.2, 'AB', col, 'c')
    else:                                   # vertical
        x = x1 + side * off
        pen.line(x1, y1, x + side * 1.2, y1, col, 0.3)
        pen.line(x2, y2, x + side * 1.2, y2, col, 0.3)
        pen.line(x, y1, x, y2, col, 0.4)
        for y in (y1, y2):
            pen.line(x - 0.8, y + 0.8, x + 0.8, y - 0.8, col, 0.5)
        pen.text(x + side * 1.4, (y1 + y2) / 2 + 1.2, text, 7.2, 'AB', col, 'l' if side > 0 else 'r')


def u10_sketch(pen, px, py):
    """1:1 view of the inside face of the +Y balance-box wall M28 with the HX711, U10 and the cable hole (from the CAD)."""
    from wg_draw import HexColor as _H
    wall = _spec_inst('M28 Balance box side +Y')
    ww, wh = M.SPEC['parts']['M28']['outline'][2]
    hole = M.SPEC['parts']['M28']['holes'][0]
    X0, Z0 = wall['origin'][0], wall['origin'][2]
    sx = lambda X: px + (X - X0)                     # 1 mm on paper = 1 mm on the part (A3 print)
    sy = lambda Z: py + (Z0 + wh - Z)
    pen.text(px, py - 16, 'U10 on wall M28 (1:1 on A3)', 9.5, 'AB')
    pen.text(px, py - 11.8, 'Seen from inside the box, flow (+X) to the right. CAD positions (tunnel_spec.json).', 7.2, 'A', MUTED)
    pen.rect(sx(X0), sy(Z0 + wh), ww, wh, stroke=INK, fill=_H('#EEF3F7'), lw=0.7)
    pen.text(sx(X0) + 1.5, sy(Z0) - 1.5, 'M28 +Y (inside face)', 6.8, 'A', MUTED)
    hx, hz = X0 + hole['c'][0], Z0 + hole['c'][1]
    r = hole['d'] / 2
    pen.circle(sx(hx), sy(hz), r, stroke=INK, fill=_H('#FFFFFF'), lw=0.6)
    boxes = [(_spec_inst('R04 HX711 module'), 'U4 HX711', _H('#DCEFD9')),
             (_spec_inst('R14 BMP280 #2 (U10, 0x77) in the balance box'), 'U10', _H('#E7DDF3'))]
    geo = {}
    for inst, lab, fill in boxes:
        x0, z0, dx, dz = _spec_box(inst)
        geo[lab] = (x0, z0, dx, dz)
        pen.rect(sx(x0), sy(z0 + dz), dx, dz, stroke=INK, fill=fill, lw=0.6, r=0.6)
        pen.text(sx(x0) + dx / 2, sy(z0) - dz / 2 + 1.2, lab, 7.5, 'AB', INK, 'c')
    # header pins: HX711 4 pins at its +X end, U10 6 pins along its top edge
    x0, z0, dx, dz = geo['U4 HX711']
    for i in range(4):
        pen.rect(sx(x0 + dx) - 2.2, sy(z0 + dz / 2 + 3.81 - 2.54 * i) - 0.6, 1.2, 1.2, stroke=None, fill=INK)
    x0, z0, dx, dz = geo['U10']
    for i in range(6):
        pen.rect(sx(x0 + dx / 2 - 6.35 + 2.54 * i) - 0.6, sy(z0 + dz) + 1.0, 1.2, 1.2, stroke=None, fill=INK)
    # U10 leads down to the cable hole (drawn round the module's upstream side)
    pen.wire([(sx(x0 + dx / 2), sy(z0 + dz) + 1.6), (sx(x0 + dx / 2), sy(z0 + dz) - 2.5)], 'blue', 0.9)
    pen.wire([(sx(x0 + dx / 2), sy(z0 + dz) - 2.5), (sx(x0 - 2.5), sy(z0 + dz) - 2.5), (sx(x0 - 2.5), sy(hz)),
              (sx(hx) - r + 0.8, sy(hz))], 'blue', 0.9, dash=(1.4, 0.9))
    pen.text(sx(x0 - 2.5) - 1.5, sy(z0) + 1.5, '%s-%s leads' % (M.wid('U10.VCC'), M.wid('U10.SDA')), 6.5, 'A', INK, 'r')
    pen.text(sx(x0 - 2.5) - 1.5, sy(z0) + 4.4, 'to the hole', 6.5, 'A', INK, 'r')
    # dimensions (mm on every one)
    _dim(pen, sx(X0), sy(Z0 + wh), sx(X0 + ww), sy(Z0 + wh), '%g mm' % ww, side=-1)
    _dim(pen, sx(X0), sy(Z0 + wh), sx(X0), sy(Z0), '%g mm' % wh, side=-1, off=4.5)
    _dim(pen, sx(hx), sy(hz), sx(X0 + ww), sy(hz), '%g mm' % (ww - hole['c'][0]), side=1, off=5.0)
    _dim(pen, sx(hx), sy(hz), sx(hx), sy(Z0), '%g mm' % hole['c'][1], side=1, off=ww - hole['c'][0] + 4.0)
    pen.text(sx(hx) - r - 1.0, sy(hz) + r + 3.2, 'Ø%g mm cable hole' % hole['d'], 6.8, 'AB', INK, 'r')
    _dim(pen, sx(x0), sy(z0 + dz), sx(x0 + dx), sy(z0 + dz), '%g mm' % dx, side=-1, off=6.5)
    _dim(pen, sx(x0 + dx), sy(z0 + dz), sx(x0 + dx), sy(z0), '%g mm' % dz, side=1, off=3.0)
    _dim(pen, sx(hx), sy(z0), sx(hx), sy(hz + r), '%g mm' % round(z0 - hz - r, 1), side=1, off=0.0)
    pen.text(sx(X0) + ww / 2, sy(Z0) + 7.5, 'U10 lower edge %g mm above the hole; header (6 pins) on top' % round(z0 - hz - r, 1),
             7.2, 'A', MUTED, 'c')
    return sy(Z0) + 9


PART_NOTES = {'U10': _u10_notes}
PART_SKETCH = {'U10': u10_sketch}


def module_page(pen, spec):
    title, caption, refs, status = spec
    pen.header(title, caption, status)
    x, w = MARGIN, PAGE_W - 2 * MARGIN
    y = 37
    total = sum(table_height(pen, r, w) for r in refs)
    size = 9.5
    if total > PAGE_H - 22 - y:
        size = 8.8
    for i, ref in enumerate(refs):
        y = pin_table(pen, x, y, w, ref, size=size, header=(i == 0 or len(M.FOOTPRINT[ref][0][1]) > 3))
    for ref in refs:
        if ref in PART_NOTES:
            nw = w - 120 if ref in PART_SKETCH else w       # notes left, 1:1 sketch right
            if ref in PART_SKETCH:
                PART_SKETCH[ref](pen, x + nw + 22, y + 26)
            pen.text(x, y + 2, '%s: where it sits and how it is wired' % ref, 12, 'AB')
            y += 8.5
            for n in PART_NOTES[ref]():
                y = pen.para(x, y, '-  ' + n, nw, 10, 'A', INK, 4.6) + 1.6
    return y


# ------------------------------------------------------------------ ESP32 page
def esp32_page(pen):
    pen.header('ESP32 DevKit V1 (U1): every header pin',
               'Owned DevKit V1, 30-pin, micro-USB (classic WROOM-32). Laptop USB only. Check the silkscreen against this map.')
    half = (PAGE_W - 2 * MARGIN - 8) / 2
    cols = [('Pin', 0.15), ('Wire', 0.13), ('Goes to', 0.30), ('Reaches / does', 0.42)]
    for side, x0 in zip(M.FOOTPRINT['U1'][:2], (MARGIN, MARGIN + half + 8)):
        name, pins = side
        widths = [half * f for _, f in cols]
        xs = [x0]
        for wd in widths[:-1]:
            xs.append(xs[-1] + wd)
        y = 38
        pen.text(x0, y, name, 11, 'AB')
        y += 3
        for (n, _), cx in zip(cols, xs):
            pen.text(cx + 1, y + 3.6, n.upper(), 7.5, 'AB', FAINT)
        y += 5
        pen.line(x0, y, x0 + half, y, RULE, 0.5)
        for i, pin in enumerate(pins):
            cells = _row_cells('U1', pin)
            h = 9.4
            if i % 2:
                pen.rect(x0, y, half, h, stroke=None, fill=ZEBRA)
            used = bool(cells['conns'])
            col = INK if used else MUTED
            col_n = M.ESP_COL0 + i
            hole = ('b%d' if side is M.FOOTPRINT['U1'][0] else 'j%d') % col_n
            pen.text(xs[0] + 1, y + 4.5, cells['label'], 10, 'AB', col)
            pen.text(xs[0] + 1, y + 8.0, 'hole ' + hole, 7.5, 'M', MUTED)
            if used:
                conn = cells['conns'][-1]
                prim, sec, colour, tag = _goes_to(conn)
                if conn['kind'] == 'leg':
                    # header pin itself sits in the hole; show the wire that leaves its strip
                    prim, sec, colour, tag = _strip_exit('U1', pin)
                if colour:
                    pen.wire([(xs[1], y + h / 2), (xs[2] - 2, y + h / 2)], colour, 1.8)
                    pen.text(xs[1] + 1, y + h / 2 - 1.3, tag, 7, 'AB', MUTED)
                pen.text(xs[2] + 1, y + 4.5, pen.clip(prim, widths[2] - 2, 9, 'AB'), 9, 'AB', col)
                pen.text(xs[2] + 1, y + 8.0, pen.clip(sec, widths[2] - 2, 7.8, 'A'), 7.8, 'A', MUTED)
                pen.text(xs[3] + 1, y + 4.5, pen.clip(cells['reach'] or '-', widths[3] - 2, 8.8, 'A'), 8.8, 'A', col)
                pen.text(xs[3] + 1, y + 8.0, pen.clip(cells['what'], widths[3] - 2, 7.8, 'A'), 7.8, 'A', MUTED)
            else:
                pen.text(xs[2] + 1, y + 5.6, 'not used', 9, 'AI', MUTED)
                pen.text(xs[3] + 1, y + 5.6, pen.clip(cells['what'], widths[3] - 2, 8.5, 'A'), 8.5, 'A', MUTED)
            y += h
        pen.line(x0, y, x0 + half, y, RULE, 0.5)
    # USB row + notes
    y += 6
    usb = M.connections('U1', 'USB')[0]
    pen.text(MARGIN, y + 4, 'USB connector', 10, 'AB')
    pen.wire([(MARGIN + 30, y + 3), (MARGIN + 58, y + 3)], 'usb', 1.8)
    pen.text(MARGIN + 31, y + 1.7, usb['wire']['id'], 7, 'AB', MUTED)
    pen.text(MARGIN + 60, y + 4, 'Laptop USB port: power + serial. This is the ONLY supply for the ESP32.', 10, 'A')
    y += 9
    notes = [
        'Top header pins sit in row b; each has ONE free hole in row a (the ESP32 covers rows c-i). Bottom header pins sit in row j and have NO free hole.',
        'So 3V3, GPIO21, GPIO22 (and optional GPIO18) leave the bottom header through flat wires FJ1-FJ4 (22 AWG solid U-kit pieces, re-bent into an L) laid under the board BEFORE it is pushed in.',
        'VIN is left empty. Never feed 5V_AUX or USB 5 V into it. GPIO34/35 are input-only (fine for the knob and NTC).',
    ]
    for n in notes:
        y = pen.para(MARGIN, y + 3, '-  ' + n, PAGE_W - 2 * MARGIN, 9.5, 'A', INK)


def _strip_exit(ref, pin):
    """For a header pin sitting in a breadboard hole, find the wire leaving its strip."""
    ep = '%s.%s' % (ref, pin)
    hole = [h for e, b, h in M.PLACE if e == ep][0]
    node = M.bb_node(hole)
    for w in M.WIRES:
        for a, b in ((w['frm'], w['to']), (w['to'], w['frm'])):
            if a.startswith('BB:') and M.bb_node(a[3:]) == node:
                p, s = M.ep_text(b)
                tag = w['id'] + (' ' + w['alias'] if w['alias'] else '')
                return '%s -> %s' % (a[3:], p), s, draw_colour(w), tag
    return 'hole ' + hole, '', None, ''


def module_page_fns():
    """One page per spec; a spec that does not fit continues on a second page."""
    meas = Pen(None)
    w = PAGE_W - 2 * MARGIN
    avail = PAGE_H - 20 - 37
    fns = []
    for title, caption, refs, status in MODULE_PAGES:
        chunks, cur, h = [], [], 0
        for ref in refs:
            th = table_height(meas, ref, w, header=True)
            if cur and h + th > avail:
                chunks.append(cur)
                cur, h = [], 0
            cur.append(ref)
            h += th
        chunks.append(cur)
        for i, chunk in enumerate(chunks):
            t = title if i == 0 else title + ' (continued)'
            fns.append(lambda p, spec=(t, caption, chunk, status): module_page(p, spec))
    return fns
