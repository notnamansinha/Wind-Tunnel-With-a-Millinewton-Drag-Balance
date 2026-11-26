"""Talk to the FINAL firmware (NEW_ENR206_WindTunnel): optional reset + boot capture, send commands, capture output.
  python final_fw_session.py --boot 8 --cmd "cal -293800" --cmd cal --read 10 --tag final_boot
Saves everything to logs/<stamp>_final_<tag>.txt and prints the non-CSV lines plus a CSV summary."""
import argparse, datetime, math, pathlib, statistics as st, time
import serial

HERE = pathlib.Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM3")
    ap.add_argument("--boot", type=float, default=0, help="reset and read this many seconds first")
    ap.add_argument("--cmd", action="append", default=[])
    ap.add_argument("--wait", type=float, default=2.0, help="seconds to read after each command")
    ap.add_argument("--read", type=float, default=5.0, help="seconds of output to read at the end")
    ap.add_argument("--tag", default="session")
    a = ap.parse_args()
    s = serial.Serial()
    s.port, s.baudrate, s.timeout, s.write_timeout = a.port, 115200, 0.2, 2
    s.dtr = False
    s.rts = False
    s.open()
    lines = []

    def read_for(sec):
        t0 = time.time()
        while time.time() - t0 < sec:
            l = s.readline().decode("utf-8", errors="replace").rstrip()
            if l:
                lines.append(l)

    if a.boot:
        s.rts = True
        time.sleep(0.15)
        s.rts = False
        read_for(a.boot)
    else:
        read_for(0.5)
    for c in a.cmd:
        lines.append(">>> " + c)
        s.write((c + "\n").encode())
        read_for(a.wait)
    read_for(a.read)
    s.close()
    hdr = None
    rows = []
    for l in lines:
        if l.startswith("millis,"):
            hdr = l.split(",")
        elif l and l[0].isdigit() and hdr and l.count(",") == len(hdr) - 1:
            rows.append(l.split(","))
        else:
            print(l)
    if hdr and rows:
        print("# %d CSV rows" % len(rows))
        for i, n in enumerate(hdr):
            vals = []
            for r in rows:
                try:
                    v = float(r[i]) if not r[i].startswith("0x") else None
                except ValueError:
                    v = None
                if v is not None and not math.isnan(v):
                    vals.append(v)
            if n == "status_flags":
                print("#   %-16s last %s" % (n, rows[-1][i]))
            elif vals:
                print("#   %-16s mean %12.4f  sd %10.4f  n %d" % (n, st.fmean(vals), st.stdev(vals) if len(vals) > 1 else 0, len(vals)))
            else:
                print("#   %-16s NA" % n)
    (HERE / "logs").mkdir(exist_ok=True)
    name = "%s_final_%s.txt" % (datetime.datetime.now().strftime("%Y%m%d_%H%M%S"), a.tag)
    (HERE / "logs" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("# saved logs/" + name)


if __name__ == "__main__":
    main()
