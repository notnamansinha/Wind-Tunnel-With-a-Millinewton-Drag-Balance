"""Breadboard top view and the 12 V perfboard layout."""
import math

import wg_model as M
from wg_draw import (PAGE_W, PAGE_H, MARGIN, INK, MUTED, FAINT, RULE, PANEL, BOARD, HOLE, WIRE_RGB, OUTLINED,
                     STATUS_STYLE, HexColor)
from wg_modules import draw_colour
from reportlab.lib.colors import Color

P_ = 5.95                   # mm on paper per 2.54 mm hole pitch
BX, BY = 15.0, 66.0         # breadboard top-left corner on the page
ROW_OFF = {'TOP-GND': 1.6, 'TOP-3V3': 2.6, 'a': 4.4, 'b': 5.4, 'c': 6.4, 'd': 7.4, 'e': 8.4,
           'f': 11.4, 'g': 12.4, 'h': 13.4, 'i': 14.4, 'j': 15.4, 'BOT-5V': 17.4, 'BOT-GND': 18.4}
BOARD_H = 20.0 * P_
BOARD_W = 65.0 * P_
BODY = {'R': HexColor('#E9D8B4'), 'C': HexColor('#F2D46B'), 'CE': HexColor('#2F3A4A')}
STATUS_EDGE = {'HOLD': HexColor('#C27C00'), 'OPTIONAL': HexColor('#2F6699'), 'DNP': HexColor('#888888')}


def X(col):
    return BX + (col + 0.6) * P_


def Yr(row):
    return BY + ROW_OFF[row] * P_


def hole_xy(h):
    t, r, c = M.bb_parse(h)
    return X(c), Yr(r)


def ep_xy(ep):
    return hole_xy(ep[3:])


def _status(ref):
    return M.PARTS[ref]['status'] if ref in M.PARTS else 'OK'


def _dash(st):
    return (1.6, 1.0) if st in ('HOLD', 'OPTIONAL', 'DNP') else None


