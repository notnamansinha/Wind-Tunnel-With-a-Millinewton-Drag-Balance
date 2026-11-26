"""Wire table, cross-reference table and bring-up checklist."""
import wg_model as M
from wg_draw import (PAGE_W, PAGE_H, MARGIN, INK, MUTED, FAINT, RULE, ZEBRA, PANEL, WIRE_RGB, OUTLINED, HexColor)
from wg_modules import draw_colour, colour_name

TOP = 37.0
BOTTOM = PAGE_H - 16.0
TW = PAGE_W - 2 * MARGIN


# ------------------------------------------------------------------ wire table
WCOLS = [('', 7), ('Wire', 22), ('From', 66), ('To', 66), ('Net', 34), ('Colour', 30), ('Stock', 44), ('Purpose', TW - 269)]
ROW_H, GRP_H, HDR_H = 8.6, 7.4, 6.5
MAX_ROWS = 25


def _wire_chunks():
    avail = BOTTOM - TOP - HDR_H - 10
    rows = M.wire_rows()
    gsize = {}
    for kind, w in rows:
        gsize[w['group']] = gsize.get(w['group'], 0) + 1
    pages, cur, n, h, last_group = [], [], 0, 0.0, None
    for kind, w in rows:
        need = ROW_H + (GRP_H if w['group'] != last_group else 0)
        # keep a group on one page when it fits on a fresh page (R3.2: the U10 group W89-W95 is not split)
        whole = w['group'] != last_group and cur and gsize[w['group']] <= MAX_ROWS and (
            n + gsize[w['group']] > MAX_ROWS or h + GRP_H + ROW_H * gsize[w['group']] > avail)
        if n >= MAX_ROWS or h + need > avail or whole:
            pages.append(cur)
            cur, n, h, last_group = [], 0, 0.0, None
            need = ROW_H + GRP_H
        if w['group'] != last_group:
            cur.append(('group', w['group']))
            last_group = w['group']
        cur.append((kind, w))
        n += 1
        h += need
    pages.append(cur)
    return pages


def _col_x():
    xs, x = [], MARGIN
    for _, wd in WCOLS:
        xs.append(x)
        x += wd
    return xs


