"""Tests for wind_tunnel_logger.py and reduce_bracketed.py - no hardware needed.

Run:  python -m unittest -v test_logger.py      (from the Logger folder)

Uses simulated lines in the firmware's format, a FakeSerial port object and synthetic
off/on/off drag runs. If a Wokwi serial capture exists it is parsed and replayed as well:
    working tree     ENR206_Wind_Tunnel/Logger/..         -> Simulation/Wokwi/serial_output.txt
    hand-over package 05_Firmware_and_Logger/Logger/../.. -> 06_Simulations/3_Wokwi_firmware/serial_output.txt
The plot tests need matplotlib (skipped with a message if it is missing).
"""

import contextlib
import csv
import datetime as dt
import io
import math
import random
import statistics
import tempfile
import threading
import time
import unittest
from pathlib import Path

import reduce_bracketed as rb
import wind_tunnel_logger as wl

try:
    import matplotlib  # noqa: F401
    HAVE_MPL = True
except ImportError:
    HAVE_MPL = False

LOGGER_DIR = Path(__file__).resolve().parent
EXAMPLE_SPEED_CAL = LOGGER_DIR / "speed_cal_example.csv"
HEADER = ",".join(wl.FIRMWARE_COLUMNS)

# Simulated session: boot noise, info lines, header, data (with NA fields), a reply, a bad line
SIM_LINES = [
    "ets Jun  8 2016 00:22:57",
    "rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)",
    "# ENR206 wind tunnel firmware - classic ESP32 DevKit V1",
    "# INTERLOCK: fan stays off until the knob is turned to zero",
    HEADER,
    "512,0.0,0,0.00,NA,NA,100653.3,25.08,24.31,0,12.000,300.0,3600,1.1758,0.0000,0x001D",
    "612,0.0,0,0.00,-41234,NA,100653.3,25.08,24.30,0,12.000,300.0,3600,1.1758,0.0000,0x0015",
    "# tare done: offset = -41230 counts",
    "1712,12.5,3000,100.00,-41210,NA,100653.3,25.08,24.29,1203,12.000,300.0,3600,1.1758,0.0012,0x0010",
    "1812,14.5,3000,100.00,-40210,0.4891,100653.3,25.08,24.29,1203,12.000,300.0,3600,1.1758,0.0012,0x0000",
    "1912,16.5,30",                      # truncated line (port opened mid-line)
    "2012,abc,3000,100.00,-40210,0.4891,1,2,3,4,5,6,7,8,9,0x0000",   # corrupted number
]

COUNTS_PER_N = 219000.0     # expected scale of the 1 kg cell


def fw_line(ms, duty, rpm, hx, force=None, flags=None, fan_mw="3600", acc="0.0012"):
    """One firmware CSV line. force=None -> 'NA' and NO_CAL set (unless flags is given)."""
    if flags is None:
        flags = 0x0010 if force is None else 0x0000
    f_txt = "NA" if force is None else f"{force:.6f}"
    hx_txt = "NA" if hx is None else str(int(round(hx)))
    return (f"{ms},{duty:.1f},{rpm:.0f},{rpm / 30:.2f},{hx_txt},{f_txt},100653.3,25.08,24.31,"
            f"1203,12.000,300.0,{fan_mw},1.1758,{acc},0x{flags:04X}")


def row(ms, duty=0.0, rpm=0.0, hx=1000, force=None, flags=None):
    return wl.parse_data_line(fw_line(ms, duty, rpm, hx, force, flags))


def synthetic_run(plan, step_counts, drift_per_s=0.0, noise=0.0, tau_s=0.8, base=120000.0,
                  calibrated=False, seed=1, rpm_per_pct=30.0, walk_per_min=0.0, spin_down_s=0.0,
                  rng=None):
    """Firmware lines for a duty plan [(duty_pct, seconds), ...] at 10 rows/s.

    The load cell follows the step with a first-order lag (tau_s), plus linear drift, a random
    walk (walk_per_min = counts rms after 1 min) and Gaussian noise; step_counts maps
    duty -> drag step in counts. spin_down_s > 0: after the fan is switched off the rpm falls
    linearly to 0 in spin_down_s seconds and the coasting rotor still gives a drag of
    step * (rpm / rpm_before)^2.
    """
    rng = rng or random.Random(seed)
    walk_sigma = walk_per_min / math.sqrt(600.0)
    lines, ms, level, walk = [], 1000, 0.0, 0.0
    prev_rpm, prev_step = 0.0, 0.0
    for duty, seconds in plan:
        for k in range(int(round(seconds * 10))):
            rpm = duty * rpm_per_pct
            target = step_counts.get(duty, 0.0)
            if duty == 0 and spin_down_s > 0 and prev_rpm > 0:
                frac = max(0.0, 1.0 - k * 0.1 / spin_down_s)
                rpm = prev_rpm * frac
                target = prev_step * frac ** 2
            level += (target - level) * (1 - math.exp(-0.1 / tau_s))
            if walk_sigma:
                walk += rng.gauss(0, walk_sigma)
            t = ms / 1000.0
            hx = base + drift_per_s * t + walk + level + (rng.gauss(0, noise) if noise else 0.0)
            force = (hx - base) / COUNTS_PER_N if calibrated else None
            lines.append(fw_line(ms, duty, rpm, hx, force))
            ms += 100
        if duty > 0:
            prev_rpm, prev_step = duty * rpm_per_pct, step_counts.get(duty, 0.0)
    return lines


def silence_stdout(test: unittest.TestCase) -> io.StringIO:
    """Capture print() output of main() for the rest of the test (keeps the test log readable)."""
    buf = io.StringIO()
    ctx = contextlib.redirect_stdout(buf)
    ctx.__enter__()
    test.addCleanup(ctx.__exit__, None, None, None)
    return buf


def find_wokwi_capture():
    """(path or None, list of folders looked in) for the Wokwi serial capture."""
    candidates = [
        LOGGER_DIR.parent.parent / "09_simulations" / "3_Wokwi_firmware", LOGGER_DIR.parent / "Simulation" / "Wokwi",                        # working tree
        LOGGER_DIR.parent.parent / "06_Simulations" / "3_Wokwi_firmware",  # hand-over package
        LOGGER_DIR.parent / "06_Simulations" / "3_Wokwi_firmware",
    ]
    for folder in candidates:
        p = folder / "serial_output.txt"
        if p.exists():
            return p, candidates
    return None, candidates


