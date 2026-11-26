#!/usr/bin/env python3
"""Independent net check of the generated KiCad schematic WITHOUT kicad-cli (R3.2).

    python check_sch_nets.py [folder]        (default: this folder) -> prints the result, writes sch_parse_check.md

Reads the 4 child .kicad_sch files with its own S-expression parser (it does not import build_circuit.py), rebuilds the
connectivity from the drawn items (symbol pins from the embedded lib_symbols, wires, junction-free endpoint joins, global /
local labels and power symbols), and compares every pin with design/electrical_connections.csv.  Main purpose: prove that
U10 (BMP280 #2, 0x77) lands on the same 3V3 / GND / I2C_SDA_3V3 / I2C_SCL_3V3 nets as U5 and the ESP32, with SDO and CSB
on 3V3.  This is NOT a KiCad ERC or a KiCad netlist export - run kicad-cli for those (see 04_Electronics/README.md).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHEETS = ['01_Power_and_Fan.kicad_sch', '02_Controller_Display_Force.kicad_sch', '03_Sensors.kicad_sch',
          '04_Optional_Servo.kicad_sch']


# ----------------------------------------------------------------------------- S-expression parser
def tokens(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
        elif c in '()':
            yield c
            i += 1
        elif c == '"':
            j, buf = i + 1, []
            while text[j] != '"':
                if text[j] == '\\':
                    j += 1
                    buf.append({'n': '\n', 't': '\t'}.get(text[j], text[j]))
                else:
                    buf.append(text[j])
                j += 1
            yield ('str', ''.join(buf))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()':
                j += 1
            yield text[i:j]
            i = j


def parse(text):
    stack, cur = [], []
    for t in tokens(text):
        if t == '(':
            stack.append(cur)
            cur = []
        elif t == ')':
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1] if isinstance(t, tuple) else t)
    return cur[0]


def kids(node, name):
    return [k for k in node if isinstance(k, list) and k and k[0] == name]


def kid(node, name):
    found = kids(node, name)
    return found[0] if found else None


def prop(node, name):
    for p in kids(node, 'property'):
        if p[1] == name:
            return p[2]
    return None


def pt(x, y):
    return (round(float(x), 3), round(float(y), 3))


# ----------------------------------------------------------------------------- one sheet
def sheet_groups(path):
    """Returns ({(ref, pin): set(net names)}, problems)."""
    root = parse(path.read_text(encoding='utf-8'))
    lib = {}
    for sym in kid(root, 'lib_symbols')[1:]:
        pins = []
        for unit in kids(sym, 'symbol'):
            for p in kids(unit, 'pin'):
                at = kid(p, 'at')
                pins.append((kid(p, 'number')[1], float(at[1]), float(at[2])))
        lib[sym[1]] = pins
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    names = defaultdict(set)         # point -> net names
    pins_at = defaultdict(list)      # point -> [(ref, pin)]
    problems = []
    for s in kids(root, 'symbol'):
        lib_id = kid(s, 'lib_id')[1]
        at = kid(s, 'at')
        if float(at[3]) != 0:
            problems.append('%s placed with rotation %s (checker handles 0 only)' % (prop(s, 'Reference'), at[3]))
        x0, y0 = float(at[1]), float(at[2])
        ref = prop(s, 'Reference')
        if ref.startswith('#PWR'):
            names[pt(x0, y0)].add(prop(s, 'Value'))          # power symbol: its single pin sits at the origin
            continue
        if ref.startswith('#FLG'):
            continue
        for num, px, py in lib[lib_id]:
            pins_at[pt(x0 + px, y0 - py)].append((ref, num))  # library y is up, schematic y is down
    wires = []
    for w in kids(root, 'wire'):
        xy = kids(kid(w, 'pts'), 'xy')
        a, b = pt(xy[0][1], xy[0][2]), pt(xy[1][1], xy[1][2])
        wires.append((a, b))
        union(a, b)
    for tag in ('global_label', 'label'):
        for lab in kids(root, tag):
            at = kid(lab, 'at')
            names[pt(at[1], at[2])].add(lab[1])
    # a pin / label that touches the middle of a wire would need care: report it (the generator forbids it)
    pts = set(pins_at) | set(names)
    for a, b in wires:
        for p in pts:
            if p in (a, b):
                continue
            if (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or \
               (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])):
                problems.append('%s: point %s lies inside a wire' % (path.name, p))
    for p in pts:
        find(p)
    group_names = defaultdict(set)
    for p, ns in names.items():
        group_names[find(p)] |= ns
    res = {}
    for p, lst in pins_at.items():
        g = find(p)
        for key in lst:
            res[key] = set(group_names[g])
            # a pin with no wire and no label at its point is open (unless a no-connect flag sits there)
    return res, problems


def main():
    folder = (Path(sys.argv[1]) if len(sys.argv) > 1 else HERE).resolve()
    csv_path = HERE.parent / 'design' / 'electrical_connections.csv'
    rows = list(csv.DictReader(csv_path.open(newline='', encoding='utf-8-sig')))
    drawn, problems, sheet_of = {}, [], {}
    for sh in SHEETS:
        res, prob = sheet_groups(folder / sh)
        problems += prob
        for k, v in res.items():
            drawn[k] = v
            sheet_of[k[0]] = sh
    # every CSV pin: drawn on exactly its CSV net (net names are global: power symbols + global labels)
    bad, n_ok = [], 0
    for r in rows:
        if r['net'].startswith('('):
            continue
        got = drawn.get((r['ref'], r['pin']))
        if got != {r['net']}:
            bad.append('%s.%s: drawn %s, CSV %s' % (r['ref'], r['pin'], sorted(got) if got is not None else 'MISSING', r['net']))
        else:
            n_ok += 1
    # pins not in the CSV must not touch a named net (they are no-connect flagged in the schematic)
    csv_keys = {(r['ref'], r['pin']) for r in rows}
    stray = ['%s.%s on %s' % (k[0], k[1], sorted(v)) for k, v in drawn.items() if k not in csv_keys and v]
    members = defaultdict(list)
    for k, v in drawn.items():
        for n in v:
            members[n].append('%s.%s' % k)
    u10 = [(p, sorted(drawn.get(('U10', p), set()))) for p in ('VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO')]
    u5 = {p: sorted(drawn.get(('U5', p), set())) for p in ('VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO')}
    expect = {'VCC': '3V3', 'GND': 'GND', 'SCL': 'I2C_SCL_3V3', 'SDA': 'I2C_SDA_3V3', 'CSB': '3V3', 'SDO': '3V3'}
    u10_ok = all(n == [expect[p]] for p, n in u10)
    same_as_u5 = all(n == u5[p] for p, n in u10 if p in ('VCC', 'GND', 'SCL', 'SDA'))
    esp = {'I2C_SDA_3V3': 'U1.D21', 'I2C_SCL_3V3': 'U1.D22', '3V3': 'U1.3V3', 'GND': 'U1.GND'}
    esp_ok = all(e in members[n] for n, e in esp.items())
    ok = not bad and not problems and not stray and u10_ok and same_as_u5 and esp_ok
    L = ['# Schematic net check by parsing the .kicad_sch files (no kicad-cli)', '',
         'Generated by `Circuit/check_sch_nets.py` from the 4 child sheets in `%s`. Own S-expression parser; it does NOT '
         'replace the KiCad ERC / netlist export (kicad-cli was not available).' % folder.name, '',
         '**Result: %s**' % ('PASS' if ok else 'FAIL'), '',
         '- CSV pins drawn on exactly their CSV net: %d of %d' % (n_ok, n_ok + len(bad)),
         '- Mismatches: %s' % ('none' if not bad else '; '.join(bad)),
         '- Non-CSV symbol pins touching a named net: %s' % ('none' if not stray else '; '.join(stray)),
         '- Drawing problems (pin / label inside a wire, rotated symbols): %s' % ('none' if not problems else '; '.join(problems)),
         '', '## U10 (BMP280 #2, 0x77) - sheet %s' % sheet_of.get('U10', '?'), '',
         '| U10 pin | drawn net | expected | U5 same pin |', '|---|---|---|---|']
    for p, n in u10:
        L.append('| %s | %s | %s | %s |' % (p, ', '.join(n) or 'MISSING', expect[p], ', '.join(u5[p])))
    L += ['', '- U10 VCC / GND / SCL / SDA on the same nets as U5: %s' % ('yes' if same_as_u5 else 'NO'),
          '- U10 SDO and CSB on 3V3 (address 0x77, I2C mode): %s' % ('yes' if u10_ok else 'NO'),
          '- ESP32 on those nets (GPIO21 SDA, GPIO22 SCL, 3V3, GND): %s' % ('yes' if esp_ok else 'NO'), '',
          '## Members of the bus nets', '']
    for n in ('I2C_SDA_3V3', 'I2C_SCL_3V3'):
        L.append('- %s: %s' % (n, ', '.join(sorted(members[n]))))
    L.append('- 3V3: %d pins incl. %s' % (len(members['3V3']), ', '.join(sorted(m for m in members['3V3'] if m.startswith(('U5.', 'U10.'))))))
    L.append('- GND: %d pins incl. %s' % (len(members['GND']), ', '.join(sorted(m for m in members['GND'] if m.startswith(('U5.', 'U10.'))))))
    out = '\n'.join(L) + '\n'
    (folder / 'sch_parse_check.md').write_text(out, encoding='utf-8')
    print(out)
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