def wire_page(pen, chunk, idx, total):
    first = chunk[1][1]['id'] if chunk[0][0] == 'group' else chunk[0][1]['id']
    last = [c for c in chunk if c[0] != 'group'][-1][1]['id']
    pen.header('Wire table %d of %d  (%s-%s)' % (idx, total, first, last),
               'One row per physical wire. Tick the box when it is in. BB = breadboard hole, PB = perfboard hole, '
               '@n = rail hole near column n.')
    xs = _col_x()
    y = TOP
    for (name, wd), x in zip(WCOLS, xs):
        pen.text(x + 1, y + 4.2, name.upper(), 7.5, 'AB', FAINT)
    y += HDR_H
    pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.6)
    zebra = 0
    for kind, item in chunk:
        if kind == 'group':
            st = M.GROUP_STATUS.get(item)
            y += 1.2
            pen.text(MARGIN + 1, y + 4.6, item, 10, 'AB')
            if st:
                pen.badge(MARGIN + 3 + pen.width(item, 10, 'AB'), y + 1.6, st, 7.5)
            y += GRP_H - 1.2
            pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.4)
            zebra = 0
            continue
        w = item
        if zebra % 2:
            pen.rect(MARGIN, y, TW, ROW_H, stroke=None, fill=ZEBRA)
        zebra += 1
        if kind == 'retired':
            pen.text(xs[1] + 1, y + 4.4, w['id'], 10, 'AB', FAINT)
            pen.text(xs[2] + 1, y + 5.4, 'not used - number kept because other documents cite W numbers', 8.6, 'AI', MUTED)
            pen.text(xs[6] + 1, y + 5.4, 'none', 8.6, 'AI', MUTED)
            pen.para(xs[7] + 1, y + 4.0, w['reason'][len('not used - '):], WCOLS[7][1] - 2, 7.8, 'AI', MUTED, 3.3)
            y += ROW_H
            continue
        st = M.wire_status(w)
        pen.rect(xs[0] + 1.5, y + 2.6, 3.4, 3.4, stroke=MUTED, lw=0.5)
        pen.text(xs[1] + 1, y + 4.4, w['id'], 10, 'AB')
        sub = w['alias'] or ('' if st == 'OK' else st)
        if w['alias']:
            pen.text(xs[1] + 1, y + 7.7, w['alias'], 7, 'AB', MUTED)
        if st != 'OK':
            pen.badge(xs[1] + (7.6 if w['alias'] else 0.6), y + 5.3, st, 6.2)
        for col, ep in ((2, w['frm']), (3, w['to'])):
            p, s = M.ep_text(ep)
            pen.text(xs[col] + 1, y + 4.2, pen.clip(p, WCOLS[col][1] - 2, 9.2, 'AB'), 9.2, 'AB')
            pen.text(xs[col] + 1, y + 7.6, pen.clip(s, WCOLS[col][1] - 2, 7.6, 'A'), 7.6, 'A', MUTED)
        pen.text(xs[4] + 1, y + 5.4, pen.clip(M.wire_net(w) or '', WCOLS[4][1] - 2, 8.6, 'M'), 8.6, 'M')
        dc = draw_colour(w)
        pen.swatch(xs[5] + 1, y + 2.9, dc, 6, 3.0)
        pen.text(xs[5] + 8.5, y + 5.4, pen.clip(colour_name(w), WCOLS[5][1] - 9, 8.6, 'A'), 8.6, 'A')
        sk = M.stock_of(w)
        fx = M.stock_of(w, 'rule')
        sw = WCOLS[6][1] - 2
        pen.text(xs[6] + 1, y + 4.2, pen.clip(sk['label'], sw, 8.2, 'AB'), 8.2, 'AB')
        sub = ('deviation; rule: ' + fx['label']) if fx['label'] != sk['label'] else (
            '%d mm' % sk['mm'] if sk['stock'].startswith('M-') else sk['colour'] if 'tape' in sk['colour'] else '')
        pen.text(xs[6] + 1, y + 7.6, pen.clip(sub, sw, 7.2, 'A'), 7.2, 'A', MUTED)
        purpose = M.wire_purpose(w)
        note = w['note']
        pw = WCOLS[7][1] - 2
        if note and pen.width(purpose, 9, 'A') <= pw:
            pen.text(xs[7] + 1, y + 4.2, purpose, 9, 'A')
            pen.text(xs[7] + 1, y + 7.6, pen.clip(note, pw, 7.6, 'AI'), 7.6, 'AI', MUTED)
        else:
            lines = pen.lines_needed(purpose, pw, 9)
            if lines == 1:
                pen.text(xs[7] + 1, y + 5.4, purpose, 9, 'A')
            else:
                pen.para(xs[7] + 1, y + 4.0, purpose, pw, 8.4, 'A', INK, 3.5)
        y += ROW_H
    pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.6)
    if idx == total:
        y += 6
        pen.text(MARGIN, y, 'Total: %d wires, numbered W01-W%02d (%d numbers not used: %s). Pins and nets: '
                 'design/electrical_connections.csv; this table is also saved as wire_list.csv (with lengths).'
                 % (len(M.WIRES), M.MAX_NUM, len(M.RETIRED), ', '.join('W%02d' % n for n in M.RETIRED)), 9, 'AI', MUTED)


def wire_pages():
    chunks = _wire_chunks()
    return [lambda p, c=c, i=i: wire_page(p, c, i, len(chunks)) for i, c in enumerate(chunks, 1)]


# ------------------------------------------------------------- cross-reference
XCOLS = [('BOM item', 92), ('Ref', 14), ('Status', 20), ('Physical connection', 86), ('Simulation', 74),
         ('CAD instance', 64), ('CAD origin X, Y, Z (mm)', TW - 350)]