def _rot_rect(pen, p1, p2, length, width, fill, edge=INK, dash=None, lw=0.5):
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1) or 1
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    pts = [(cx + ux * s * length / 2 + nx * t * width / 2, cy + uy * s * length / 2 + ny * t * width / 2)
           for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    pen.poly(pts, edge, lw, dash=dash, fill=fill, close=True)
    return cx, cy, nx, ny


LABEL_OFF = {'R1': (0, -3.2), 'R2': (3.6, 0), 'R3': (3.6, 0), 'R6': (-3.4, 0), 'C4': (3.4, 0.8), 'R9': (-3.4, 0),
             'C5': (3.4, 0.8), 'C3': (3.4, 0), 'R4': (-3.0, -1.0), 'R5': (3.0, -1.0), 'R10': (-3.2, 0.5),
             'R11': (3.2, 0.5), 'R7': (4.5, 0), 'R8': (4.5, 0)}


def two_leg_part(pen, ref, p1, p2, kind, label_side=1, label=None):
    st = _status(ref)
    edge = STATUS_EDGE.get(st, INK)
    pen.line(p1[0], p1[1], p2[0], p2[1], HexColor('#7A7A7A'), 0.7)
    L = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    if kind == 'R':
        cx, cy, nx, ny = _rot_rect(pen, p1, p2, min(L * 0.6, 8.5), 2.6, BODY['R'], edge, _dash(st))
    else:
        cx, cy, nx, ny = _rot_rect(pen, p1, p2, min(L * 0.45, 4.2), 3.0, BODY['C'], edge, _dash(st))
    for p in (p1, p2):
        pen.circle(p[0], p[1], 0.75, stroke=None, fill=HexColor('#555555'))
    lab = label or ref
    dx, dy = LABEL_OFF.get(ref, (nx * 3.6 * label_side, ny * 3.6 * label_side))
    anchor = 'l' if dx > 1 else ('r' if dx < -1 else 'c')
    pen.text(cx + dx, cy + dy + 1.2, lab, 6.8, 'AB', edge if st != 'OK' else INK, anchor)


def draw_board(pen):
    # body
    pen.rect(BX, BY, BOARD_W, BOARD_H, stroke=HexColor('#B8B2A4'), fill=BOARD, lw=0.8, r=2.5)
    pen.rect(BX + 2, BY + (ROW_OFF['e'] + 0.9) * P_, BOARD_W - 4, 1.2 * P_, stroke=None, fill=HexColor('#E6E1D5'))
    # rail stripes
    for rail, colr in (('TOP-GND', '#2B6CB0'), ('TOP-3V3', '#C53030'), ('BOT-5V', '#C53030'), ('BOT-GND', '#2B6CB0')):
        y = Yr(rail)
        off = -0.55 * P_ if rail.startswith('TOP') and rail.endswith('GND') else 0.55 * P_
        if rail == 'TOP-3V3':
            off = 0.55 * P_
        if rail == 'BOT-5V':
            off = -0.55 * P_
        pen.line(X(1.5), y + off, X(31.0), y + off, HexColor(colr), 0.6)
        pen.line(X(32.0), y + off, X(61.5), y + off, HexColor(colr), 0.6)
        pen.text(BX + 1.5, y + 1.1, {'TOP-GND': 'GND', 'TOP-3V3': '3V3', 'BOT-5V': '5V', 'BOT-GND': 'GND'}[rail],
                 6.5, 'AB', HexColor(colr))
        for c in M.RAIL_COLS:
            pen.rect(X(c) - 0.55, y - 0.55, 1.1, 1.1, stroke=None, fill=HOLE)
    # rail break marks
    for rail in M.RAILS:
        y = Yr(rail)
        pen.line(X(31.5), y - 1.6, X(31.5), y + 1.6, HexColor('#B3261E'), 0.8)
    # terminal holes
    for c in range(1, M.NCOLS + 1):
        for r in 'abcdefghij':
            pen.rect(X(c) - 0.55, Yr(r) - 0.55, 1.1, 1.1, stroke=None, fill=HOLE)
        if c == 1 or c % 5 == 0 or c in USED_COLS:
            pen.text(X(c), BY + 0.75 * P_, str(c), 5.5, 'A', MUTED, 'c')
            pen.text(X(c), BY + BOARD_H - 0.35 * P_, str(c), 5.5, 'A', MUTED, 'c')
    for r in 'abcdefghij':
        pen.text(BX + 2.2, Yr(r) + 0.9, r, 6.5, 'AB', MUTED)
        pen.text(BX + BOARD_W - 2.2, Yr(r) + 0.9, r, 6.5, 'AB', MUTED, 'r')


USED_COLS = set()
for (_b, _h) in M.OCC:
    if _b == 'BB':
        USED_COLS.add(M.bb_parse(_h)[2])


def draw_esp32(pen):
    x1, x2 = X(2.85), X(23.15)
    edge = 1.45 / 2.54 * P_
    y1, y2 = Yr('b') - edge, Yr('j') + edge
    pen.rect(x1, y1, x2 - x1, y2 - y1, stroke=HexColor('#1F2937'), fill=Color(0.12, 0.16, 0.22, alpha=0.13),
             lw=0.9, r=1.5)
    pen.rect(x1 - 2.2, (y1 + y2) / 2 - 4.5, 3.6, 9, stroke=INK, fill=HexColor('#C9CED6'), lw=0.6, r=0.6)
    pen.text(x1 + 3.2, (y1 + y2) / 2 + 1.0, 'USB', 6.5, 'AB', INK, 'l')
    pen.text((x1 + x2) / 2, Yr('d') + 1.0, 'U1  ESP32 DevKit V1 (covers rows c-i)', 8, 'AB', INK, 'c')
    pen.text((x1 + x2) / 2, Yr('d') + 4.6, 'USB end toward column 1', 6.5, 'A', MUTED, 'c')
    for ep, b, h in M.PLACE:
        if not ep.startswith('U1.'):
            continue
        x, y = hole_xy(h)
        pin = ep.split('.', 1)[1]
        used = not pin.startswith('x:')
        pen.rect(x - 1.0, y - 1.0, 2.0, 2.0, stroke=INK, fill=HexColor('#F5C542') if used else HexColor('#D8D8D8'), lw=0.4)
        lab = M.pin_label('U1', pin).replace('GPIO', '')
        ty = y + 3.6 if h[0] == 'b' else y - 2.0
        pen.text(x, ty, lab, 5.2, 'AB' if used else 'A', INK if used else MUTED, 'c')


def draw_module(pen, ref, c0):
    st = _status(ref)
    edge = STATUS_EDGE.get(st, INK)
    x1, x2 = X(c0 - 0.5), X(c0 + 5.5)
    y1, y2 = Yr('e') - 1.6, Yr('g') + 1.6
    # 0.5 in variant: HV pins one row lower (row h) - drawn as a dashed outline
    pen.rect(x1 - 0.6, y1 - 0.6, x2 - x1 + 1.2, Yr(M.U3_HV_ROW_ALT) + 1.6 - y1 + 1.2, stroke=MUTED, lw=0.5, r=1,
             dash=(1.2, 1.0))
    for i in range(6):
        pen.circle(X(c0 + i), Yr(M.U3_HV_ROW_ALT), 0.7, stroke=MUTED, lw=0.4)
    pen.text(x1 - 1.6, Yr(M.U3_HV_ROW_ALT) + 1.0, '0.5 in board: HV pins in row h', 5.4, 'AI', MUTED, 'r')
    pen.rect(x1, y1, x2 - x1, y2 - y1, stroke=edge, fill=HexColor('#DCE9DD'), lw=0.8, r=1, dash=_dash(st))
    pen.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.2, '%s converter' % ref, 6.5, 'AB', edge, 'c')
    for side, row in zip(M.FOOTPRINT[ref], 'eg'):
        for i, pin in enumerate(side[1]):
            x, y = X(c0 + i), Yr(row)
            used = not pin.startswith('x:')
            pen.rect(x - 0.9, y - 0.9, 1.8, 1.8, stroke=INK, fill=HexColor('#F5C542') if used else HexColor('#D8D8D8'),
                     lw=0.4)
            lab = pin[2:] if pin.startswith('x:') else M.pin_label(ref, pin)
            lab = lab.replace('GND', 'G')
            ty = y - 1.6 if row == 'e' else y + 3.4
            pen.text(x, ty, lab, 5.2, 'AB' if used else 'A', INK if used else MUTED, 'c')


