"""Talk to the ENR206 bring-up test firmware and save every exchange in logs/.

  python bringup.py all                 # every module test
  python bringup.py hx 50 --tag tare    # 50 HX711 samples, log file tagged "tare"
  python bringup.py log 60 --tag fan_off --quiet
  python bringup.py --boot all          # reset the ESP32 first and capture its boot report
Port: auto (FTDI / CP210x / CH340), or --port COM3.
"""
import argparse
import datetime
import math
import pathlib
import statistics
import sys
import time

import serial
import serial.tools.list_ports as lp

HERE = pathlib.Path(__file__).resolve().parent
LOGS = HERE / "logs"
USB_VIDS = (0x0403, 0x10C4, 0x1A86)


def find_port():
    ports = list(lp.comports())
    for p in ports:
        if p.vid in USB_VIDS:
            return p.device
    return ports[0].device if ports else None


def open_port(port):
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = port, 115200, 0.2
    s.write_timeout = 2    # a hung USB port must not block forever (seen 16 Nov)
    s.dtr = False          # IO0 high
    s.rts = False          # EN high: opening the port does not reset the board
    s.open()
    return s


def read_line(s):
    return s.readline().decode("utf-8", errors="replace").rstrip()


def log_stats(lines):
    hdr = next((l for l in lines if l.startswith("LOGHDR,")), None)
    rows = [l.split(",")[1:] for l in lines if l.startswith("LOG,")]
    if not hdr or not rows:
        return
    names = hdr.split(",")[1:]
    print("# %d rows, %.1f s" % (len(rows), (float(rows[-1][0]) - float(rows[0][0])) / 1000 if len(rows) > 1 else 0))
    for i, n in enumerate(names[1:], start=1):
        vals = []
        for r in rows:
            try:
                v = float(r[i])
            except (ValueError, IndexError):
                continue
            if not math.isnan(v):
                vals.append(v)
        if len(vals) > 1:
            print("#   %-10s mean %12.2f  sd %9.2f  min %12.2f  max %12.2f  n %d"
                  % (n, statistics.fmean(vals), statistics.stdev(vals), min(vals), max(vals), len(vals)))
        else:
            print("#   %-10s no data" % n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="+")
    ap.add_argument("--port")
    ap.add_argument("--timeout", type=float)
    ap.add_argument("--tag", default="")
    ap.add_argument("--quiet", action="store_true", help="do not print LOG / HX data rows")
    ap.add_argument("--boot", action="store_true", help="reset the ESP32 first and capture the boot report")
    a = ap.parse_args()
    port = a.port or find_port()
    if not port:
        sys.exit("no serial port found - is the ESP32 plugged in?")
    cmd = " ".join(a.cmd)
    words = cmd.split()
    timeout = a.timeout
    if timeout is None:
        arg = float(words[1]) if len(words) > 1 else 0
        timeout = {"log": (arg or 30) + 15, "bmp": (arg or 3) + 10, "tach": (arg or 3) + 10,
                   "hx": (arg or 20) * 0.6 + 10, "all": 60}.get(words[0], 20)
    s = open_port(port)
    lines = []
    if a.boot:
        s.rts = True
        time.sleep(0.15)
        s.rts = False
        t0 = time.time()
        while time.time() - t0 < 10:
            l = read_line(s)
            if l:
                lines.append(l)
                print(l)
                if l == "READY":
                    break
    else:
        time.sleep(0.3)
        while s.in_waiting:
            l = read_line(s)
            if l:
                lines.append(l)
    s.reset_input_buffer()
    s.write((cmd + "\n").encode())
    t0 = time.time()
    done = False
    while time.time() - t0 < timeout:
        l = read_line(s)
        if not l:
            continue
        lines.append(l)
        if not (a.quiet and l.startswith(("LOG,", "HX,"))):
            print(l)
        if l.startswith("#END"):
            done = True
            break
    if not done:
        s.write(b"x")
        print("!! no #END within %.0f s" % timeout)
    s.close()
    log_stats(lines)
    LOGS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    name = "%s_%s%s.txt" % (stamp, words[0], ("_" + a.tag) if a.tag else "")
    (LOGS / name).write_text("# port %s  cmd '%s'\n" % (port, cmd) + "\n".join(lines) + "\n", encoding="utf-8")
    print("# saved logs/%s" % name)


if __name__ == "__main__":
    main()
