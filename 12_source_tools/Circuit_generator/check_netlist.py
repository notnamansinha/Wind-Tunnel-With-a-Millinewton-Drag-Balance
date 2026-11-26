#!/usr/bin/env python3
"""Compare the KiCad-exported netlist (kicadsexpr) against design/electrical_connections.csv.

Usage: python check_netlist.py [NETLIST_OR_FOLDER] [CSV] [OUT.md]
       python check_netlist.py --netlist PATH --csv PATH --out PATH

With no arguments the files are found next to this script, so the same script works in
  - the working tree:  Circuit/check_netlist.py, netlist Circuit/ENR206_Netlist.net,
                       CSV design/electrical_connections.csv
  - the final package: 99_Source_Files/Circuit/check_netlist.py, netlist
                       04_Electronics/KiCad_Schematic/ENR206_Netlist.net, CSV 99_Source_Files/design/ or
                       04_Electronics/electrical_connections.csv
A folder may be given instead of the netlist file (ENR206_Netlist.net inside it is used).  The report
is written next to the netlist (netlist_check.md) unless OUT is given.

Checks, for every CSV row: the reference exists, its Value equals value_or_model, its Part field
equals part, the pin exists with pinfunction == pin_label, the pin's net == net, and the status
(Status field, with per-pin overrides in Pin_status) == status.  Also lists every netlist pin that is
not in the CSV (must be an unconnected / no-connect pin) and every net with no CSV pin.
Special case: FAN1 (pin "1-4", net "(J2)") is a plug that mates with header J2; it is checked as a
pinless component whose Part field matches and that has no electrical pins of its own.
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
NET_NAME = 'ENR206_Netlist.net'
NET_DIRS = [HERE,                                                     # working tree: Circuit/
            HERE.parent.parent / '04_Electronics' / 'KiCad_Schematic',  # package: 99_Source_Files/Circuit/
            Path.cwd(), Path.cwd() / 'Circuit', Path.cwd() / '04_Electronics' / 'KiCad_Schematic']
CSV_CANDIDATES = [HERE.parent / 'design' / 'electrical_connections.csv',               # tree + package sources
                  HERE.parent.parent / '04_Electronics' / 'electrical_connections.csv',  # package copy
                  Path.cwd() / 'design' / 'electrical_connections.csv']


def _resolve_netlist(arg):
    if arg:
        p = Path(arg)
        if p.is_dir():
            p = p / NET_NAME
        if not p.is_file():
            sys.exit(f'netlist not found: {p}')
        return p.resolve()
    for d in NET_DIRS:
        if (d / NET_NAME).is_file():
            return (d / NET_NAME).resolve()
    sys.exit(f'{NET_NAME} not found; looked in:\n  ' + '\n  '.join(str(d) for d in NET_DIRS) +
             '\nexport it first (kicad-cli sch export netlist) or pass its path / folder as the first argument')


def _resolve_csv(arg):
    if arg:
        p = Path(arg)
        if not p.is_file():
            sys.exit(f'CSV not found: {p}')
        return p.resolve()
    for p in CSV_CANDIDATES:
        if p.is_file():
            return p.resolve()
    sys.exit('electrical_connections.csv not found; looked at:\n  ' + '\n  '.join(map(str, CSV_CANDIDATES)) +
             '\npass its path as the second argument (or --csv)')


_ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
_ap.add_argument('netlist_pos', nargs='?', help='netlist file or the folder that holds ENR206_Netlist.net')
_ap.add_argument('csv_pos', nargs='?', help='electrical_connections.csv')
_ap.add_argument('out_pos', nargs='?', help='report to write (default: netlist_check.md next to the netlist)')
_ap.add_argument('--netlist')
_ap.add_argument('--csv')
_ap.add_argument('--out')
_args = _ap.parse_args()
NET = _resolve_netlist(_args.netlist or _args.netlist_pos)
CSVF = _resolve_csv(_args.csv or _args.csv_pos)
OUT = Path(_args.out or _args.out_pos or NET.parent / 'netlist_check.md')
print(f'netlist: {NET}\ncsv:     {CSVF}\nreport:  {OUT}')


def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    stack, cur = [], []
    for m in tok.finditer(text):
        t = m.group(0)
        if t == '(':
            stack.append(cur)
            cur = []
        elif t == ')':
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif t.startswith('"'):
            cur.append(bytes(t[1:-1], 'utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8'))
        else:
            cur.append(t)
    return cur[0]


def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def val(node, name, default=None):
    k = kids(node, name)
    return k[0][1] if k and len(k[0]) > 1 else default


tree = parse(NET.read_text(encoding='utf-8'))
comps = {}
for comp in kids(kids(tree, 'components')[0], 'comp'):
    ref = val(comp, 'ref')
    fields = {}
    for fl in kids(comp, 'fields'):
        for fd in kids(fl, 'field'):
            fields[val(fd, 'name')] = fd[2] if len(fd) > 2 and not isinstance(fd[2], list) else ''
    for pr in kids(comp, 'property'):
        fields.setdefault(val(pr, 'name'), val(pr, 'value', ''))
    comps[ref] = dict(value=val(comp, 'value'), fields=fields, libpart=val(kids(comp, 'libsource')[0], 'part'),
                      sheet=val(kids(comp, 'sheetpath')[0], 'names') if kids(comp, 'sheetpath') else '')
libpins = {}       # (libpart, pin number) -> pin name as stored by KiCad
for lp in kids(kids(tree, 'libparts')[0], 'libpart'):
    for pl in kids(lp, 'pins'):
        for pn in kids(pl, 'pin'):
            libpins[(val(lp, 'part'), val(pn, 'num'))] = val(pn, 'name')
pins = {}          # (ref, pin) -> (net, pinfunction, pintype)
nets = defaultdict(list)
for net in kids(kids(tree, 'nets')[0], 'net'):
    name = val(net, 'name')
    for node in kids(net, 'node'):
        key = (val(node, 'ref'), val(node, 'pin'))
        pins[key] = (name, val(node, 'pinfunction', ''), val(node, 'pintype', ''))
        nets[name].append(key)


def short(n):
    return n.rsplit('/', 1)[-1] if n.startswith('/') else n


rows = list(csv.DictReader(CSVF.open(newline='', encoding='utf-8')))
csv_keys = {(r['ref'], r['pin']) for r in rows}
results, mismatches = [], []
for r in rows:
    ref, pin = r['ref'], r['pin']
    problems = []
    c = comps.get(ref)
    if c is None:
        problems.append('reference missing from netlist')
        results.append((r, '-', '-', '-', problems))
        mismatches.append((r, problems))
        continue
    if c['value'] != r['value_or_model']:
        problems.append(f'value {c["value"]!r} != {r["value_or_model"]!r}')
    if c['fields'].get('Part') != r['part']:
        problems.append(f'part {c["fields"].get("Part")!r} != {r["part"]!r}')
    over = dict(kv.split('=', 1) for kv in c['fields'].get('Pin_status', '').split('; ') if '=' in kv)
    status = over.get(pin, c['fields'].get('Status'))
    if status != r['status']:
        problems.append(f'status {status!r} != {r["status"]!r}')
    if r['net'].startswith('('):
        own = [k for k in pins if k[0] == ref]
        if own:
            problems.append(f'expected no electrical pins, found {own}')
        got_net, got_fn = f'(mates with {r["net"].strip("()")})', '(no pins)'
    else:
        got = pins.get((ref, pin))
        if got is None:
            problems.append('pin missing from netlist')
            got_net, got_fn = '-', '-'
        else:
            got_net = short(got[0])
            got_fn = libpins.get((c['libpart'], pin), '')
            if got_net != r['net']:
                problems.append(f'net {got_net!r} != {r["net"]!r}')
            # KiCad stores pin names without spaces (' ' -> '_') and writes pinfunction as <name>_<number>
            if got_fn != r['pin_label'].replace(' ', '_'):
                problems.append(f'pin name {got_fn!r} != {r["pin_label"]!r}')
            if got[1] not in (got_fn, f'{got_fn}_{pin}'):
                problems.append(f'pinfunction {got[1]!r} inconsistent with pin name {got_fn!r}')
    results.append((r, got_net, got_fn, status, problems))
    if problems:
        mismatches.append((r, problems))

extra_pins = sorted(k for k in pins if k not in csv_keys)
extra_bad = [k for k in extra_pins if not short(pins[k][0]).startswith('unconnected-')]
extra_refs = sorted(set(comps) - {r['ref'] for r in rows})
csv_nets = {r['net'] for r in rows if not r['net'].startswith('(')}
kicad_nets = {short(n) for n in nets if not short(n).startswith('unconnected-')}
nets_only_kicad = sorted(kicad_nets - csv_nets)
nets_only_csv = sorted(csv_nets - kicad_nets)

ok = not mismatches and not extra_bad and not extra_refs and not nets_only_kicad and not nets_only_csv
L = []
L.append('# ENR206 netlist check - KiCad export vs electrical_connections.csv\n')
L.append(f'Generated {datetime.now():%Y-%m-%d %H:%M} by `check_netlist.py`.\n')
tool = val(kids(tree, 'design')[0], 'tool', '?')
L.append(f'- Netlist: `{NET.name}` (exported with `kicad-cli sch export netlist`, kicadsexpr format, tool: {tool})')
L.append(f'- Master list: `{CSVF.parent.name}/{CSVF.name}`')
L.append(f'- CSV rows: {len(rows)} | CSV refs: {len({r["ref"] for r in rows})} | CSV nets: {len(csv_nets)}')
L.append(f'- Netlist components: {len(comps)} | netlist pins: {len(pins)} | named nets: {len(kicad_nets)}')
L.append('- Fields compared per row: reference, value, part, pin number, pin label, net, status')
L.append('- Pin label rule: KiCad stores pin names with spaces replaced by `_` (e.g. `+ (centre)` -> `+_(centre)`) and '
         'KiCad 10 writes `pinfunction` as `<name>_<number>`; the CSV label is compared after the same space '
         'replacement, against the pin name in the netlist `libparts` section.\n')
L.append(f'**Result: {"PASS" if ok else "FAIL"}** - {len(rows) - len(mismatches)} of {len(rows)} CSV rows match exactly; '
         f'{len(mismatches)} mismatches.\n')
L.append('## Mismatches\n')
if mismatches:
    for r, p in mismatches:
        L.append(f'- {r["ref"]} pin {r["pin"]}: ' + '; '.join(p))
else:
    L.append('None.')
L.append('\n## Netlist items not in the CSV\n')
L.append(f'- Extra references: {", ".join(extra_refs) if extra_refs else "none"}')
L.append(f'- Nets present in KiCad but not in the CSV: {", ".join(nets_only_kicad) if nets_only_kicad else "none"}')
L.append(f'- CSV nets missing from KiCad: {", ".join(nets_only_csv) if nets_only_csv else "none"}')
L.append(f'- Symbol pins not listed in the CSV: {len(extra_pins)}, of which connected to a named net: '
         f'{len(extra_bad)}{" (" + ", ".join(f"{a}.{b}" for a, b in extra_bad) + ")" if extra_bad else ""}. '
         'All others are unused module pins, drawn with a no-connect flag:')
by_ref = defaultdict(list)
for a, b in extra_pins:
    by_ref[a].append(b)
for a in sorted(by_ref):
    L.append(f'  - {a}: {", ".join(by_ref[a])}')
L.append('\n## Special case\n')
L.append('- FAN1 (CSV pin `1-4`, net `(J2)`): the fan plug mates with header J2, so FAN1 is a pinless symbol drawn '
         'beside J2 ("Plugs onto J2 (pins 1-4)"). Checked: present, value / part / status match, no electrical pins. '
         'The fan\'s four wires are the J2 nets GND, 12V_FAN, FAN_TACH, FAN_PWM.')
L.append('\n## Row-by-row comparison\n')
L.append('| Ref | Pin | CSV pin label | KiCad pin name | CSV net | KiCad net | CSV status | KiCad status | Match |')
L.append('|---|---|---|---|---|---|---|---|---|')
for r, gn, gf, st, p in results:
    L.append(f'| {r["ref"]} | {r["pin"]} | {r["pin_label"]} | {gf} | {r["net"]} | {gn} | {r["status"]} | {st} | '
             f'{"yes" if not p else "NO"} |')
OUT.write_text('\n'.join(L) + '\n', encoding='utf-8')
print(f'{"PASS" if ok else "FAIL"}: {len(rows) - len(mismatches)}/{len(rows)} rows match; '
      f'extra refs {extra_refs}; extra connected pins {extra_bad}; nets only in KiCad {nets_only_kicad}; '
      f'nets only in CSV {nets_only_csv}')
sys.exit(0 if ok else 1)