def draw_q1(pen):
    st = _status('Q1')
    xs = [X(46), X(47), X(48)]
    y = Yr('c')
    # TO-92 seen from above: round back toward row a, flat face toward row d / the viewer
    p = pen.c.beginPath()
    from wg_draw import P
    cx, r = xs[1], (xs[2] - xs[0]) / 2 + 1.4
    pen.c.saveState()
    pen.c.setFillColor(HexColor('#2B2B2B'))
    pen.c.setStrokeColor(INK)
    pen.c.wedge(P(cx - r), pen.Y(y + 1.2 + r * 0.55), P(cx + r), pen.Y(y + 1.2 - r * 0.55), 0, 180, stroke=1, fill=1)
    pen.c.restoreState()
    for x, lab in zip(xs, 'EBC'):
        pen.circle(x, y, 0.75, stroke=None, fill=HexColor('#DDDDDD'))
        pen.text(x, Yr('d') + 0.9, lab, 6, 'AB', INK, 'c')
    pen.text(xs[2] + 2.6, y + 1.6, 'Q1', 7, 'AB', INK, 'l')
    pen.text(xs[2] + 2.6, y + 4.4, 'flat face toward row d', 5.6, 'A', MUTED, 'l')


def draw_flat(pen, w):
    colour = draw_colour(w)
    pts = []
    for r, c in w['path']:
        pts.append((X(c), Yr('TOP-3V3') if r == 'rail' else Yr(r)))
    st = M.wire_status(w)
    pen.wire(pts, colour, 1.5, dash=(2.0, 1.2))
    for p in (pts[0], pts[-1]):
        pen.circle(p[0], p[1], 0.9, stroke=INK, fill=WIRE_RGB[colour], lw=0.4)
    lx, ly = pts[1]
    pen.text(lx + 1.2, ly + (2.6 if w['alias'] in ('FJ1', 'FJ3') else -1.0), w['alias'], 5.8, 'AB', INK)


def bezier_point(p0, p1, p2, p3, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1])


def label_box(pen, x, y, s, size=5.8, color=INK):
    w = pen.width(s, size, 'AB') + 1.4
    pen.rect(x - w / 2, y - size * 0.36 - 0.5, w, size * 0.36 + 1.2, stroke=None, fill=HexColor('#FFFFFF'))
    pen.text(x, y, s, size, 'AB', color, 'c')


def draw_jumpers(pen):
    long_ = []
    for w in M.WIRES:
        a, b = w['frm'], w['to']
        if not (a.startswith('BB:') and b.startswith('BB:')) or w['kind'] == 'flat':
            continue
        p1, p2 = ep_xy(a), ep_xy(b)
        colour = draw_colour(w)
        st = M.wire_status(w)
        dash = (2.0, 1.2) if st == 'OPTIONAL' else None
        ca, cb = M.bb_parse(a[3:])[2], M.bb_parse(b[3:])[2]
        if a[3] == 'a' and ca <= 20 and abs(cb - ca) > 10:
            long_.append((w, p1, p2, colour, dash))
            continue
        if '@' in a[3:] and '@' in b[3:] and M.bb_parse(a[3:])[1] == M.bb_parse(b[3:])[1]:
            # rail bridge: small arch over the break
            top = M.bb_parse(a[3:])[1].startswith('TOP')
            bow = -2.6 if M.bb_parse(a[3:])[1] in ('TOP-GND', 'BOT-5V') else 2.6
            pen.wire_curve(p1[0], p1[1], p2[0], p2[1], colour, 1.2, bow=bow)
            continue
        same_row = abs(p1[1] - p2[1]) < 0.1
        bow = -2.2 if same_row else 0.0
        if same_row and abs(ca - cb) > 6:
            bow = -3.4 if ca == 25 else -5.2
        pen.wire_curve(p1[0], p1[1], p2[0], p2[1], colour, 1.25, bow=bow, dash=dash)
        for p in (p1, p2):
            pen.circle(p[0], p[1], 0.8, stroke=INK, fill=WIRE_RGB[colour], lw=0.35)
        if w['alias']:                       # named hop (R3.2 link L2): label it above its arc
            label_box(pen, (p1[0] + p2[0]) / 2, min(p1[1], p2[1]) - 3.2, '%s %s' % (w['alias'], w['id']), 5.4)
    # ESP32 jumpers: arcs above the board, longest highest
    long_.sort(key=lambda t: -abs(t[2][0] - t[1][0]))
    for i, (w, p1, p2, colour, dash) in enumerate(long_):
        apex = 30 + i * 3.4
        c1, c2 = (p1[0] + 2, apex), (p2[0] - 2, apex)
        rgb = WIRE_RGB[colour]
        if colour in OUTLINED:
            pen.bezier(p1[0], p1[1], c1[0], c1[1], c2[0], c2[1], p2[0], p2[1], INK, 2.0, dash)
        pen.bezier(p1[0], p1[1], c1[0], c1[1], c2[0], c2[1], p2[0], p2[1], rgb, 1.3, dash)
        for p in (p1, p2):
            pen.circle(p[0], p[1], 0.8, stroke=INK, fill=rgb, lw=0.35)
        lx, ly = bezier_point(p1, c1, c2, p2, 0.5)
        net = M.wire_net(w)
        label_box(pen, lx, ly + 1.0, '%s  %s' % (w['id'], net), 5.6)


def draw_offboard(pen):
    """Coloured dots where module leads land, with a short tick pointing off the board."""
    for w in M.WIRES:
        for here, other in ((w['frm'], w['to']), (w['to'], w['frm'])):
            if here.startswith('BB:') and not other.startswith('BB:'):
                x, y = ep_xy(here)
                colour = draw_colour(w)
                top = Yr(M.bb_parse(here[3:])[1]) < Yr('e') + 1 if '@' not in here else here[3:].startswith('TOP')
                dy = -2.4 if top else 2.4
                pen.wire([(x, y), (x + 1.6, y + dy)], colour, 1.0)
                pen.circle(x, y, 1.05, stroke=INK, fill=WIRE_RGB[colour], lw=0.45)