def _xrow_height(pen, r):
    lines = 1
    for (name, wd), key in zip(XCOLS, ('item', 'ref', 'status', 'physical', 'sim', 'cad', 'xyz')):
        txt = r[key] or '-'
        lines = max(lines, pen.lines_needed(txt, wd - 2, 8.6))
    if r['note']:
        lines = max(lines, pen.lines_needed(r['xyz'] or '-', XCOLS[-1][1] - 2, 8.6)
                    + pen.lines_needed(r['note'], XCOLS[-1][1] - 2, 7.6))
    return 2.6 + lines * 3.7


def xref_pages():
    from wg_draw import Pen
    meas = Pen(None)
    rows = M.cross_reference()
    pages, cur, h = [], [], 0
    avail = BOTTOM - TOP - 12
    for r in rows:
        rh = _xrow_height(meas, r)
        if cur and h + rh > avail:
            pages.append(cur)
            cur, h = [], 0
        cur.append(r)
        h += rh
    pages.append(cur)
    return [lambda p, c=c, i=i: xref_page(p, c, i, len(pages)) for i, c in enumerate(pages, 1)]


def xref_page(pen, rows, idx, total):
    pen.header('Cross-reference %d of %d: BOM - schematic ref - physical - simulation - CAD' % (idx, total),
               'Simulation column says how each part is REPRESENTED (no results claimed). CAD origin = instance origin '
               'in design/tunnel_spec.json, global mm.')
    xs, x = [], MARGIN
    for _, wd in XCOLS:
        xs.append(x)
        x += wd
    y = TOP
    for (name, wd), cx in zip(XCOLS, xs):
        pen.text(cx + 1, y + 4.2, name.upper(), 7.5, 'AB', FAINT)
    y += HDR_H
    pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.6)
    for i, r in enumerate(rows):
        h = _xrow_height(pen, r)
        if i % 2:
            pen.rect(MARGIN, y, TW, h, stroke=None, fill=ZEBRA)
        ty = y + 4.0
        pen.para(xs[0] + 1, ty, r['item'], XCOLS[0][1] - 2, 8.6, 'A', INK, 3.7)
        pen.text(xs[1] + 1, ty, r['ref'], 9, 'AB')
        if r['status'] != 'OK':
            pen.badge(xs[2] + 0.5, ty - 2.9, r['status'], 6.4)
        else:
            pen.text(xs[2] + 1, ty, 'OK', 8.6, 'A', MUTED)
        pen.para(xs[3] + 1, ty, r['physical'] or '-', XCOLS[3][1] - 2, 8.6, 'A', INK, 3.7)
        pen.para(xs[4] + 1, ty, r['sim'] or '-', XCOLS[4][1] - 2, 8.6, 'A', INK, 3.7)
        pen.para(xs[5] + 1, ty, r['cad'], XCOLS[5][1] - 2, 8.6, 'A', INK if r['cad'] != 'not in CAD' else MUTED, 3.7)
        yy = pen.para(xs[6] + 1, ty, r['xyz'] or '-', XCOLS[6][1] - 2, 8.6, 'M', INK, 3.7)
        if r['note']:
            pen.para(xs[6] + 1, yy, r['note'], XCOLS[6][1] - 2, 7.6, 'AI', MUTED, 3.3)
        y += h
    pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.6)