class FakeSerial:
    """Minimal stand-in for serial.Serial: readline() returns queued lines, write() records."""

    def __init__(self, lines):
        self._lines = [(l + "\r\n").encode() for l in lines]
        self.written = b""
        self.closed = False

    def readline(self):
        if self._lines:
            return self._lines.pop(0)
        time.sleep(0.01)      # like a 0.2 s timeout, but faster for tests
        return b""

    def write(self, data):
        self.written += data
        return len(data)

    def close(self):
        self.closed = True


class TestParsing(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(wl.classify_line(HEADER), "header")
        self.assertEqual(wl.classify_line(SIM_LINES[5]), "data")
        self.assertEqual(wl.classify_line("# tare done"), "comment")
        self.assertEqual(wl.classify_line(SIM_LINES[0]), "other")
        self.assertEqual(wl.classify_line("   "), "empty")
        self.assertEqual(wl.classify_line("millis,rpm"), "header")  # different header still a header

    def test_parse_data_with_na(self):
        row = wl.parse_data_line(SIM_LINES[5])
        self.assertIsNotNone(row)
        self.assertEqual(row["millis"], 512)
        self.assertIsNone(row["hx_raw"])
        self.assertIsNone(row["force_N_or_NA"])
        self.assertAlmostEqual(row["p_Pa"], 100653.3)
        self.assertAlmostEqual(row["T_bmp_C"], 25.08)
        self.assertAlmostEqual(row["rho"], 1.1758)
        self.assertEqual(row["status_flags"], 0x1D)
        self.assertEqual(wl.decode_status(row["status_flags"]),
                         ["INTERLOCK", "TARING", "HX_MISSING", "NO_CAL"])

    def test_parse_calibrated_force(self):
        row = wl.parse_data_line(SIM_LINES[9])
        self.assertEqual(row["hx_raw"], -40210)
        self.assertAlmostEqual(row["force_N_or_NA"], 0.4891)
        self.assertAlmostEqual(row["rpm"], 3000.0)
        self.assertEqual(wl.decode_status(row["status_flags"]), [])

    def test_bad_lines_rejected(self):
        self.assertIsNone(wl.parse_data_line(SIM_LINES[10]))   # wrong field count
        self.assertIsNone(wl.parse_data_line(SIM_LINES[11]))   # garbage number
        self.assertIsNone(wl.parse_data_line(HEADER))
        self.assertIsNone(wl.parse_data_line("# 1,2,3"))

    def test_rho_consistent_with_p_and_T(self):
        row = wl.parse_data_line(SIM_LINES[5])
        rho = row["p_Pa"] / (287.05 * (row["T_bmp_C"] + 273.15))
        self.assertAlmostEqual(rho, row["rho"], places=3)

    def test_output_path_name(self):
        p = wl.make_output_path(Path("data"), dt.datetime(2026, 10, 30, 13, 5, 9))
        self.assertEqual(p.name, "raw_20261030_130509.csv")
        self.assertEqual(p.parent.name, "data")
        p = wl.make_output_path(Path("data"), dt.datetime(2026, 10, 30, 13, 5, 9), prefix="replay")
        self.assertEqual(p.name, "replay_20261030_130509.csv")


class TestForceSixDecimals(unittest.TestCase):
    LINE = "23412,45.0,2700,90.00,-8388608,0.001415,100653.3,25.08,24.31,1203,12.000,300.0,3600,1.1758,0.0123,0x0000"

    def test_parse_six_decimal_force_and_24bit_counts(self):
        r = wl.parse_data_line(self.LINE)
        self.assertIsNotNone(r)
        self.assertEqual(r["force_N_or_NA"], 0.001415)          # exactly what was sent
        self.assertEqual(r["hx_raw"], -8388608)                 # most negative 24-bit count
        self.assertTrue(wl.is_calibrated(r))
        r2 = wl.parse_data_line(fw_line(100, 0.0, 0, 8388607, None))
        self.assertEqual(r2["hx_raw"], 8388607)
        self.assertFalse(wl.is_calibrated(r2))                  # NA + NO_CAL

    def test_number_but_no_cal_flag_is_not_calibrated(self):
        self.assertFalse(wl.is_calibrated(row(100, hx=5, force=0.5, flags=0x0010)))

    def test_fmt_force(self):
        self.assertEqual(wl.fmt_force(0.001415), "0.001415")
        self.assertEqual(wl.fmt_force(-0.0000004), "-0.000000")
        self.assertEqual(wl.fmt_force(None), "NA")
        self.assertEqual(wl.fmt_force(float("nan")), "NA")
        self.assertEqual(wl.fmt_force(512.0, "counts"), "+512")
        self.assertEqual(wl.fmt_force(-12.25, "counts"), "-12.2")

    def test_console_summary_prints_six_decimals(self):
        out = io.StringIO()
        s = wl.LoggerSession(FakeSerial([]), wl.RawCsvWriter(None), echo="info", out=out)
        s.handle_line(fw_line(1000, 0.0, 0, 120000, None))     # NO_CAL: counts shown
        s.handle_line(self.LINE)                                # 22 s later: calibrated
        text = out.getvalue()
        self.assertIn("F NA (hx 120000 counts)", text)
        self.assertIn("F 0.001415 N", text)
        self.assertIn("acc 0.0123 g", text)
        self.assertIn("Last force 0.001415 N", s.final_force_text(2.5))


class TestLiveBufferForce(unittest.TestCase):
    def test_counts_until_cal_then_newtons(self):
        b = wl.LiveBuffer(seconds=None)
        b.add(row(1000, hx=None))                        # no HX711 data yet -> NaN, no zero
        b.add(row(1100, hx=120000))                      # first valid sample = zero
        b.add(row(1200, hx=120300))
        b.add(row(1300, hx=120650))
        fs = b.force_series(2.5)
        self.assertEqual(fs["unit"], "counts")
        self.assertEqual(b.counts_zero, 120000)
        self.assertTrue(math.isnan(fs["y"][0]))
        self.assertEqual(fs["y"][1:], [0.0, 300.0, 650.0])
        # 'cal 219000' sent: the firmware now prints force in N and clears NO_CAL
        b.add(row(1400, hx=120700, force=0.003196))
        b.add(row(1500, hx=120710, force=0.003242))
        fs = b.force_series(2.5)
        self.assertEqual(fs["unit"], "N")
        self.assertTrue(all(math.isnan(v) for v in fs["y"][:4]))   # counts are not converted
        self.assertEqual(fs["y"][4:], [0.003196, 0.003242])
        self.assertAlmostEqual(fs["avg"][-1], (0.003196 + 0.003242) / 2)
        # calibration removed again -> back to counts (still relative to the same first sample)
        b.add(row(1600, hx=120720, force=None))
        self.assertEqual(b.force_series()["unit"], "counts")
        self.assertEqual(b.force_series()["y"][-1], 720.0)

    def test_esp32_reset_keeps_time_increasing(self):
        b = wl.LiveBuffer(seconds=None)
        for ms in (5000, 5100, 200, 300):
            b.add(row(ms))
        t = list(b.t)
        self.assertEqual(b.resets, 1)
        self.assertTrue(all(t2 > t1 for t1, t2 in zip(t, t[1:])))

    def test_window_limits_history(self):
        b = wl.LiveBuffer(seconds=1.0)          # 10 rows at 10 Hz
        for i in range(25):
            b.add(row(i * 100))
        self.assertEqual(len(b.t), 10)
        self.assertAlmostEqual(b.t[0], 1.5)


class TestRollingMean(unittest.TestCase):
    def test_trailing_window_at_10hz(self):
        t = [i * 0.1 for i in range(100)]
        y = [float(i) for i in range(100)]
        avg = wl.rolling_mean(t, y, 2.5)
        self.assertEqual(avg[0], 0.0)
        self.assertAlmostEqual(avg[4], 2.0)                    # partial window at the start
        self.assertAlmostEqual(avg[60], sum(range(36, 61)) / 25)   # 25 samples = 2.5 s
        self.assertAlmostEqual(avg[99], sum(range(75, 100)) / 25)

    def test_step_settles_after_window(self):
        t = [i * 0.1 for i in range(80)]
        y = [0.0] * 40 + [500.0] * 40
        avg = wl.rolling_mean(t, y, 2.0)
        self.assertEqual(avg[39], 0.0)
        self.assertAlmostEqual(avg[49], 250.0)                 # half way through the window
        self.assertEqual(avg[60], 500.0)

    def test_nan_and_none_skipped(self):
        nan = float("nan")
        avg = wl.rolling_mean([0, 0.1, 0.2, 0.3], [nan, 2.0, None, 4.0], 1.0)
        self.assertTrue(math.isnan(avg[0]))
        self.assertEqual(avg[1:], [2.0, 2.0, 3.0])
        self.assertEqual(wl.rolling_mean([], [], 2.5), [])


class TestSpeedCal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, text):
        p = self.dir / "cal.csv"
        p.write_text(text, encoding="utf-8")
        return p

    def test_example_file_interpolation_and_clamp(self):
        first = EXAMPLE_SPEED_CAL.read_text(encoding="utf-8").splitlines()[0]
        self.assertTrue(first.startswith("#") and "EXAMPLE" in first and "NOT A MEASUREMENT" in first)
        self.assertIn("R3.1", first)
        cal = wl.load_speed_cal(EXAMPLE_SPEED_CAL)
        self.assertEqual(len(cal), 8)                          # R3.1 nominal prediction
        self.assertEqual(cal(0), 0.0)
        self.assertAlmostEqual(cal(625), 1.215)
        self.assertAlmostEqual(cal(312.5), 1.215 / 2)          # between 0 and 625
        self.assertAlmostEqual(cal((1232 + 1737) / 2), (2.488 + 3.561) / 2)
        self.assertAlmostEqual(cal(1500), 2.488 + (1500 - 1232) / (1737 - 1232) * (3.561 - 2.488))
        self.assertAlmostEqual(cal(3000), 6.269)
        self.assertAlmostEqual(cal(4500), 6.269)               # clamped above the table
        self.assertIsNone(cal(None))

    def test_clamp_below_first_row_but_zero_at_zero_rpm(self):
        cal = wl.load_speed_cal(self._write("rpm,v_mps\n1800,3.88\n600,1.32\n"))   # unsorted ok
        self.assertEqual(cal(0), 0.0)
        self.assertAlmostEqual(cal(300), 1.32)                 # clamped, not extrapolated
        self.assertAlmostEqual(cal(1200), 2.6)

    def test_bad_files_rejected(self):
        for text in ("rpm,v_mps\n600,1.32\n",                  # only 1 row
                     "rpm,speed\n0,0\n600,1.32\n",             # wrong header
                     "0,0\n600,1.32\n",                        # no header
                     "rpm,v_mps\n0,0\n600,abc\n",              # not a number
                     "rpm,v_mps\n0,0\n600,1.3\n600,1.4\n",     # rpm twice
                     "rpm,v_mps\n0,0\n-5,1\n"):                # negative
            with self.assertRaises(ValueError, msg=text):
                wl.load_speed_cal(self._write(text))

    def test_buffer_and_summary_use_speed(self):
        cal = wl.load_speed_cal(EXAMPLE_SPEED_CAL)
        out = io.StringIO()
        s = wl.LoggerSession(FakeSerial([]), wl.RawCsvWriter(None), wl.LiveBuffer(speed_cal=cal),
                             echo="info", out=out)
        s.handle_line(fw_line(1000, 50.0, 1500, 120000))
        self.assertAlmostEqual(s.buffer.speed[-1], 3.0574, places=4)    # 1500 rpm, R3.1 table
        self.assertIn("v 3.06 m/s", out.getvalue())