def draw_parts(pen):
    two = [('R1', 'R', 1), ('R2', 'R', 1), ('R3', 'R', 1), ('R6', 'R', 1), ('R9', 'R', 1), ('R4', 'R', -1),
           ('R5', 'R', 1), ('R10', 'R', -1), ('R11', 'R', 1), ('C3', 'C', 1), ('C4', 'C', -1), ('C5', 'C', -1)]
    for ref, kind, side in two:
        holes = [h for e, b, h in M.PLACE if e.startswith(ref + '.') and b == 'BB']
        p1, p2 = hole_xy(holes[0]), hole_xy(holes[1])
        two_leg_part(pen, ref, p1, p2, kind, side, ref)


def breadboard_page(pen):
    pen.header('Breadboard layout (top view, 830-point)',
               'Logic only: 3.3 V and 5 V. No 12 V on this board. Build order: flat wires FJ1-FJ4, then ESP32, '
               'then U3, parts, U-kit hops, jumpers, and last the module leads.')
    draw_board(pen)
    for w in M.WIRES:
        if w['kind'] == 'flat':
            draw_flat(pen, w)
    draw_esp32(pen)
    draw_module(pen, 'U3', M.U3_COL0)
    draw_parts(pen)
    draw_q1(pen)
    draw_jumpers(pen)
    draw_offboard(pen)
    # node labels inside the board
    for col, row, s in ((25, 'b', 'SDA'), (26, 'b', 'SCL')):
        pass
    _legend_below(pen)


def _lead_rows():
    rows = []
    for w in M.WIRES:
        for here, other in ((w['frm'], w['to']), (w['to'], w['frm'])):
            if here.startswith('BB:') and not other.startswith('BB:'):
                op, os_ = M.ep_text(other)
                h = here[3:]
                where = h if '@' not in h else M.RAIL_SHORT[h.split('@')[0]].replace(' rail', '') + ' @' + h.split('@')[1]
                rows.append((w, op, os_, where))
    return rows


_BR_ = M.wids_where(lambda w: (w['purpose'] or '').startswith('Bridge'))