# ------------------------------------------------------------------ checklist
_BR = M.wids_where(lambda w: (w['purpose'] or '').startswith('Bridge'))
CHECKS = [
    ('A. Power OFF - meter on continuity (adapter and USB unplugged)', [
        ('12V_SW track to GND track (perfboard)', 'no beep (C1 may chirp once)'),
        ('Breadboard 3V3 rail to GND, and 5V rail to GND', 'no beep'),
        ('J1 sleeve - perfboard GND - both breadboard GND rails - ESP32 GND (b7)', 'beep everywhere (one ground)'),
        ('Before the bridges: each rail col 2 to col 60; if no beep, find the break', 'break must lie between col 29 and 33'),
        ('Each rail from column 2 to column 60 (bridges %s-%s fitted)' % (_BR[0], _BR[-1]), 'beep'),
        ('ESP32 VIN (b6) to the 5V rail; any 12 V point to any breadboard hole', 'no beep'),
        ('Q1 2N2222A (ALJ, E-B-C; flat face to you, legs down): diode test, red on the middle leg', '0.6-0.7 V to both = B'),
        ('Q1 E vs C: meter hFE socket (NPN) or the ALJ datasheet', 'higher hFE (~100-300) = right E/C'),
        ('D1 1N5822 on diode test, red on anode (PB F12), black on band (PB F6)', '0.2-0.4 V; reversed: open'),
        ('Level converter: measure the gap between its two pin rows before plugging it in', '0.4 in: HV row g; 0.5 in: row h'),
        ('Perfboard: count the holes (24 x 18 expected); the plan uses columns 1-24 and rows A-R only', 'at least 24 x 18'),
        ('I2C pull-ups (U10 lifted), 20 kOhm range: red on top 3V3 rail, black on SDA col 25, then SCL col 26',
         '2.2-4.0 kOhm OK; under 2.2: lift U5 pull-ups too'),
    ]),
    ('B. First power - one step at a time (design values; write your reading)', [
        ('Adapter in, SW1 off: J1 + to -', '12 V nominal (regulated adapter)'),
        ('SW1 on, LM2596 output NOT connected, ESP32 not connected yet: adjust LM2596 OUT', '5.00 V before any load'),
        ('Fan alone on J2, %s not yet on the breadboard: J2 pin 3 (tach) to GND' % M.wid('PB:H24'),
         'must be 3.3 V or less - else stop'),
        ('Connect %s/%s: bottom rail 5V to GND' % (M.wid('U2.OUT+'), M.wid('U2.OUT-')), '5.0 V'),
        ('ESP32 on laptop USB only: top rail 3V3 to GND', '3.3 V'),
        ('Probe every ESP32 jumper hole (a11-a17, SDA/SCL buses)', 'never above 3.3 V'),
        ('Normal start-up from now on: SW1 OFF, plug the USB, then SW1 ON', 'fan stays off until the knob has been at zero once'),
        ('U3: LV pin and HV pin to GND', 'LV 3.3 V, HV 5.0 V'),
        ('Servo only: LM2596 U9 (SG90 supply) OUT with nothing connected (adjust), then plug J4', '5.0 V before the servo goes on'),
    ]),
    ('C. Firmware checks', [
        ('I2C scan at 100 kHz', '0x40 INA219, 0x76 + 0x77 BMP280 pair, 0x27 or 0x3F LCD, 0x68 MPU6050 (if fitted)'),
        ('Airspeed pair: fan stopped for 10 s after start-up, then read dp_Pa / v_dp_mps (serial)',
         'dp near 0 Pa, v_dp 0; no 0x2000 / 0x4000 flag'),
        ('Device missing from the scan', 're-check its 4 leads; R4/R5, R10/R11 stay off'),
        ('Knob fully anticlockwise / clockwise (GPIO34)', 'about 0 V / 3.3 V; fan off until knob was at zero'),
        ('Fan speed with knob; INA219 current at full speed', 'rises smoothly; at most 0.33 A (fan rating)'),
        ('Tach: RPM = 60 x f / PPR, PPR = 2 assumed', 'compare with a phone strobe / tachometer'),
        ('Ambient NTC on GPIO35 at room temperature', 'about 1.65 V at 25 C; then 2-point calibration'),
        ('HX711: press the sting lightly', 'reading changes; clock 6 us high / 6 us low (at least 5 us), under 50 us'),
        ('SW1 OFF, USB in: serial / LCD status', '12 V reported off (INA219 < 10 V); fan off; no error loop'),
        ('SW1 OFF, USB in: U3 LV pins with a meter', '3.3 V side stays at 3.3 V logic (no back-feed from 5V_AUX)'),
        ('Knob at 5-10 %: fan PWM pin (J2 pin 4) duty / fan speed', 'fan turns slowly and steadily (about 5-10 % duty)'),
        ('Servo only: sweep it from GPIO18 (3.3 V signal; bench-check - not guaranteed by the SG90 listing)', 'moves, no ESP32 reset'),
        ('Unplug USB with the fan running', 'fan runs at FULL speed (not safe); SW1 is the stop'),
    ]),
]

