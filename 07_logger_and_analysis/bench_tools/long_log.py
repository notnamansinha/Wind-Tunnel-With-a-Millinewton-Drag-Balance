"""Robust long logger for the FINAL firmware: python long_log.py <seconds> <tag>
Writes every line with a PC timestamp to logs/<stamp>_final_<tag>.txt as it arrives.
If the USB drops (seen at fan plug-in), it waits for COM3 to come back, reopens and carries on."""
import datetime, sys, time
import serial, serial.tools.list_ports as lp

PORT = "COM3"


def open_port():
    s = serial.Serial()
    s.port, s.baudrate, s.timeout, s.write_timeout = PORT, 115200, 0.2, 2
    s.dtr = False
    s.rts = False
    s.open()
    return s


def main():
    secs, tag = float(sys.argv[1]), sys.argv[2]
    name = "logs/%s_final_%s.txt" % (datetime.datetime.now().strftime("%Y%m%d_%H%M%S"), tag)
    f = open(name, "w", encoding="utf-8", buffering=1)
    t0 = time.time()
    s, drops = None, 0
    while time.time() - t0 < secs:
        if s is None:
            try:
                s = open_port()
                f.write("# PC %.1f port open\n" % (time.time() - t0))
            except Exception as e:
                time.sleep(1.0)
                continue
        try:
            l = s.readline().decode("utf-8", errors="replace").strip()
        except Exception as e:
            drops += 1
            f.write("# PC %.1f USB DROP: %s\n" % (time.time() - t0, e))
            try:
                s.close()
            except Exception:
                pass
            s = None
            continue
        if l:
            f.write("%.2f|%s\n" % (time.time() - t0, l))
    f.write("# PC %.1f end, USB drops %d\n" % (time.time() - t0, drops))
    f.close()
    print("saved", name, "drops", drops)


if __name__ == "__main__":
    main()