class TestSaving(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = wl.make_output_path(Path(self.tmp.name) / "data")

    def tearDown(self):
        self.tmp.cleanup()

    def _read_back(self):
        with open(self.path, newline="", encoding="utf-8") as f:
            lines = f.read().splitlines()
        data = [r for r in csv.reader(l for l in lines if not l.startswith("#"))]
        return lines, data

    def test_writer_format(self):
        w = wl.RawCsvWriter(self.path, info="port TEST")
        t0 = dt.datetime(2026, 10, 30, 13, 0, 0, 123000)
        kinds = [w.write_line(l, t0) for l in SIM_LINES]
        w.close()
        self.assertEqual(kinds.count("data"), 6)        # truncated/corrupt lines start with a digit
        lines, data = self._read_back()
        self.assertTrue(lines[0].startswith("# ENR206 wind tunnel raw serial log"))
        self.assertEqual(data[0], wl.PC_COLUMNS + wl.FIRMWARE_COLUMNS)
        # every full data row has 2 PC columns + 16 firmware columns, raw text kept exactly
        full = [r for r in data[1:] if len(r) == 18]
        self.assertEqual(len(full), 5)
        self.assertEqual(full[0][0], "2026-10-30T13:00:00.123")
        self.assertEqual(",".join(full[0][2:]), SIM_LINES[5])
        # boot noise and info lines are kept as '#' lines with a timestamp
        self.assertIn("#2026-10-30T13:00:00.123 ets Jun  8 2016 00:22:57", lines)
        self.assertTrue(any("tare done" in l for l in lines if l.startswith("#")))

    def test_no_save_writer_counts_only(self):
        w = wl.RawCsvWriter(None)
        kinds = [w.write_line(l) for l in SIM_LINES]
        w.close()
        self.assertEqual(kinds.count("data"), 6)
        self.assertEqual(w.data_rows, 6)
        self.assertFalse(self.path.parent.exists())

    def test_unique_path_never_overwrites(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("x")
        p2 = wl.unique_path(self.path)
        self.assertNotEqual(p2, self.path)
        self.assertTrue(p2.name.endswith("_2.csv"))

    def test_session_with_fake_serial(self):
        port = FakeSerial(SIM_LINES)
        out = io.StringIO()
        w = wl.RawCsvWriter(self.path)
        s = wl.LoggerSession(port, w, echo="info", out=out)
        s.start()
        s.send_command("tare")
        s.send_command("cal 4321.5")
        deadline = time.time() + 3
        while w.data_rows < 6 and time.time() < deadline:
            time.sleep(0.02)
        s.stop()
        self.assertTrue(port.closed)
        self.assertEqual(port.written, b"tare\ncal 4321.5\n")
        self.assertEqual(w.data_rows, 6)
        self.assertEqual(len(s.buffer.t), 4)                 # only the 4 valid rows reach the plot
        self.assertAlmostEqual(s.buffer.t[-1], 1.812)
        self.assertEqual(list(s.buffer.rpm)[-1], 3000.0)
        self.assertIn("tare done", out.getvalue())         # info lines echoed to the console
        lines, _ = self._read_back()
        self.assertTrue(any("PC sent command: tare" in l for l in lines))

    def test_partial_line_reassembled(self):
        class SplitSerial(FakeSerial):
            def __init__(self):
                super().__init__([])
                self._lines = [b"1712,12.5,3000,100.00,-41210,NA,100653.3,", b"25.08,24.29,1203,12.000,"
                               b"300.0,3600,1.1758,0.0012,0x0010\r\n"]
        port = SplitSerial()
        w = wl.RawCsvWriter(self.path)
        s = wl.LoggerSession(port, w, echo="none")
        s.start()
        deadline = time.time() + 2
        while w.data_rows < 1 and time.time() < deadline:
            time.sleep(0.02)
        s.stop()
        self.assertEqual(w.data_rows, 1)
        self.assertEqual(len(s.buffer.t), 1)

    def test_clean_exit_on_quit(self):
        port = FakeSerial([])
        w = wl.RawCsvWriter(self.path)
        s = wl.LoggerSession(port, w, echo="none")
        s.start()
        answers = iter(["help", "quit"])
        t = threading.Thread(target=wl.command_input_loop, args=(s, lambda: next(answers)))
        t.start()
        t.join(timeout=2)
        self.assertFalse(t.is_alive())
        self.assertTrue(s.stop_event.is_set())
        s.stop()
        self.assertEqual(port.written, b"help\n")
        self.assertTrue(port.closed)

    def test_serial_error_stops_session(self):
        class BrokenSerial(FakeSerial):
            def readline(self):
                raise OSError("device unplugged")
        w = wl.RawCsvWriter(self.path)
        s = wl.LoggerSession(BrokenSerial([]), w, echo="none")
        s.start()
        self.assertTrue(s.stop_event.wait(2))
        s.stop()
        self.assertIsInstance(s.error, OSError)


def drag_capture_lines():
    """A Wokwi-like serial text: boot/info lines, header, NO_CAL off/on/off with a 500-count drag
    step, then 'cal' and calibrated rows; INA219/MPU6050 values NA part of the time."""
    lines = ["ets Jul 29 2019 12:21:46", "",
             "# ENR206 wind tunnel firmware - classic ESP32 DevKit V1",
             "# load cell: not calibrated - force = NA (use: cal <counts_per_N>)", HEADER]
    data = synthetic_run([(0.0, 8), (50.0, 10), (0.0, 8)], {50.0: 500.0}, noise=25.0, seed=3)
    for i, l in enumerate(data):
        if 20 <= i < 40:                                    # INA219 + MPU6050 missing for 2 s
            f = l.split(",")
            f[12], f[14] = "NA", "NA"
            l = ",".join(f)
        lines.append(l)
    lines.append("# cal set: 219000.000 counts per N, saved to NVS")
    ms0 = int(data[-1].split(",")[0]) + 100
    for k in range(30):
        lines.append(fw_line(ms0 + 100 * k, 0.0, 0, 120000 + 3, 3 / COUNTS_PER_N))
    return lines


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.capture = self.dir / "wokwi_capture.txt"
        self.capture.write_text("\n".join(drag_capture_lines()) + "\n", encoding="utf-8")
        self.console = silence_stdout(self)

    def tearDown(self):
        self.tmp.cleanup()

    def test_replay_port_feeds_session_and_drag_step_is_visible(self):
        port = wl.ReplayPort(self.capture)
        buf = wl.LiveBuffer(seconds=None)
        s = wl.LoggerSession(port, wl.RawCsvWriter(None), buf, echo="none")
        s.start()
        self.assertTrue(port.eof.wait(5))
        s.stop()
        self.assertEqual(buf.rows, 260 + 30)
        self.assertEqual(buf.force_series()["unit"], "N")       # last rows are calibrated
        # the counts series still holds the NO_CAL part: rolling mean on vs off ~ 500 counts
        t, c = list(buf.t), list(buf.counts)
        avg = wl.rolling_mean(t, c, 2.5)
        on_end, off_end = 80 + 99, 79                           # last row of the on / first off segment
        self.assertAlmostEqual(avg[on_end] - avg[off_end], 500.0, delta=30.0)

    def test_replay_speed_waits_between_rows(self):
        waits = []
        port = wl.ReplayPort(self.capture, speed=10.0, sleep=waits.append)
        while not port.eof.is_set():
            port.readline()
        data_waits, eof_wait = waits[:-1], waits[-1]            # the last sleep is the EOF poll
        self.assertEqual(len(data_waits), 289)                  # one wait between consecutive rows
        self.assertTrue(all(abs(w - 0.01) < 1e-9 for w in data_waits))   # 100 ms ESP32 time / 10
        self.assertEqual(eof_wait, 0.01)
        self.assertEqual(wl.ReplayPort(self.capture).speed, 0.0)  # default: as fast as possible

    def test_replay_without_plot_writes_csv(self):
        out = self.dir / "out"
        rc = wl.main(["--replay", str(self.capture), "--outdir", str(out), "--echo", "none"])
        self.assertEqual(rc, 0)
        files = list(out.glob("replay_*.csv"))
        self.assertEqual(len(files), 1)
        lines = files[0].read_text(encoding="utf-8").splitlines()
        self.assertIn("replay of", lines[0])
        self.assertEqual(sum(1 for l in lines if not l.startswith("#")), 1 + 290)   # header + rows
        # the saved file reduces to the injected 500-count step
        steps, _ = rb.reduce_rows(rb.read_rows(files[0]))
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["unit"], "counts")
        self.assertAlmostEqual(steps[0]["delta"], 500.0, delta=4 * steps[0]["se"] + 5)

    @unittest.skipUnless(HAVE_MPL, "matplotlib not installed")
    def test_replay_plot_out_png_headless(self):
        png = self.dir / "plots" / "replay.png"
        out = self.dir / "out"
        rc = wl.main(["--replay", str(self.capture), "--plot-out", str(png), "--outdir", str(out),
                      "--speed-cal", str(EXAMPLE_SPEED_CAL), "--echo", "none", "--avg-s", "2.0"])
        self.assertEqual(rc, 0)
        self.assertTrue(png.exists())
        self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertGreater(png.stat().st_size, 10000)
        self.assertEqual(len(list(out.glob("replay_*.csv"))), 1)

    @unittest.skipUnless(HAVE_MPL, "matplotlib not installed")
    def test_plot_survives_all_na_and_no_data(self):
        plt = wl.import_pyplot(headless=True)
        # every optional channel NA, no HX711 at all
        b = wl.LiveBuffer(seconds=None)
        for k in range(30):
            l = fw_line(1000 + 100 * k, 0.0, 0, None, None, flags=0x00D8, fan_mw="NA", acc="NA")
            b.add(wl.parse_data_line(l))
        lp = wl.LivePlot(b, plt=plt)
        p = lp.save(self.dir / "all_na.png")
        lp.close()
        self.assertTrue(p.exists())
        # no data rows at all
        lp = wl.LivePlot(wl.LiveBuffer(), plt=plt)
        p = lp.save(self.dir / "empty.png")
        lp.close()
        self.assertTrue(p.exists())

    @unittest.skipUnless(HAVE_MPL, "matplotlib not installed")
    def test_plot_switches_axis_to_newtons(self):
        plt = wl.import_pyplot(headless=True)
        b = wl.LiveBuffer(seconds=None)
        b.add(row(1000, hx=120000))
        lp = wl.LivePlot(b, plt=plt)
        lp.update()
        self.assertIn("counts", lp.axes[-1].get_ylabel())
        self.assertIn("counts +0", lp.suptitle.get_text())
        b.add(row(1100, hx=120310, force=0.001415))
        lp.update()
        self.assertEqual(lp.axes[-1].get_ylabel(), "Force [N]")
        self.assertIn("F 0.001415 N", lp.suptitle.get_text())
        self.assertIn("1 earlier uncalibrated samples not shown", lp.axes[-1].get_title(loc="left"))
        lp.close()

    def test_no_save_and_bad_options(self):
        out = self.dir / "out"
        rc = wl.main(["--replay", str(self.capture), "--outdir", str(out), "--no-save", "--echo", "none"])
        self.assertEqual(rc, 0)
        self.assertFalse(out.exists())
        self.assertEqual(wl.main(["--replay", str(self.dir / "missing.txt"), "--no-save"]), 1)
        bad = self.dir / "bad_cal.csv"
        bad.write_text("rpm,v_mps\n0,0\n", encoding="utf-8")
        self.assertEqual(wl.main(["--replay", str(self.capture), "--no-save", "--speed-cal", str(bad)]), 1)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as err:
            wl.main(["--replay", str(self.capture), "--avg-s", "0"])
        self.assertIn("--avg-s must be > 0", err.getvalue())


class TestReduceBracketed(unittest.TestCase):
    PLAN = [(0.0, 12), (50.0, 15), (0.0, 12), (80.0, 15), (0.0, 12)]
    STEPS = {50.0: 500.0, 80.0: 800.0}

    def test_recovers_steps_with_linear_drift_and_noise(self):
        lines = synthetic_run(self.PLAN, self.STEPS, drift_per_s=2.0, noise=25.0, tau_s=0.8, seed=7)
        rows = [wl.parse_data_line(l) for l in lines]
        steps, skipped = rb.reduce_rows(rows)
        self.assertEqual(skipped, [])
        self.assertEqual(len(steps), 2)
        for s, duty, true in zip(steps, (50.0, 80.0), (500.0, 800.0)):
            self.assertEqual(s["unit"], "counts")
            self.assertAlmostEqual(s["duty_pct"], duty)
            self.assertEqual(s["n_on"], 120)                    # 15 s - 3 s settling at 10 /s
            self.assertEqual((s["n_off_before"], s["n_off_after"]), (90, 90))
            self.assertAlmostEqual(s["zero_drift"], 2.0 * 27, delta=15)   # drift visible
            self.assertLess(abs(s["delta"] - true), 4 * s["se"])
            self.assertAlmostEqual(s["sd"], 25.0, delta=6)
            # white noise + linear drift only: block SE ~ the independent-sample value
            naive = 25 * math.sqrt(1 / 120 + 0.5 / 90)
            self.assertAlmostEqual(s["se_noise"], naive, delta=0.45 * naive)
            self.assertGreaterEqual(s["se"], s["se_noise"])
            self.assertEqual(s["min_blocks"], 3)                # 9 s off / 12 s on in 3 s blocks
            self.assertEqual(s["off_dropped_rpm"], 0)
            self.assertIsNotNone(s["se_drift"])                 # 3 off segments: D estimable
        # without bracketing (on minus the off segment before) the drift would bias the step
        self.assertGreater(steps[0]["on_mean"] - steps[0]["off_before_mean"] - 500.0, 20)

    def test_exact_for_asymmetric_off_segments_noise_free(self):
        plan = [(0.0, 8), (50.0, 15), (0.0, 20)]
        lines = synthetic_run(plan, self.STEPS, drift_per_s=3.0, noise=0.0, tau_s=0.3)
        rows = [wl.parse_data_line(l) for l in lines]
        (s,), _ = rb.reduce_rows(rows, zero_mode="interp")
        self.assertAlmostEqual(s["delta"], 500.0, delta=0.6)    # +-0.5 count rounding in hx_raw
        (m,), _ = rb.reduce_rows(rows, zero_mode="mean")
        self.assertGreater(abs(m["delta"] - 500.0), 5.0)        # plain mean is biased here

    def test_settling_time_discards_transient(self):
        lines = synthetic_run(self.PLAN[:3], self.STEPS, noise=0.0, tau_s=0.6)
        rows = [wl.parse_data_line(l) for l in lines]
        (s3,), _ = rb.reduce_rows(rows, settle_s=3.0)
        (s0,), _ = rb.reduce_rows(rows, settle_s=0.0, off_rpm0_s=-1)   # rpm rule would hide it
        self.assertAlmostEqual(s3["delta"], 500.0, delta=3.0)
        self.assertLess(s0["delta"], 480.0)                      # lag included -> too small

    def test_calibrated_force_in_newtons(self):
        lines = synthetic_run(self.PLAN[:3], self.STEPS, drift_per_s=1.0, noise=25.0, calibrated=True)
        rows = [wl.parse_data_line(l) for l in lines]
        (s,), _ = rb.reduce_rows(rows)
        self.assertEqual(s["unit"], "N")
        self.assertAlmostEqual(s["delta"], 500.0 / COUNTS_PER_N, delta=4 * s["se"])
        self.assertEqual(rb.format_value("delta", 0.0022831, "N"), "0.002283")
        (c,), _ = rb.reduce_rows(rows, quantity="counts")
        self.assertEqual(c["unit"], "counts")

    def test_unbracketed_and_ramps(self):
        # ramp up (slew 2 %/row) to a plateau without an off segment after it
        lines = synthetic_run([(0.0, 10)] + [(float(d), 0.1) for d in range(2, 50, 2)] +
                              [(50.0, 12), (30.0, 12)], self.STEPS)
        rows = [wl.parse_data_line(l) for l in lines]
        steps, skipped = rb.reduce_rows(rows)
        self.assertEqual(steps, [])
        self.assertEqual(len(skipped), 2)
        self.assertIn("no fan-off segment after", skipped[0])
        self.assertIn("no fan-off segment before", skipped[1])

    def test_ramp_between_off_and_plateau_is_ignored(self):
        ramp_up = [(float(d), 0.1) for d in range(6, 50, 2)]
        lines = synthetic_run([(0.0, 10)] + ramp_up + [(50.0, 12)] + ramp_up[::-1] + [(0.0, 10)],
                              self.STEPS, tau_s=0.3)
        rows = [wl.parse_data_line(l) for l in lines]
        steps, skipped = rb.reduce_rows(rows)
        self.assertEqual((len(steps), skipped), (1, []))
        self.assertAlmostEqual(steps[0]["delta"], 500.0, delta=1.0)

    def test_reset_splits_runs(self):
        a = synthetic_run([(0.0, 8), (50.0, 8)], self.STEPS)       # on at the end of run 1
        b = synthetic_run([(0.0, 8), (50.0, 8), (0.0, 8)], self.STEPS)   # millis restart
        rows = [wl.parse_data_line(l) for l in a + b]
        steps, skipped = rb.reduce_rows(rows)
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["run"], 2)
        self.assertEqual(len(skipped), 1)

    def test_block_se_unit(self):
        # 4 blocks of 3 s with means 0, 2, 0, 2 and no scatter inside the blocks
        pts = [(i * 0.1, 0.0 if (i // 30) % 2 == 0 else 2.0) for i in range(120)]
        se, nb = rb._block_se(pts, 3.0)
        self.assertEqual(nb, 4)
        self.assertAlmostEqual(se, statistics.stdev([0, 2, 0, 2]) / 2)
        se1, nb1 = rb._block_se(pts[:50], 3.0)                  # 5 s -> 1 block: naive fallback
        self.assertEqual(nb1, 1)
        self.assertAlmostEqual(se1, statistics.stdev([v for _, v in pts[:50]]) / math.sqrt(50))

    def _se_check(self, walk_per_min, files=40, steps_per_file=5):
        """Empirical rms error of delta vs mean reported se over many synthetic brackets."""
        plan = [(0.0, 15)] + [(50.0, 20), (0.0, 15)] * steps_per_file
        rng = random.Random(2026)
        err, se, se_noise = [], [], []
        for _ in range(files):
            lines = synthetic_run(plan, {50.0: 500.0}, noise=25.0, walk_per_min=walk_per_min, rng=rng)
            steps, _ = rb.reduce_rows([wl.parse_data_line(l) for l in lines])
            for s in steps:
                err.append(s["delta"] - 500.0)
                se.append(s["se"])
                se_noise.append(s["se_noise"])
        emp = math.sqrt(statistics.fmean(e * e for e in err))
        return len(err), emp, statistics.fmean(se), statistics.fmean(se_noise)

    def test_se_matches_empirical_scatter_with_random_walk_drift(self):
        """Review item: 10 counts/min random-walk drift + 25 counts white noise."""
        n, emp, se, se_noise = self._se_check(walk_per_min=10.0)
        print(f"\n    [se check] random walk 10 counts/min + white 25 counts, {n} brackets "
              f"(15 s off / 20 s on): empirical rms error {emp:.2f} counts, mean se {se:.2f} "
              f"(ratio {se / emp:.2f}); block-only se_noise {se_noise:.2f} (ratio {se_noise / emp:.2f})",
              end=" ... ")
        self.assertEqual(n, 200)
        self.assertLess(abs(se / emp - 1.0), 0.30)
        self.assertLess(se_noise / emp, 0.85)          # the drift term is really needed

    def test_se_matches_empirical_scatter_white_noise_only(self):
        n, emp, se, _ = self._se_check(walk_per_min=0.0, files=30)
        print(f"\n    [se check] white 25 counts only, {n} brackets: empirical {emp:.2f}, "
              f"mean se {se:.2f} (ratio {se / emp:.2f})", end=" ... ")
        self.assertLess(abs(se / emp - 1.0), 0.30)

    def test_fan_spin_down_rows_dropped(self):
        plan = [(0.0, 12), (50.0, 15), (0.0, 12)]
        lines = synthetic_run(plan, self.STEPS, noise=0.0, tau_s=0.3, spin_down_s=8.0)
        rows = [wl.parse_data_line(l) for l in lines]
        (s,), _ = rb.reduce_rows(rows)                           # default: rpm 0 for 2 s
        self.assertAlmostEqual(s["delta"], 500.0, delta=1.0)
        # off-after: settling ends at 3 s, rpm = 0 from 8 s, + 2 s -> 70 rows dropped, 20 left
        self.assertAlmostEqual(s["off_dropped_rpm"], 70, delta=2)
        self.assertEqual(s["n_off_after"], 120 - 30 - s["off_dropped_rpm"])
        (old,), _ = rb.reduce_rows(rows, off_rpm0_s=-1)          # rule off: coasting drag biases
        self.assertEqual(old["off_dropped_rpm"], 0)
        self.assertLess(old["delta"], 490.0)

    def test_rpm_na_falls_back_to_settle_time(self):
        lines = synthetic_run([(0.0, 12), (50.0, 15), (0.0, 12)], self.STEPS, tau_s=0.3)
        rows = [wl.parse_data_line(l) for l in lines]
        for r in rows:
            r["rpm"] = None                                      # no tach data at all
        (s,), _ = rb.reduce_rows(rows)
        self.assertEqual((s["off_dropped_rpm"], s["n_off_after"]), (0, 90))

    def test_fixed_tach_needs_rule_off(self):
        # Wokwi: the tach is a fixed clock, rpm never reaches 0 -> off segments unusable
        lines = synthetic_run([(0.0, 12), (50.0, 15), (0.0, 12)], self.STEPS, tau_s=0.3)
        rows = [wl.parse_data_line(l) for l in lines]
        for r in rows:
            r["rpm"] = 3000.0
        steps, skipped = rb.reduce_rows(rows)
        self.assertEqual(steps, [])
        self.assertIn("rpm not 0", skipped[0])
        steps, _ = rb.reduce_rows(rows, off_rpm0_s=-1)
        self.assertEqual(len(steps), 1)

    def test_cli_on_logger_csv_with_speed_cal(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw_test.csv"
            w = wl.RawCsvWriter(raw, info="synthetic")
            for l in ["# info"] + synthetic_run(self.PLAN, self.STEPS, drift_per_s=1.0, noise=25.0):
                w.write_line(l)
            w.close()
            out = Path(tmp) / "steps.csv"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = rb.main([str(raw), "--out", str(out), "--speed-cal", str(EXAMPLE_SPEED_CAL)])
            self.assertEqual(rc, 0)
            with open(out, newline="", encoding="utf-8") as f:
                table = list(csv.DictReader(f))
            self.assertEqual(list(table[0].keys()), rb.OUTPUT_COLUMNS)
            self.assertEqual(len(table), 2)
            self.assertEqual(table[0]["rpm"], "1500.0")
            self.assertEqual(table[0]["v_mps"], "3.06")              # 1500 rpm in the example table
            self.assertEqual(table[1]["v_mps"], "4.98")              # 2400 rpm
            self.assertEqual(table[0]["off_dropped_rpm"], "0")
            self.assertIn("zero random-walk rate", buf.getvalue())
            self.assertAlmostEqual(float(table[1]["delta"]), 800.0, delta=15)
            self.assertIn("delta", buf.getvalue())
            # default output name next to the input
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rb.main([str(raw)]), 0)
            self.assertTrue((Path(tmp) / "raw_test_steps.csv").exists())


def fw_line_dp(ms, duty, rpm, hx, dp, v=None, p_test="100640.0", flags=0x0010):
    """A current-firmware line (19 fields): fw_line + p_test_Pa, dp_Pa, v_dp_mps."""
    dp_txt = "NA" if dp is None else f"{dp:.2f}"
    if v is None and dp is not None:
        v = wl.airspeed_from_dp(dp, 1.1758)
    v_txt = "NA" if v is None else f"{v:.2f}"
    return fw_line(ms, duty, rpm, hx, flags=flags) + f",{p_test},{dp_txt},{v_txt}"


class TestAirspeedPair(unittest.TestCase):
    """R3.2: airspeed from the two BMP280s (settling-chamber tap minus balance box)."""

    def test_columns_extend_r31(self):
        self.assertEqual(wl.FIRMWARE_COLUMNS[:16], wl.FIRMWARE_COLUMNS_R31)
        self.assertEqual(wl.FIRMWARE_COLUMNS[16:], ["p_test_Pa", "dp_Pa", "v_dp_mps"])
        self.assertEqual(wl.classify_line(",".join(wl.FIRMWARE_COLUMNS_R31)), "header")

    def test_firmware_header_matches(self):
        """CSV_HEADER in the .ino must equal FIRMWARE_COLUMNS."""
        ino = LOGGER_DIR.parent.parent / "06_firmware" / "NEW_ENR206_WindTunnel" / "NEW_ENR206_WindTunnel.ino"
        if not ino.exists():
            self.skipTest("firmware source not found")
        text = ino.read_text(encoding="utf-8")
        start = text.index("CSV_HEADER[] =")
        block = text[start:text.index(";", start)]
        header = "".join(part for part in block.split('"')[1::2])
        self.assertEqual(header.split(","), wl.FIRMWARE_COLUMNS)
        decl = text.split("const float    DP_K", 1)[1]
        k = float(decl.split("=", 1)[1].split("f", 1)[0])
        self.assertAlmostEqual(k, wl.DP_K)

    def test_parse_current_and_r31_lines(self):
        r = wl.parse_data_line(fw_line_dp(100, 50.0, 1800, 1000, 9.6))
        self.assertAlmostEqual(r["dp_Pa"], 9.6)
        self.assertAlmostEqual(r["p_test_Pa"], 100640.0)
        self.assertAlmostEqual(r["v_dp_mps"], round(wl.airspeed_from_dp(9.6, 1.1758), 2))
        old = wl.parse_data_line(fw_line(100, 50.0, 1800, 1000))
        self.assertIsNotNone(old)
        self.assertIsNone(old["dp_Pa"])
        self.assertIsNone(old["v_dp_mps"])
        na = wl.parse_data_line(fw_line_dp(100, 0.0, 0, 1000, None, v=None, p_test="NA"))
        self.assertIsNone(na["dp_Pa"])
        self.assertIsNone(na["v_dp_mps"])

    def test_airspeed_formula(self):
        # q = 0.5 * 1.2 * 5^2 = 15 Pa -> 5 m/s with k = 1
        self.assertAlmostEqual(wl.airspeed_from_dp(15.0, 1.2, k=1.0), 5.0)
        self.assertAlmostEqual(wl.airspeed_from_dp(15.0 * 0.9375, 1.2, k=0.9375), 5.0)
        self.assertEqual(wl.airspeed_from_dp(-0.4, 1.2), 0.0)
        self.assertIsNone(wl.airspeed_from_dp(None, 1.2))
        self.assertIsNone(wl.airspeed_from_dp(10.0, None))

    def test_live_buffer_prefers_measured_airspeed(self):
        cal = wl.load_speed_cal(EXAMPLE_SPEED_CAL)
        b = wl.LiveBuffer(speed_cal=cal)
        b.add(wl.parse_data_line(fw_line(0, 50.0, 1800, 1000)))       # R3.1 line: no pair
        self.assertFalse(b.has_dp)
        b.add(wl.parse_data_line(fw_line_dp(100, 50.0, 1800, 1000, 9.6)))
        self.assertTrue(b.has_dp)
        self.assertAlmostEqual(list(b.v_dp)[-1], round(wl.airspeed_from_dp(9.6, 1.1758), 2))

    @unittest.skipUnless(HAVE_MPL, "matplotlib not installed")
    def test_plot_airspeed_panel_source(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        b = wl.LiveBuffer()
        p = wl.LivePlot(b, plt=plt)
        self.assertIn("rpm", p.axes[2].get_ylabel())
        b.add(wl.parse_data_line(fw_line_dp(100, 50.0, 1800, 1000, 9.6)))
        p.update()
        # as built (20 Nov): airspeed always from fan rpm; the pressure pair dp has its own panel
        self.assertIn("from fan rpm", p.axes[2].get_ylabel())
        self.assertIn("dp", p.axes[3].get_ylabel())
        self.assertIn("v %.2f m/s" % (1800 * wl.LivePlot.V_PER_RPM), p.suptitle.get_text())
        plt.close(p.fig)

    def test_reduce_brackets_dp(self):
        """off / on / off with a 3 Pa zero error in the firmware dp: the bracket removes it."""
        lines, ms = [], 0
        for duty, rpm, dp, n in ((0.0, 0, 3.0, 150), (60.0, 1900, 3.0 + 12.0, 200), (0.0, 0, 3.0, 150)):
            for _ in range(n):
                lines.append(fw_line_dp(ms, duty, rpm, 1000 + (300 if duty else 0), dp))
                ms += 100
        steps, skipped = rb.reduce_rows([wl.parse_data_line(l) for l in lines])
        self.assertEqual(len(steps), 1, skipped)
        self.assertAlmostEqual(steps[0]["dp_Pa"], 12.0, places=6)
        self.assertAlmostEqual(steps[0]["v_dp_mps"], math.sqrt(2 * 12.0 / (1.1758 * wl.DP_K)), places=6)
        old = [wl.parse_data_line(fw_line(m * 100, d, r, 1000)) for m, (d, r) in
               enumerate([(0.0, 0)] * 150 + [(60.0, 1900)] * 200 + [(0.0, 0)] * 150)]
        steps, _ = rb.reduce_rows(old)
        self.assertIsNone(steps[0]["dp_Pa"])
        self.assertIsNone(steps[0]["v_dp_mps"])

    def test_read_rows_both_file_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "raw.csv"
            p.write_text("# session\n" + ",".join(wl.PC_COLUMNS + wl.FIRMWARE_COLUMNS) + "\n"
                         + "2026-11-05T10:00:00,1.0," + fw_line_dp(0, 0.0, 0, 1000, 0.1) + "\n"
                         + "2026-11-05T10:00:01,1.1," + fw_line(100, 0.0, 0, 1000) + "\n"
                         + fw_line_dp(200, 0.0, 0, 1000, 0.2) + "\n", encoding="utf-8")
            rows = rb.read_rows(p)
            self.assertEqual([r["millis"] for r in rows], [0, 100, 200])
            self.assertAlmostEqual(rows[0]["dp_Pa"], 0.1)
            self.assertIsNone(rows[1]["dp_Pa"])


class TestRecordedWokwiOutput(unittest.TestCase):
    """Parses (and replays) the serial text captured from the Wokwi run, if it exists."""

    def setUp(self):
        self.capture, self.looked_in = find_wokwi_capture()
        if self.capture is None:
            self.skipTest("no Wokwi serial capture found; looked for serial_output.txt in: "
                          + "; ".join(str(p) for p in self.looked_in))
        self.console = silence_stdout(self)

    def test_wokwi_capture_parses(self):
        lines = self.capture.read_text(encoding="utf-8", errors="replace").splitlines()
        rows = [wl.parse_data_line(l) for l in lines if wl.classify_line(l) == "data"]
        good = [r for r in rows if r is not None]
        self.assertGreater(len(good), 0, "no valid data rows in the Wokwi capture")
        # at least 95 % of the data-looking lines must parse
        self.assertGreaterEqual(len(good), 0.95 * len(rows))
        # the recorded captures come from the R3.1 firmware (16 columns, no airspeed pair)
        headers = (HEADER, ",".join(wl.FIRMWARE_COLUMNS_R31))
        self.assertTrue(any(l.strip() in headers for l in lines), "header line missing")

    @unittest.skipUnless(HAVE_MPL, "matplotlib not installed")
    def test_wokwi_capture_replays_to_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "wokwi.png"
            rc = wl.main(["--replay", str(self.capture), "--plot-out", str(png), "--no-save",
                          "--echo", "none"])
            self.assertEqual(rc, 0)
            self.assertTrue(png.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