_N_CHECKS = sum(len(items) for _, items in CHECKS)
CHECK_H = min(6.0, (BOTTOM - TOP - 1 - 15.6 * len(CHECKS) - 15) / _N_CHECKS)

CAL_NOTE = ('Ambient NTC: uncalibrated error can reach +/-4.9 C from part tolerances (SPICE tolerance study). '
            'Calibrate against a reference thermometer at two temperatures before using the readings.')


def checklist_page(pen):
    pen.header('Bring-up checklist', 'Do the sections in order. Values are design targets, not measurements - '
               'write what your meter shows. Stop at the first surprise.')
    y = TOP + 1
    colw = [12, 190, TW - 12 - 190 - 60, 60]
    for title, items in CHECKS:
        pen.text(MARGIN, y + 4.5, title, 11, 'AB')
        y += 7
        pen.text(MARGIN + colw[0] + colw[1] + 1, y + 3.3, 'EXPECT', 7.2, 'AB', FAINT)
        pen.text(MARGIN + colw[0] + colw[1] + colw[2] + 1, y + 3.3, 'MEASURED', 7.2, 'AB', FAINT)
        y += 4.6
        for i, (what, expect) in enumerate(items):
            h = CHECK_H                  # all checks + the calibration note fit one page
            if i % 2:
                pen.rect(MARGIN, y, TW, h, stroke=None, fill=ZEBRA)
            pen.rect(MARGIN + 3, y + 1.4, 3.2, 3.2, stroke=MUTED, lw=0.5)
            pen.text(MARGIN + colw[0], y + 4.3, what, 9.0, 'A')
            pen.text(MARGIN + colw[0] + colw[1] + 1, y + 4.3, pen.clip(expect, colw[2] - 3, 9.0, 'AB'), 9.0, 'AB')
            pen.line(MARGIN + colw[0] + colw[1] + colw[2] + 2, y + 5.0, MARGIN + TW - 2, y + 5.0, FAINT, 0.4)
            y += h
        y += 4
    pen.rect(MARGIN, y, TW, 13, stroke=HexColor('#C27C00'), fill=HexColor('#FFF6E5'), lw=0.6, r=1.5)
    pen.text(MARGIN + 3, y + 5.2, 'Calibration', 9.5, 'AB', HexColor('#9A5B00'))
    pen.para(MARGIN + 26, y + 5.2, CAL_NOTE + ' RT1 is a HaiWang MF58 10 k, B = 3950 K. The heated probe stays HOLD '
             '(do not build).', TW - 30, 9, 'A', INK, 3.9)