def _legend_below(pen):
    y0 = BY + BOARD_H + 8
    pen.text(MARGIN, y0, 'Module leads that land on the breadboard (coloured dots)', 10.5, 'AB')
    rows = _lead_rows()
    ncol = 4
    per = (len(rows) + ncol - 1) // ncol
    colw = (PAGE_W - 2 * MARGIN) / ncol
    for i, (w, op, os_, where) in enumerate(rows):
        cx = MARGIN + (i // per) * colw
        cy = y0 + 6 + (i % per) * 4.55
        pen.swatch(cx, cy - 2.4, draw_colour(w), 5, 2.6)
        pen.text(cx + 6.5, cy, w['id'], 7.8, 'AB')
        pen.text(cx + 15, cy, where, 7.8, 'M', INK)
        lab = '%s  %s' % (op, os_) if os_ and os_ != 'off-board' else op
        pen.text(cx + 41, cy, pen.clip(lab, colw - 43, 7.8, 'A'), 7.8, 'A', MUTED)
    y = y0 + 8 + per * 4.55
    notes = [
        'ESP32 pins: top header (GPIO side) in row b, bottom header (3V3/I2C side) in row j, columns 6-20. Free holes: row a only, '
        'one per top-header pin (a6-a20). Rows c-i under the board are covered; bottom-header pins have no free hole.',
        'FJ1-FJ4 are 22 AWG solid U-kit pieces (re-bent into an L) laid flat under the ESP32 BEFORE it is pressed in; they bring '
        '3V3, SDA, SCL (and optional GPIO18) out to columns 24-27. FJ4 only if the servo is fitted. Other short hops = U-kit; '
        'ESP32 arcs and the knob = 20 cm M-M; module leads = 30 cm M-F (see the Stock column of the wire table).',
        'Rails: top = 3V3 (inner) / GND (outer); bottom = 5V_AUX (inner) / GND (outer). Red ticks = assumed mid-board break; '
        'the four bridge wires at columns 29-33 are fitted anyway - they only work if your break lies between columns 29 and 33. '
        'Check first: meter on continuity, probe each rail at col 2 and col 60; no beep = split, walk the probe to find the gap; '
        'if it is elsewhere, move the bridges to straddle it. %s joins the top and bottom GND rails.' % M.wid('BB:TOP-GND@42'),
        'U3 level converter: MEASURE THE ROW SPACING FIRST (between its two 6-pin rows). LV pins always go in row e, columns 36-41. '
        '0.4 in (10.2 mm) apart: HV pins in row g (as drawn). 0.5 in (12.7 mm) apart: HV pins in row h, same columns (dashed). '
        'Rows g and h of columns 36-41 are kept free, so no wire moves. R4/R5 and R10/R11 are DNP: holes reserved only.',
        'R3.2 (BMP280 #2, U10): link %s (%s, a26 -> a28, over a27) carries the SCL bus to column 28: U5.SCL %s moved from a26 to '
        'b28, U10.SCL %s in c28. U10.SDA %s goes in c36 (SDA strip of U3 LV1, joined to column 25 by %s); column 24 is not used '
        'because flat wire FJ1 lies over a24-e24. U10 VCC / GND (%s / %s) on the top rails at column 34 (rail holes 30 and 32 lie '
        'under the flat bridges %s-%s).'
        % (M.WIRE_BY_ID[M.wid('BB:a28')]['alias'], M.wid('BB:a28'), M.wid('U5.SCL'), M.wid('U10.SCL'), M.wid('U10.SDA'),
           M.wid('BB:d36'), M.wid('U10.VCC'), M.wid('U10.GND'), _BR_[0], _BR_[-1]),
        'Drawing key: dot with a short tick = a module lead plugs in here (list above); arcs above the board = ESP32 jumpers '
        'from row a; outlines dashed amber = HOLD, dashed blue = OPTIONAL, dashed grey = DNP. Hole-by-hole list: breadboard_holes.csv (next to this guide).',
    ]
    for n in notes:
        y = pen.para(MARGIN, y + 1.2, '-  ' + n, PAGE_W - 2 * MARGIN, 8.6, 'A', INK, 3.7)


# ------------------------------------------------------------------ perfboard
PB_P = 6.2
PBX, PBY = 118.0, 84.0
TRACK_COL = {'12V_SW': 'red', 'GND': 'black', 'HEAT_NODE': 'grey', 'NTC_HEAT': 'grey', '12V_FAN': 'red',
             'FAN_TACH': 'yellow', 'FAN_PWM': 'yellow', '12V_RAW': 'red', '12V_FUSED': 'red', '12V_PROT': 'red',
             'SERVO_GND': 'black', 'SERVO_5V_PWR': 'orange', 'SERVO_SIG': 'yellow'}
DASHED_TRACKS = {'HEAT_NODE', 'NTC_HEAT', 'SERVO_GND', 'SERVO_5V_PWR', 'SERVO_SIG'}
TRACK_LABEL = {   # track: (hole, dx, dy, text)
    '12V_SW': ('H4', 0, 4.6, '12V_SW track'), 'GND': ('R6', 0, 4.8, 'GND track'),
    '12V_FUSED': ('D12', -2.0, 1.2, '12V_FUSED'), '12V_PROT': ('E5', 0, 1.2, '12V_PROT'),
    'HEAT_NODE': ('L9', 0, -2.4, 'HEAT_NODE (HOLD)'), 'NTC_HEAT': ('P13', 0, 4.6, 'NTC_HEAT (HOLD)'),
    '12V_FAN': ('C20', -2.4, 1.2, '12V_FAN'), 'FAN_TACH': ('H23', 0, 4.8, 'TACH'), 'FAN_PWM': ('G23', 0, -2.4, 'PWM'),
}


def pbx(c):
    return PBX + (c - 0.5) * PB_P


def pby(r):
    return PBY + (M.PB_ROWS.index(r) + 0.5) * PB_P


def pb_xy(h):
    return pbx(int(h[1:])), pby(h[0])


def _box_mod(pen, x, y, w, h, title, sub, terms, edge=INK, dash=None):
    """Module box; terms = [(label, x, y)] terminal positions on its edges."""
    pen.rect(x, y, w, h, stroke=edge, fill=PANEL, lw=0.8, r=1.5, dash=dash)
    if abs(terms[0][2] - y) < 0.6:          # terminals on the top edge -> title lower
        pen.text(x + 2.5, y + h - 8, title, 9, 'AB')
        if sub:
            pen.text(x + 2.5, y + h - 3.6, sub, 7.5, 'A', MUTED)
    else:
        pen.text(x + 2.5, y + 5.5, title, 9, 'AB')
        if sub:
            pen.text(x + 2.5, y + 9.8, sub, 7.5, 'A', MUTED)
    for lab, tx, ty in terms:
        pen.circle(tx, ty, 1.4, stroke=INK, fill=HexColor('#D9D9D9'), lw=0.5)
        if abs(ty - (y + h)) < 0.6:
            pen.text(tx, ty - 2.6, lab, 7, 'AB', INK, 'c')
        elif abs(ty - y) < 0.6:
            pen.text(tx, ty + 4.4, lab, 7, 'AB', INK, 'c')
        else:
            pen.text(tx - 2.6, ty + 1.2, lab, 7, 'AB', INK, 'r')


def perfboard_page(pen):
    pen.header('12 V side: perfboard and power modules',
               'Perfboard 5 x 7 cm: COUNT THE HOLES FIRST - this plan needs 24 columns x 18 rows (A-R, 1-24). Thick lines = '
               'solder-bridge tracks (one net each). F1 (PCB fuse holder) and D1 sit ON this board.')
    W = pen.wire
    wid = {}
    for w in M.WIRES:
        for ep in (w['frm'], w['to']):
            wid.setdefault(ep, w['id'])
    # board
    w_pb, h_pb = M.PB_NCOLS * PB_P, len(M.PB_ROWS) * PB_P
    pen.rect(PBX - 2, PBY - 2, w_pb + 4, h_pb + 4, stroke=HexColor('#8C7A4F'), fill=HexColor('#EFE6CC'), lw=0.8, r=2)
    for r in M.PB_ROWS:
        pen.text(PBX - 3.6, pby(r) + 1, r, 6.5, 'AB', MUTED, 'r')
        for c in range(1, M.PB_NCOLS + 1):
            pen.circle(pbx(c), pby(r), 0.85, stroke=HexColor('#B59A57'), fill=HexColor('#FFFFFF'), lw=0.4)
    for c in range(1, M.PB_NCOLS + 1):
        pen.text(pbx(c), PBY + h_pb + 5.4, str(c), 5.8, 'A', MUTED, 'c')
    # tracks: join every pair of neighbouring holes in the same track
    for name, holes in M.PB_TRACKS.items():
        hs = set(holes)
        dash = (3, 1.2) if name in DASHED_TRACKS else None
        for h in holes:
            r, c = h[0], int(h[1:])
            ri = M.PB_ROWS.index(r)
            nbrs = ['%s%d' % (r, c + 1)]
            if ri + 1 < len(M.PB_ROWS):
                nbrs.append('%s%d' % (M.PB_ROWS[ri + 1], c))
            for n in nbrs:
                if n in hs:
                    (x1, y1), (x2, y2) = pb_xy(h), pb_xy(n)
                    W([(x1, y1), (x2, y2)], TRACK_COL[name], 3.0, dash=dash)
    for name, (h, dx, dy, lab) in TRACK_LABEL.items():
        x, y = pb_xy(h)
        pen.text(x + dx, y + dy, lab, 6.6, 'AB', INK, 'r' if dx < 0 else 'l')
    # parts
    for ref in ('R7', 'R8'):
        hs = [h for e, b, h in M.PLACE if e.startswith(ref + '.') and b == 'PB']
        two_leg_part(pen, ref, pb_xy(hs[0]), pb_xy(hs[1]), 'R', 1, '%s %s' % (ref, M.SHORT[ref]))
    # F1: PCB 5x20 fuse holder with lid, pins B3 (IN) / B12 (OUT); body 27 x 9.5 mm drawn to scale
    (x3, yb), (x12, _) = pb_xy('B3'), pb_xy('B12')
    cx, half_l, half_w = (x3 + x12) / 2, 13.5 / 2.54 * PB_P, 4.75 / 2.54 * PB_P
    pen.rect(cx - half_l, yb - half_w, 2 * half_l, 2 * half_w, stroke=INK, fill=Color(0.1, 0.12, 0.16, alpha=0.16),
             lw=0.8, r=1.5)
    pen.rect(cx - half_l + 6, yb - 2.2, 2 * half_l - 12, 4.4, stroke=HexColor('#7A7A7A'), fill=HexColor('#F4F4F4'),
             lw=0.4, r=2.0)
    for h in ('B3', 'B12'):
        x, y = pb_xy(h)
        pen.rect(x - 1.5, y - 1.5, 3.0, 3.0, stroke=INK, fill=HexColor('#C0C0C0'), lw=0.5)
    pen.text(cx, yb - half_w + 3.6, 'F1 1 A 5x20 fuse in PCB holder with lid', 7, 'AB', INK, 'c')
    pen.text(cx, yb + half_w - 1.6, 'pins B3 (IN) / B12 (OUT), 9 holes apart', 6.4, 'A', INK, 'c')
    # D1 1N5822 axial on row F: anode F12, band (cathode) F6
    (xa, ya), (xk, yk) = pb_xy('F12'), pb_xy('F6')
    pen.line(xa, ya, xk, yk, HexColor('#7A7A7A'), 1.0)
    dl = 9.5 / 2.54 * PB_P
    dcx = (xa + xk) / 2
    pen.rect(dcx - dl / 2, ya - 2.0, dl, 4.0, stroke=INK, fill=HexColor('#2B2B2B'), lw=0.5, r=0.8)
    pen.rect(dcx - dl / 2 + 1.0, ya - 2.0, 2.0, 4.0, stroke=None, fill=HexColor('#DDDDDD'))
    pen.text(dcx, ya + 5.6, 'D1 1N5822: A F12, band F6', 6.6, 'AB', INK, 'c')
    # C1 across the end of the 12V_SW row (H16) and the GND column (H17)
    (x1, y1), (x2, y2) = pb_xy('H16'), pb_xy('H17')
    pen.line(x1, y1, (x1 + x2) / 2 - 1, y1 - 2.6, HexColor('#7A7A7A'), 0.8)
    pen.line(x2, y2, (x1 + x2) / 2 + 1, y1 - 2.6, HexColor('#7A7A7A'), 0.8)
    pen.circle((x1 + x2) / 2, y1 - 5.2, 3.0, stroke=INK, fill=BODY['CE'], lw=0.6)
    pen.text(x1 - 2.0, y1 - 3.0, '+', 8, 'AB', WIRE_RGB['red'], 'c')
    pen.text(pbx(15.6), pby('G') - 1.8, 'C1 + H16 / - H17', 6.6, 'AB', INK, 'r')
    # headers J2 (fan) and J4 (servo plug)
    for e, b, h in M.PLACE:
        if e.startswith(('J2.', 'J4.')):
            x, y = pb_xy(h)
            pen.rect(x - 1.9, y - 1.9, 3.8, 3.8, stroke=INK, fill=HexColor('#2B2B2B'), lw=0.5)
            lab = e.split('.')[1]
            pen.text(x, y - 2.8, lab if e.startswith('J2') else lab[0], 6.5, 'AB', INK, 'c')
    fw = M.wids_where(lambda w: w['frm'].startswith('FAN1'))
    x, y = pb_xy('E22')
    pen.text(x + 4, y + 1.2, 'J2 fan header: fan plug pushes on here', 7.5, 'AB', INK)
    pen.text(x + 4, y + 4.8, '(%s-%s; pin 1 = GND = E19)' % (fw[0], fw[-1]), 7, 'A', MUTED)
    x, y = pb_xy('M24')
    pen.text(x + 4, y - 2.6, 'J4 servo plug (OPTIONAL)', 7.2, 'AB', STATUS_EDGE['OPTIONAL'])
    pen.text(x + 4, y + 0.9, 'brown M22, red M23, orange M24', 6.6, 'A', MUTED)

    def dot(h, colour):
        hx, hy = pb_xy(h)
        pen.circle(hx, hy, 1.15, stroke=INK, fill=WIRE_RGB[colour], lw=0.45)

    # ---- J1 (top left) and SW1 (left): J1 + -> B1 (12V_RAW) ; 12V_PROT F4 -> SW1 COM ; SW1 NO -> H2 (12V_SW)
    _box_mod(pen, 14, 40, 42, 18, 'J1 DC jack adapter', 'RIVER FOX 12 V / 2 A', [('-', 24, 58), ('+', 46, 58)])
    W([(46, 58), (46, pby('B')), pb_xy('B1')], 'red', 1.8)
    pen.text(48, pby('B') - 1.6, '%s 12V_RAW to the fuse holder' % wid['J1.1'], 7.2, 'AB', INK)
    sx, sy = 34, pby('E') - 2
    _box_mod(pen, sx, sy, 62, pby('I') - sy, 'SW1 rocker (panel)', 'KCD1-101, SPST',
             [('COM', sx + 62, pby('F')), ('NO', sx + 62, pby('H'))])
    W([(sx + 62, pby('F')), pb_xy('F4')], 'red', 1.8)
    pen.text(sx + 64, pby('F') - 1.6, '%s 12V_PROT' % wid['SW1.1'], 7.0, 'AB', INK)
    W([(sx + 62, pby('H')), pb_xy('H2')], 'red', 1.8)
    pen.text(sx + 64, pby('H') + 4.2, '%s 12V_SW' % wid['SW1.2'], 7.0, 'AB', INK)
    W([(24, 58), (24, pby('R') + 7), (pbx(2), pby('R') + 7), pb_xy('R2')], 'black', 1.8)
    pen.text(25.5, pby('K'), '%s GND' % wid['J1.2'], 7.2, 'AB', INK)
    for h, c in (('B1', 'red'), ('F4', 'red'), ('H2', 'red'), ('R2', 'black')):
        dot(h, c)

    # ---- top: INA219
    ix = pbx(13)
    _box_mod(pen, ix, 40, 62, 22, 'U7 INA219 (CJMCU-219)', 'measures fan power only, 0x40',
             [('VIN+', pbx(15), 62), ('VIN-', pbx(20), 62)])
    W([(pbx(15), 62), pb_xy('B15')], 'red', 1.8)
    W([(pbx(20), 62), pb_xy('A20')], 'red', 1.8)
    dot('B15', 'red')
    dot('A20', 'red')
    pen.text(pbx(15) + 1.5, 72, wid['U7.VIN+'], 7, 'AB', INK)
    pen.text(pbx(20) + 1.5, 72, wid['U7.VIN-'], 7, 'AB', INK)
    pen.text(ix + 66, 46, 'Logic header VCC / GND / SCL / SDA goes to the', 7.5, 'A', MUTED)
    pen.text(ix + 66, 50, 'breadboard (%s-%s, see the I2C page)' % (wid['U7.VCC'], wid['U7.SDA']), 7.5, 'A', MUTED)

    # ---- bottom: LM2596 U2 (5V_AUX) and the optional servo buck U9
    ly = PBY + h_pb + 18
    _box_mod(pen, pbx(1) - 4, ly, 70, 22, 'U2 LM2596 buck (5V_AUX)', 'set OUT to 5.00 V before connecting loads',
             [('IN+', pbx(1), ly), ('IN-', pbx(4), ly), ('OUT+', pbx(8), ly), ('OUT-', pbx(10), ly)])
    W([(pbx(1), ly), pb_xy('Q1')], 'red', 1.8)
    W([(pbx(4), ly), pb_xy('R4')], 'black', 1.8)
    dot('Q1', 'red')
    dot('R4', 'black')
    pen.text(pbx(1) - 1.8, ly - 5, wid['U2.IN+'], 7, 'AB', INK, 'r')
    pen.text(pbx(4) + 1.5, ly - 5, wid['U2.IN-'], 7, 'AB', INK)
    out_x = 300
    W([(pbx(8), ly), (pbx(8), ly - 7), (pbx(12), ly - 7), (pbx(12), ly + 30), (out_x, ly + 30)], 'orange', 1.8)
    W([(pbx(10), ly), (pbx(10), ly - 4), (pbx(13), ly - 4), (pbx(13), ly + 36), (out_x, ly + 36)], 'black', 1.8)
    pen.text(out_x + 2, ly + 31.2, '%s  5V_AUX' % wid['U2.OUT+'], 8, 'AB', INK)
    pen.text(out_x + 30, ly + 31.2, 'to breadboard bottom 5V rail @46 (M-F; header pin on the pad)', 8, 'A', INK)
    pen.text(out_x + 2, ly + 37.2, '%s  GND' % wid['U2.OUT-'], 8, 'AB', INK)
    pen.text(out_x + 30, ly + 37.2, 'to breadboard bottom GND rail @46', 8, 'A', INK)
    pen.text(pbx(1) - 4, ly + 27, 'IN+/IN- also take the U9 input wires (W87/W88) if the servo is fitted',
             7, 'AI', MUTED)
    ux = pbx(15) + 2
    opt = STATUS_EDGE['OPTIONAL']
    _box_mod(pen, ux, ly, 64, 22, 'U9 LM2596 (SG90 supply)', 'OPTIONAL - set OUT to 5.0 V first',
             [('IN+', ux + 6, ly), ('IN-', ux + 16, ly), ('OUT+', ux + 40, ly), ('OUT-', ux + 52, ly)],
             edge=opt, dash=(2.5, 1.5))
    pen.text(ux + 11, ly - 2.0, '%s/%s from U2 IN' % (wid['U9.IN+'], wid['U9.IN-']), 6.4, 'AB', opt, 'c')
    pen.text(ux + 46, ly - 2.0, '%s/%s to O24/P24' % (wid['U9.OUT+'], wid['U9.OUT-']), 6.4, 'AB', opt, 'c')

    # ---- RT2 (heated probe) leads, HOLD
    W([pb_xy('L10'), (pbx(11), pby('J'))], 'grey', 1.4, dash=(2.5, 1.5))
    dot('L10', 'grey')
    pen.text(pbx(11) + 1, pby('J') + 1.0, '%s RT2 lead 1 (HOLD)' % wid['RT2.1'], 6.8, 'AB', INK)
    W([(pbx(10), PBY + h_pb + 9.5), pb_xy('R10')], 'black', 1.4, dash=(2.5, 1.5))
    dot('R10', 'black')
    pen.text(pbx(10) - 1.5, PBY + h_pb + 9.5, '%s RT2 lead 2 (HOLD)' % wid['RT2.2'], 6.8, 'AB', INK, 'r')

    # ---- right: everything that leaves to the right edge
    rows = [('G24', 'yellow', 'FAN_PWM', 'to breadboard a48 (Q1 collector)', None, pby('G')),
            ('H24', 'yellow', 'FAN_TACH', 'to breadboard c50 (R3 / GPIO27)', None, pby('H')),
            ('N24', 'yellow', 'SERVO_3V3', 'from breadboard d27 (GPIO18, 3.3 V direct) - OPTIONAL', (2.5, 1.5), pby('N')),
            ('O24', 'orange', '5V_SERVO', 'servo pair: from LM2596 U9 OUT+ - OPTIONAL', (2.5, 1.5), pby('O')),
            ('P24', 'black', 'GND', 'servo pair: from LM2596 U9 OUT- - OPTIONAL', (2.5, 1.5), pby('P')),
            ('Q15', 'grey', 'NTC_HEAT', 'to breadboard d59 (R9 / C5 / GPIO32) - HOLD', (2.5, 1.5), PBY + h_pb + 9),
            ('R24', 'black', 'GND ref', 'to breadboard bottom GND rail @44', None, PBY + h_pb + 14)]
    for h, colour, net, dest, dash, yy in rows:
        x, y = pb_xy(h)
        if abs(y - yy) < 0.1:
            pts = [(x, y), (out_x, y)]
        else:
            pts = [(x, y), (x, yy), (out_x, yy)]
        W(pts, colour, 1.6, dash=dash)
        dot(h, colour)
        pen.text(out_x + 2, yy + 1.2, '%s  %s' % (wid['PB:' + h], net), 8, 'AB', INK)
        pen.text(out_x + 30, yy + 1.2, dest, 8, 'A', INK)

    # ---- notes: right panel (holder / CAD) and bottom (order, meter checks, stock)
    side = [
        'Count the holes first: the common 5 x 7 cm board has 24 x 18. If yours has 26 columns, leave columns 25-26 empty '
        'and start at column 1 on the DC-jack side; if it has fewer than 24 x 18, stop and re-plan.',
        'F1 holder: 2 pins about 22.6 mm apart = 9 holes (B3 to B12) - measure yours first. If its pins or the 1N5822 '
        'leads (~1.3 mm thick) do not pass the holes, open those holes with a 1.3-1.5 mm drill. Fuse in, lid closed; '
        'the 2 spare fuses stay in the kit.',
        'Orientation (matches the CAD): column 1 toward the DC jack (+X), row A toward the control panel (+Y). '
        'CAD R24 perfboard X 568-638: fuse holder %s; D1 %s. The old inline holder at X 645 is gone. INA219 X 462-488, '
        'LM2596 U2 X 520-563.' % (M.cad_box_text('F1'), M.cad_box_text('D1')),
    ]
    y = 66
    for n in side:
        y = pen.para(out_x - 6, y, '-  ' + n, PAGE_W - MARGIN - out_x + 6, 7.8, 'A', INK, 3.4) + 1.0
    y = ly + 42
    notes = [
        'Order: tracks first (12V_RAW B1-B3, 12V_FUSED B12-F12, 12V_PROT F4-F6, 12V_SW row H 1-16 + B15-G15 + column 1 I-Q, '
        'GND row R + columns 17 and 19; servo tracks only if fitted), then F1 holder, D1, C1 and J2, then the leads. '
        'R7/R8 are HOLD - leave H8/L8 and L12/P12 empty.',
        'Meter checks before power, INA219 leads (%s, %s) NOT yet fitted: 12V_SW to GND must NOT beep (C1 may chirp); J2 pin 1 '
        '(E19) to GND beeps; 12V_FAN (A20-E20) to 12V_SW must NOT beep (once the INA219 is wired it reads ~0.1 ohm - expected); '
        'D1 on diode test F12 to F6 about 0.2-0.4 V, reversed open.' % (wid['U7.VIN+'], wid['U7.VIN-']),
        'Stock: every 12 V and servo-supply lead is silicone 22 AWG, red = +, black = GND, soldered; G24, H24, R24 (and Q15, N24) '
        'get a header pin for a 30 cm M-F jumper. Tie leads to the base within 5 cm and label both ends with the W number.',
    ]
    for n in notes:
        y = pen.para(MARGIN, y, '-  ' + n, PAGE_W - 2 * MARGIN, 8.4, 'A', INK, 3.6) + 0.8