# ------------------------------------------------------------- wire stock budget
def budget_page(pen):
    pen.header('Wire stock budget (R3.2)',
               'Every wire has a stock item and a length (wire table, wire_list.csv). Checked against what was bought: '
               'jumpers M-F 30 cm x40 and M-M 20 cm x40 (no F-F), U-kit 140 pcs, silicone 2 m red + 2 m black, 1x40 header.')
    y = TOP + 2
    rules = [
        'Rules: U-kit 22 AWG solid for the 4 flat wires under the ESP32 and the short breadboard hops; 20 cm M-M for the ESP32 '
        'row-a arcs and the knob (one end cut, soldered to the pot lug); 30 cm M-F from module headers (INA219, LCD, HX711) and '
        'from header pins soldered at perfboard exits / LM2596 U2 outputs; silicone 22 AWG (red/black only, signals tape-coded) '
        'for all 12 V leads and the NTC runs. The rule also asks silicone for the BMP280 / MPU6050 runs (> 20 cm); the bought '
        'silicone cannot cover that (table A), so the ACTIVE plan (table B) chains M-F jumpers there - a deviation approved by the team on 31 Oct 2026.',
        'Lengths: routes in design/tunnel_spec.json "cables" where one exists, else the CAD positions as a Manhattan path; '
        '+10 % slack, +2 cm for jumper ends, +3 cm for solder ends. A jumper longer than its stock length is chained '
        '(male into female, 1 cm lost per joint). The U-kit is assumed to be 14 spans x 10 pieces (1-10, 20, 30, 40, 50 holes).',
    ]
    for r in rules:
        y = pen.para(MARGIN, y + 4, r, TW, 9, 'A', INK, 3.9)
    FAIL_C, PASS_C = HexColor('#B3261E'), HexColor('#1E7B34')
    for plan, title in (('rule', 'A. Literal wiring rule (silicone for BMP280 / MPU6050 runs > 20 cm) - for reference'),
                        ('active', 'B. ACTIVE plan used in the wire table: BMP280 + MPU6050 on chained 30 cm M-F '
                                   '(deviation from the rule - approved by the team on 31 Oct 2026)')):
        res, spans, verdict = M.budget(plan)
        y += 8
        pen.text(MARGIN, y, title, 12, 'AB')
        y += 3
        cols = [('Scenario', 70)] + [(k + (' (m)' if u == 'mm' else ''), 44) for k, (h, u) in M.STOCK_ITEMS.items()]             + [('Result', TW - 70 - 44 * len(M.STOCK_ITEMS))]
        xs, x = [], MARGIN
        for _, wd in cols:
            xs.append(x)
            x += wd
        for (nm, _), cx in zip(cols, xs):
            pen.text(cx + 1, y + 4.2, nm.upper(), 7.5, 'AB', FAINT)
        y += 6.5
        pen.line(MARGIN, y, MARGIN + TW, y, RULE, 0.6)
        pen.text(xs[0] + 1, y + 4.6, 'available', 9, 'AI', MUTED)
        for i, (k, (have, u)) in enumerate(M.STOCK_ITEMS.items()):
            pen.text(xs[i + 1] + 1, y + 4.6, ('%.1f' % (have / 1000.0)) if u == 'mm' else str(have), 9, 'AI', MUTED)
        y += 6.5
        for name, use in res.items():
            pen.text(xs[0] + 1, y + 4.6, name, 9.5, 'AB' if name == 'base build' else 'A')
            for i, (k, (have, u)) in enumerate(M.STOCK_ITEMS.items()):
                v = use[k]
                txt = ('%.2f' % (v / 1000.0)) if u == 'mm' else str(v)
                pen.text(xs[i + 1] + 1, y + 4.6, txt, 9.5, 'AB' if v > have else 'A', FAIL_C if v > have else INK)
            bad = verdict[name]
            pen.text(xs[-1] + 1, y + 4.6, pen.clip('PASS' if not bad else 'FAIL: ' + ', '.join(bad), cols[-1][1] - 2, 9.5, 'AB'),
                     9.5, 'AB', PASS_C if not bad else FAIL_C)
            y += 6.2
        sp = spans[list(spans)[1]]
        pen.text(MARGIN, y + 4.2, 'U-kit pieces used (with OPTIONAL), by span: ' +
                 ', '.join('%d-hole x%d' % (k, sp[k]) for k in sorted(sp)) + '  (10 of each in the kit)', 8.6, 'A', MUTED)
        y += 6
    y += 6
    pen.text(MARGIN, y, 'What to do', 12, 'AB')
    y += 2
    fixes = M.fix_text() or ['All scenarios pass with the stock as bought.']
    fixes += ['Physical colours: silicone is red/black only - tape-code the signals (blue = SDA, green = SCL, grey = NTC) and '
              'label both ends with the W number. U-kit colours follow the kit length code, not the net colours in this guide. '
              'For Dupont jumpers pick the net colour while the ribbon still has it, otherwise any colour + W label.',
              'Header pins from the 1x40 strip: J2 (4), J4 (3, optional), one per M-F female end on a perfboard exit or an LM2596 '
              'output pad, one per silicone end that plugs into the breadboard (soldered + heat-shrink or tape).']
    for f_ in fixes:
        y = pen.para(MARGIN, y + 4, '-  ' + f_, TW, 9.5, 'A', INK, 4.1)
