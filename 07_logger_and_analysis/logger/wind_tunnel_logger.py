#!/usr/bin/env python3
"""ENR206 wind tunnel - USB serial logger (R3.1).

Reads the 10 Hz CSV stream from the ESP32 firmware (Firmware/ENR206_WindTunnel), saves every
line with a PC timestamp, optionally shows a live plot, and forwards commands you type
(help, tare, cal <counts_per_N>, duty <pct>, auto, i2cscan, header) to the ESP32.
It can also REPLAY a saved serial text (for example copied from the Wokwi serial monitor)
through exactly the same parser, buffer and plot code, without any serial port.

Usage examples
    python wind_tunnel_logger.py --list                       # show serial ports
    python wind_tunnel_logger.py                              # pick a port interactively
    python wind_tunnel_logger.py --port COM5 --plot           # log + live plot
    python wind_tunnel_logger.py --port COM5 --plot --speed-cal speed_cal_example.csv
    python wind_tunnel_logger.py --replay wokwi.txt --plot-out replay.png   # headless, saves PNG
    python wind_tunnel_logger.py --replay wokwi.txt --plot --replay-speed 1 # watch it in real time
Type 'quit' (or press Ctrl+C, or close the plot window) to stop cleanly.

Options (see also --help)
    --port COM5         serial port (live mode). Without --port and --replay you are asked.
    --baud 115200       serial speed (must match the firmware).
    --outdir DIR        folder for the saved CSV (default: <project>/data).
    --no-save           do not write a CSV file (live or replay).
    --echo all|info|none  console output: every line / info lines + a summary every 2 s of
                        ESP32 time (default) / nothing.
    --reset             reset the ESP32 when the port is opened (normally NOT wanted: a reset
                        lets the fan run at full speed until the firmware has started).
    --list              list serial ports and exit.
    --plot              show the live plot window (matplotlib).
    --plot-out PNG      save the final plot as a PNG. Without --plot this is headless
                        (matplotlib 'Agg', no window) and the program exits when done.
    --avg-s 2.5         length of the rolling (trailing) average drawn over the force trace.
                        2-3 s is a good compromise between noise and lag (lag ~ avg_s / 2).
    --window-s S        seconds of history kept in the plot (default 60 s live, the whole
                        file in --replay).
    --speed-cal FILE    rpm -> airspeed table (see "Speed calibration file" below). Adds the
                        airspeed to the plot and the console summary.
    --replay FILE       read FILE instead of a serial port (no port is opened, no commands sent).
    --replay-speed X    0 = as fast as possible (default), 1 = real time, 10 = 10x real time.

Live plot (shared time axis = ESP32 time in s; it keeps running if the ESP32 resets)
    1  Duty [%]               duty_cmd_pct, the duty actually applied to the fan
    2  Fan power [mW]         fan_mW from the INA219
    3  Airspeed [m/s]         v_dp_mps from the BMP280 pressure pair (measured, R3.2 firmware);
                              else from --speed-cal (rpm -> m/s); else fan rpm
    4  Vibration [g]          acc_rms_g from the MPU6050 (RMS over a 1 s window)
    5  Force (largest panel)  thin line = every sample, thick line = rolling mean (--avg-s)
         * while the load cell is not calibrated (force_N_or_NA = NA or status NO_CAL):
           raw HX711 counts MINUS THE FIRST VALID hx_raw SAMPLE of this session
           (~219000 counts per newton for the 1 kg cell; drag steps are ~300-800 counts)
         * as soon as the firmware sends a force in N (after 'cal <counts_per_N>') the panel
           switches to force [N]; samples taken before the calibration are not converted and
           no longer drawn (the panel title says how many) - they are still in the CSV.
    Missing values (NA) are simply gaps in the lines.

Speed calibration file (--speed-cal)
    CSV text, optional '#' comment lines, header 'rpm,v_mps', at least 2 data rows, e.g.
        # my Pitot calibration 2026-11-05
        rpm,v_mps
        0,0
        1232,2.49
        3000,6.27
    The airspeed is interpolated linearly between rows and CLAMPED outside the table (no
    extrapolation); rpm = 0 always gives v = 0. speed_cal_example.csv in this folder holds
    PREDICTED values from the design model - an example, NOT a measurement.

Force is printed with 6 decimals (e.g. 0.001415 N), the same as the firmware sends it.

Output file: data/raw_YYYYmmdd_HHMMSS.csv (replays: data/replay_YYYYmmdd_HHMMSS.csv)
    line 1  : '# ...' information about the session (port, or the replayed file)
    line 2  : pc_time_iso,pc_unix_s,<firmware CSV columns>
    data    : <PC time>,<PC unix seconds>,<the raw line exactly as received>
    others  : '#<PC time> <raw line>'  (info lines, command replies, boot messages)
    -> load with pandas: pd.read_csv(path, comment='#')
    In a replay the PC time is the time of the replay, not of the original capture.
    reduce_bracketed.py turns such a file into one result per fan-on step.

Requires: pyserial (pip install pyserial) for live mode; matplotlib for --plot / --plot-out.
"""

from __future__ import annotations

import argparse
import bisect
import datetime as dt
import math
import sys
import threading
import time
from collections import deque
from pathlib import Path

try:  # pyserial is only needed for real hardware; the parsing code works without it
    import serial
    from serial.tools import list_ports
except ImportError:  # pragma: no cover - reported to the user in main()
    serial = None
    list_ports = None

# Columns printed by the R3.1 firmware (and still the first 16 of the current one)
FIRMWARE_COLUMNS_R31 = [
    "millis", "duty_cmd_pct", "rpm", "tach_hz", "hx_raw", "force_N_or_NA", "p_Pa",
    "T_bmp_C", "T_ntc_C", "v_heat_mV", "fan_V", "fan_mA", "fan_mW", "rho", "acc_rms_g",
    "status_flags",
]
# Airspeed from the BMP280 pair, appended in R3.2 (so R3.1 lines are a prefix of R3.2 lines)
DP_COLUMNS = ["p_test_Pa", "dp_Pa", "v_dp_mps"]
# Columns printed by the firmware (must match CSV_HEADER in the .ino file)
FIRMWARE_COLUMNS = FIRMWARE_COLUMNS_R31 + DP_COLUMNS
DP_K = 0.37   # dp = DP_K * q_test - must match DP_K in the .ino file (as-built calibration 17 Nov 2026; 1-D design value 1.05)
PC_COLUMNS = ["pc_time_iso", "pc_unix_s"]
DEFAULT_BAUD = 115200
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_AVG_S = 2.5
DEFAULT_LIVE_WINDOW_S = 60.0

STATUS_BITS = {
    0x0001: "INTERLOCK", 0x0002: "OVERRIDE", 0x0004: "TARING", 0x0008: "HX_MISSING",
    0x0010: "NO_CAL", 0x0020: "BMP_MISSING", 0x0040: "INA_MISSING", 0x0080: "MPU_MISSING",
    0x0100: "LCD_MISSING", 0x0200: "NTC_FAULT", 0x0400: "TACH_FAULT", 0x0800: "NO_12V",
    0x1000: "TARE_PENDING", 0x2000: "BMP2_MISSING", 0x4000: "DP_NOZERO",
}
ST_NO_CAL = 0x0010

NAN = float("nan")


# --------------------------------------------------------------------------------------------
# Parsing (pure functions - tested in test_logger.py)
# --------------------------------------------------------------------------------------------
def classify_line(line: str) -> str:
    """Return 'empty', 'header', 'data', 'comment' or 'other' for one received line."""
    text = line.strip()
    if not text:
        return "empty"
    if text.startswith("#"):
        return "comment"
    fields = [f.strip() for f in text.split(",")]
    if fields in (FIRMWARE_COLUMNS, FIRMWARE_COLUMNS_R31):
        return "header"
    if fields and fields[0] == "millis":
        return "header"  # a header, but different from the one we expect
    if len(fields) >= 2 and fields[0].isdigit():
        return "data"
    return "other"  # boot ROM text, partial lines, noise


def _to_number(text: str, column: str):
    """Convert one CSV field. 'NA' or '' -> None. Raises ValueError for garbage."""
    if text in ("NA", "", "nan"):
        return None
    if column == "status_flags":
        return int(text, 16)
    if column in ("millis", "hx_raw"):
        return int(text)          # hx_raw = signed 24-bit HX711 count
    return float(text)            # force_N_or_NA arrives as '%.6f', e.g. 0.001415


def parse_data_line(line: str, columns=FIRMWARE_COLUMNS) -> dict | None:
    """Parse one firmware CSV line into a dict. Returns None if the line is not valid data.

    A line from the R3.1 firmware (16 fields, no airspeed pair) is also accepted when the
    current columns are expected; its p_test_Pa / dp_Pa / v_dp_mps are None."""
    if classify_line(line) != "data":
        return None
    fields = [f.strip() for f in line.strip().split(",")]
    missing = []
    if len(fields) != len(columns):
        if columns is FIRMWARE_COLUMNS and len(fields) == len(FIRMWARE_COLUMNS_R31):
            missing = DP_COLUMNS
        else:
            return None
    row = {}
    try:
        for name, text in zip(columns, fields):
            row[name] = _to_number(text, name)
    except ValueError:
        return None
    for name in missing:
        row[name] = None
    return row


def airspeed_from_dp(dp_pa, rho, k: float = DP_K):
    """v = sqrt(2 dp / (rho k)) [m/s]; 0 for dp <= 0; None if dp or rho is missing."""
    if not (_valid(dp_pa) and _valid(rho)) or rho <= 0:
        return None
    return math.sqrt(2.0 * dp_pa / (rho * k)) if dp_pa > 0 else 0.0


def decode_status(flags: int | None) -> list[str]:
    """Names of the status bits that are set, e.g. ['INTERLOCK', 'NO_CAL']."""
    if flags is None:
        return []
    return [name for bit, name in STATUS_BITS.items() if flags & bit]


def is_calibrated(row: dict) -> bool:
    """True if the row carries a force in N: force is not NA and the NO_CAL flag is clear."""
    flags = row.get("status_flags") or 0
    return row.get("force_N_or_NA") is not None and not (flags & ST_NO_CAL)


def make_output_path(data_dir: Path, now: dt.datetime | None = None, prefix: str = "raw") -> Path:
    now = now or dt.datetime.now()
    return Path(data_dir) / f"{prefix}_{now:%Y%m%d_%H%M%S}.csv"


def unique_path(path: Path) -> Path:
    """path, or path with _2, _3 ... appended if the file already exists (never overwrite)."""
    path = Path(path)
    n = 2
    candidate = path
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}_{n}{path.suffix}")
        n += 1
    return candidate


def _valid(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def fmt_force(value, unit: str = "N") -> str:
    """Force with 6 decimals ('0.001415'), counts with a sign ('+512'), 'NA' if missing."""
    if not _valid(value):
        return "NA"
    if unit == "N":
        return f"{value:.6f}"
    return f"{value:+.1f}" if value != round(value) else f"{value:+.0f}"


def rolling_mean(t, y, window_s: float) -> list[float]:
    """Trailing (causal) moving average.

    out[i] = mean of the valid y[j] with  t[i] - window_s < t[j] <= t[i]  (NaN/None skipped;
    NaN if the window holds no valid value). t must be non-decreasing. A trailing average is
    what a live display can show; it lags the signal by about window_s / 2.
    """
    t = list(t)
    y = list(y)
    out = []
    lo = 0
    for i, ti in enumerate(t):
        while t[lo] <= ti - window_s + 1e-9:     # 1e-9: immune to 0.1 s float rounding
            lo += 1
        vals = [v for v in y[lo:i + 1] if _valid(v)]
        out.append(sum(vals) / len(vals) if vals else NAN)
    return out


# --------------------------------------------------------------------------------------------
# rpm -> airspeed calibration (--speed-cal)
# --------------------------------------------------------------------------------------------
class SpeedCal:
    """Piecewise-linear rpm -> v [m/s] table. Clamped outside the table, v = 0 at rpm <= 0."""

    def __init__(self, points):
        pts = sorted((float(r), float(v)) for r, v in points)
        if len(pts) < 2:
            raise ValueError("speed calibration needs at least 2 rows")
        for (r1, _), (r2, _) in zip(pts, pts[1:]):
            if r2 == r1:
                raise ValueError(f"speed calibration has rpm {r1:g} twice")
        self.rpm = [p[0] for p in pts]
        self.v = [p[1] for p in pts]
        self.source = ""

    def __call__(self, rpm):
        if not _valid(rpm):
            return None
        if rpm <= 0:
            return 0.0
        if rpm <= self.rpm[0]:
            return self.v[0]
        if rpm >= self.rpm[-1]:
            return self.v[-1]
        i = bisect.bisect_right(self.rpm, rpm)
        r1, r2 = self.rpm[i - 1], self.rpm[i]
        v1, v2 = self.v[i - 1], self.v[i]
        return v1 + (v2 - v1) * (rpm - r1) / (r2 - r1)

    def __len__(self):
        return len(self.rpm)


def load_speed_cal(path) -> SpeedCal:
    """Read a speed calibration CSV ('#' comments allowed, header rpm,v_mps, >= 2 rows)."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header_seen = False
    points = []
    for lineno, raw in enumerate(lines, 1):
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        fields = [f.strip() for f in text.split(",")]
        if not header_seen:
            if [f.lower() for f in fields] != ["rpm", "v_mps"]:
                raise ValueError(f"{path.name} line {lineno}: header must be 'rpm,v_mps', got '{text}'")
            header_seen = True
            continue
        if len(fields) != 2:
            raise ValueError(f"{path.name} line {lineno}: expected 2 values 'rpm,v_mps', got '{text}'")
        try:
            rpm, v = float(fields[0]), float(fields[1])
        except ValueError:
            raise ValueError(f"{path.name} line {lineno}: not a number: '{text}'") from None
        if not (math.isfinite(rpm) and math.isfinite(v)) or rpm < 0 or v < 0:
            raise ValueError(f"{path.name} line {lineno}: rpm and v_mps must be >= 0: '{text}'")
        points.append((rpm, v))
    if not header_seen:
        raise ValueError(f"{path.name}: no 'rpm,v_mps' header found")
    if len(points) < 2:
        raise ValueError(f"{path.name}: needs at least 2 data rows, found {len(points)}")
    try:
        cal = SpeedCal(points)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from None
    cal.source = str(path)
    return cal


# --------------------------------------------------------------------------------------------
# Saving
# --------------------------------------------------------------------------------------------
class RawCsvWriter:
    """Writes every received line with a PC timestamp (see module docstring for the format).
    path=None (--no-save): nothing is written, the lines are only classified and counted."""

    def __init__(self, path: Path | None, info: str = ""):
        self.path = Path(path) if path is not None else None
        self._f = None
        self._lock = threading.Lock()
        self.data_rows = 0
        self.other_lines = 0
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = open(self.path, "w", newline="", encoding="utf-8")
        started = dt.datetime.now().isoformat(timespec="seconds")
        self._f.write(f"# ENR206 wind tunnel raw serial log, started {started} {info}".rstrip() + "\n")
        self._f.write(",".join(PC_COLUMNS + FIRMWARE_COLUMNS) + "\n")
        self._f.flush()

    def write_line(self, line: str, pc_time: dt.datetime | None = None) -> str:
        """Save one raw line; returns its classification."""
        pc_time = pc_time or dt.datetime.now()
        line = line.rstrip("\r\n")
        kind = classify_line(line)
        if kind == "empty":
            return kind
        iso = pc_time.isoformat(timespec="milliseconds")
        with self._lock:
            if kind == "data":
                if self._f is not None:
                    self._f.write(f"{iso},{pc_time.timestamp():.3f},{line}\n")
                self.data_rows += 1
            else:
                # comments, headers, boot messages: keep them, but as '#' lines
                if self._f is not None:
                    self._f.write(f"#{iso} {line}\n")
                self.other_lines += 1
        return kind

    def flush(self):
        with self._lock:
            if self._f is not None and not self._f.closed:
                self._f.flush()

    def close(self):
        with self._lock:
            if self._f is not None and not self._f.closed:
                self._f.flush()
                self._f.close()


# --------------------------------------------------------------------------------------------
# Live data buffer for the plot (thread-safe enough: deque.append is atomic)
# --------------------------------------------------------------------------------------------
class LiveBuffer:
    """Keeps the last `seconds` of data (None = everything) for the plot and the summaries.

    t        ESP32 time [s]; if millis jumps back (ESP32 reset) the time keeps running.
    force    force [N] where the row is calibrated, else NaN
    counts   hx_raw minus counts_zero (= the FIRST valid hx_raw sample), NaN if hx_raw is NA
    speed    airspeed [m/s] from the speed calibration (NaN without one)
    v_dp     airspeed [m/s] from the BMP280 pressure pair (v_dp_mps; NaN if NA / old firmware)
    has_dp   True once any row carried a v_dp_mps value -> the airspeed panel shows v_dp
    calibrated  True if the LATEST row carried a calibrated force -> the plot shows N
    """

    def __init__(self, seconds: float | None = DEFAULT_LIVE_WINDOW_S, rate_hz: float = 10.0,
                 speed_cal: SpeedCal | None = None):
        n = None if seconds is None else max(2, int(round(seconds * rate_hz)))
        self.speed_cal = speed_cal
        self.t = deque(maxlen=n)
        self.duty = deque(maxlen=n)
        self.rpm = deque(maxlen=n)
        self.fan_mw = deque(maxlen=n)
        self.acc = deque(maxlen=n)
        self.speed = deque(maxlen=n)
        self.v_dp = deque(maxlen=n)
        self.has_dp = False
        self.force = deque(maxlen=n)
        self.counts = deque(maxlen=n)
        self.t_ntc = deque(maxlen=n)
        self.t_bmp = deque(maxlen=n)
        self.p_bmp = deque(maxlen=n)      # BMP180 #1 static pressure [Pa]
        self.dp = deque(maxlen=n)         # pressure pair, zero-corrected [Pa]
        self.latest: dict | None = None
        self.calibrated = False
        self.counts_zero: int | None = None
        self.rows = 0
        self.resets = 0
        self._t_offset = 0.0
        self._last_ms: int | None = None

    @staticmethod
    def _nan(v):
        return NAN if v is None else v

    def add(self, row: dict):
        ms = row["millis"]
        if self._last_ms is not None and ms < self._last_ms:   # ESP32 restarted
            self._t_offset += (self._last_ms - ms) / 1000.0 + 0.1
            self.resets += 1
        self._last_ms = ms
        self.latest = row
        self.rows += 1
        self.t.append(ms / 1000.0 + self._t_offset)
        self.duty.append(self._nan(row["duty_cmd_pct"]))
        self.rpm.append(self._nan(row["rpm"]))
        self.fan_mw.append(self._nan(row["fan_mW"]))
        self.acc.append(self._nan(row["acc_rms_g"]))
        v = self.speed_cal(row["rpm"]) if self.speed_cal is not None else None
        self.speed.append(self._nan(v))
        vdp = row.get("v_dp_mps")
        self.v_dp.append(self._nan(vdp))
        if vdp is not None:
            self.has_dp = True
        self.calibrated = is_calibrated(row)
        self.force.append(row["force_N_or_NA"] if self.calibrated else NAN)
        hx = row["hx_raw"]
        if hx is not None and self.counts_zero is None:
            self.counts_zero = hx
        # a loose DT jumper lets a few corrupt 24-bit words through (+-1e5..1e6 counts); a real drag
        # is < 5000 counts, so anything over 200000 from the first sample is plotted as a gap (CSV keeps it)
        bad = hx is not None and abs(hx - self.counts_zero) > 200000
        self.counts.append(NAN if hx is None or bad else float(hx - self.counts_zero))
        self.t_ntc.append(self._nan(row["T_ntc_C"]))
        self.t_bmp.append(self._nan(row["T_bmp_C"]))
        self.p_bmp.append(self._nan(row.get("p_Pa")))
        self.dp.append(self._nan(row.get("dp_Pa")))

    def force_series(self, avg_s: float = DEFAULT_AVG_S) -> dict:
        """What the force panel shows: {'unit': 'N' or 'counts', 't', 'y', 'avg'}."""
        t = list(self.t)
        unit = "N" if self.calibrated else "counts"
        y = list(self.force) if unit == "N" else list(self.counts)
        n = min(len(t), len(y))          # the reader thread may append while we copy
        t, y = t[:n], y[:n]
        return {"unit": unit, "t": t, "y": y, "avg": rolling_mean(t, y, avg_s)}


# --------------------------------------------------------------------------------------------
# Serial session
# --------------------------------------------------------------------------------------------
class LoggerSession:
    """Owns the serial port, the reader thread and the file. Works with any object that has
    readline(), write() and close() - the tests and --replay use stand-ins instead of hardware."""

    def __init__(self, port, writer: RawCsvWriter, buffer: LiveBuffer | None = None,
                 echo: str = "info", out=sys.stdout):
        self.port = port
        self.writer = writer
        self.buffer = buffer or LiveBuffer()
        self.echo = echo            # 'all', 'info' (only '#' lines + 2 s summary) or 'none'
        self.out = out
        self.stop_event = threading.Event()
        self._reader: threading.Thread | None = None
        self._last_summary_t: float | None = None
        self._partial = b""
        self.error: Exception | None = None

    # ---- reading ----
    def handle_line(self, line: str):
        kind = self.writer.write_line(line)
        if kind == "data":
            row = parse_data_line(line)
            if row is not None:
                self.buffer.add(row)
                self._maybe_summary(row)
            if self.echo == "all":
                self._print(line)
        elif kind == "header":
            fields = [f.strip() for f in line.split(",")]
            if fields == FIRMWARE_COLUMNS_R31:
                self._print("NOTE: R3.1 firmware (no airspeed pair columns) - flash the current firmware "
                            "for v_dp; everything else is logged normally")
            elif fields != FIRMWARE_COLUMNS:
                self._print("WARNING: firmware header differs from the expected columns:\n  " + line)
            elif self.echo == "all":
                self._print(line)
        elif kind in ("comment", "other") and self.echo != "none":
            self._print(line)

    def summary_text(self, row: dict) -> str:
        def f(v, fmt):
            return "NA" if v is None else format(v, fmt)

        if is_calibrated(row):
            force = f"F {fmt_force(row['force_N_or_NA'])} N"
        else:
            force = f"F NA (hx {f(row['hx_raw'], 'd')} counts)"
        speed = ""
        if row.get("v_dp_mps") is not None:
            speed = f"v(dp) {f(row['v_dp_mps'], '.2f')} m/s ({f(row.get('dp_Pa'), '.1f')} Pa)  "
        elif self.buffer.speed_cal is not None:
            v = self.buffer.speed_cal(row["rpm"])
            speed = f"v {f(v, '.2f')} m/s  "
        flags = decode_status(row["status_flags"])
        return (
            f"[t={row['millis'] / 1000:7.1f}s] duty {f(row['duty_cmd_pct'], '.1f')}%  "
            f"rpm {f(row['rpm'], '.0f')}  {speed}{force}  "
            f"T_ntc {f(row['T_ntc_C'], '.2f')} C  p {f(row['p_Pa'], '.0f')} Pa  "
            f"fan {f(row['fan_mW'], '.0f')} mW  acc {f(row['acc_rms_g'], '.4f')} g  "
            f"{','.join(flags) or 'OK'}"
        )

    def _maybe_summary(self, row: dict):
        """One summary line per 2 s of ESP32 time (works for live data and fast replays)."""
        if self.echo != "info":
            return
        t = row["millis"] / 1000.0
        last = self._last_summary_t
        if last is not None and 0.0 <= t - last < 2.0:
            return
        self._last_summary_t = t
        self._print(self.summary_text(row))

    def final_force_text(self, avg_s: float = DEFAULT_AVG_S) -> str:
        fs = self.buffer.force_series(avg_s)
        if not fs["t"]:
            return "No valid data rows received."
        y = [v for v in fs["y"] if _valid(v)]
        last = y[-1] if y else None
        mean = fs["avg"][-1]
        if fs["unit"] == "N":
            return (f"Last force {fmt_force(last)} N, mean of the last {avg_s:g} s "
                    f"{fmt_force(mean)} N")
        return (f"Load cell not calibrated (NO_CAL): last HX711 counts relative to the first "
                f"sample {fmt_force(last, 'counts')}, {avg_s:g} s mean {fmt_force(mean, 'counts')}")

    def _print(self, text: str):
        try:
            print(text, file=self.out, flush=True)
        except Exception:
            pass

    def _read_loop(self):
        try:
            while not self.stop_event.is_set():
                raw = self.port.readline()
                if not raw:
                    continue
                if not raw.endswith(b"\n"):      # timeout in the middle of a line
                    self._partial += raw
                    continue
                raw, self._partial = self._partial + raw, b""
                self.handle_line(raw.decode("utf-8", errors="replace").rstrip("\r\n"))
        except Exception as exc:  # port unplugged etc.
            self.error = exc
            self._print(f"Serial error: {exc}")
        finally:
            self.stop_event.set()

    def start(self):
        self._reader = threading.Thread(target=self._read_loop, name="serial-reader", daemon=True)
        self._reader.start()

    # ---- commands ----
    def send_command(self, text: str):
        text = text.strip()
        if text:
            self.port.write((text + "\n").encode("ascii", errors="replace"))
            self.writer.write_line(f"# PC sent command: {text}")

    # ---- shutdown ----
    def stop(self):
        self.stop_event.set()
        if self._reader is not None:
            self._reader.join(timeout=2.0)
        try:
            self.port.close()
        except Exception:
            pass
        self.writer.close()


def command_input_loop(session: LoggerSession, input_fn=input):
    """Reads commands from the keyboard and sends them to the ESP32 (runs in its own thread)."""
    while not session.stop_event.is_set():
        try:
            text = input_fn()
        except (EOFError, KeyboardInterrupt):
            session.stop_event.set()
            break
        if text.strip().lower() in ("quit", "exit", "q"):
            session.stop_event.set()
            break
        try:
            session.send_command(text)
        except Exception as exc:
            print(f"Could not send command: {exc}")


# --------------------------------------------------------------------------------------------
# Replay: a text file that behaves like the serial port
# --------------------------------------------------------------------------------------------
class ReplayPort:
    """Stand-in for serial.Serial for --replay: readline() returns the lines of a text file.

    speed = 0 -> as fast as possible; speed = X > 0 -> wait (millis difference) / X between
    data rows. `eof` is set once the reader has asked for a line after the last one, i.e.
    after every line has been handled. write() only records (no commands are sent).
    """

    def __init__(self, path, speed: float = 0.0, sleep=time.sleep):
        self.path = Path(path)
        self._lines = self.path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        self._i = 0
        self.speed = speed
        self._sleep = sleep
        self._last_ms: int | None = None
        self.eof = threading.Event()
        self.written = b""

    def __len__(self):
        return len(self._lines)

    def readline(self) -> bytes:
        if self._i >= len(self._lines):
            self.eof.set()
            self._sleep(0.01)
            return b""
        line = self._lines[self._i].rstrip("\r\n")
        self._i += 1
        if self.speed > 0:
            row = parse_data_line(line)
            if row is not None:
                ms = row["millis"]
                if self._last_ms is not None and ms > self._last_ms:
                    self._sleep(min((ms - self._last_ms) / 1000.0 / self.speed, 5.0))
                self._last_ms = ms
        return (line + "\n").encode("utf-8")

    def write(self, data: bytes):
        self.written += data
        return len(data)

    def close(self):
        pass


# --------------------------------------------------------------------------------------------
# Plot (optional) - one object used for the live window and for the saved PNG
# --------------------------------------------------------------------------------------------
def import_pyplot(headless: bool):
    """Import matplotlib.pyplot; headless=True selects the 'Agg' backend (no window)."""
    import matplotlib
    if headless:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


INK = "#0b0b0b"
INK_2 = "#52514e"
C_DUTY = "#2a78d6"       # blue
C_POWER = "#eb6834"      # orange
C_SPEED = "#1baf7a"      # aqua
C_ACC = "#6250d6"        # violet
C_FORCE_RAW = "#86b6ef"  # light blue (every sample)
C_FORCE_AVG = "#1c5cab"  # dark blue (rolling mean)


class LivePlot:
    """Five panels on a shared time axis (see the module docstring)."""

    COUNTS_LABEL = "HX711 counts\n(minus 1st sample)"
    FORCE_LABEL = "Force [N]"

    def __init__(self, buffer: LiveBuffer, avg_s: float = DEFAULT_AVG_S,
                 title: str = "ENR206 wind tunnel", plt=None):
        if plt is None:
            import matplotlib.pyplot as plt
        self.plt = plt
        self.buf = buffer
        self.avg_s = avg_s
        self.title = title
        self._unit = None
        # As built (20 Nov 2026): no PWM wire (duty is always 0) and no INA219, so the panels are
        # fan rpm, air temperature, airspeed, BMP180 pressure pair and force. Vibration is in the headline.
        fig, axes = plt.subplots(5, 1, sharex=True, figsize=(9, 10.5),
                                 gridspec_kw={"height_ratios": [1, 1, 1, 1, 2.2]})
        self.fig, self.axes = fig, axes
        ax_rpm, ax_t, ax_v, ax_p, ax_f = axes
        (self.l_rpm,) = ax_rpm.plot([], [], color=C_DUTY, lw=2)
        ax_rpm.set_ylabel("Fan speed [rpm]\n(tach)")
        (self.l_tbmp,) = ax_t.plot([], [], color=C_SPEED, lw=2, label="BMP180 #1")
        (self.l_tntc,) = ax_t.plot([], [], color=C_POWER, lw=1.5, ls="--", label="NTC")
        ax_t.set_ylabel("Air temp. [°C]")
        ax_t.legend(loc="upper left", fontsize=8, frameon=False, ncol=2)
        (self.l_v,) = ax_v.plot([], [], color=C_SPEED, lw=2)
        self._v_source = None
        self._set_speed_source()
        (self.l_dp,) = ax_p.plot([], [], color=C_ACC, lw=1.5)
        ax_p.set_ylabel("Pressure pair dp [Pa]\n(BMP180 #1 − #2)")
        # kept for older callers / tests
        self.l_duty, self.l_pw, self.l_acc = self.l_rpm, self.l_tbmp, self.l_dp
        (self.l_raw,) = ax_f.plot([], [], color=C_FORCE_RAW, lw=1, label="every sample (10/s)")
        (self.l_avg,) = ax_f.plot([], [], color=C_FORCE_AVG, lw=2.5,
                                  label=f"{avg_s:g} s rolling mean")
        ax_f.legend(loc="upper left", fontsize=8, frameon=False)
        ax_f.set_xlabel("ESP32 time [s]")
        for ax in axes:
            ax.grid(True, alpha=0.3)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.tick_params(colors=INK_2, labelsize=8)
            ax.yaxis.label.set_color(INK)
            ax.yaxis.label.set_fontsize(9)
        self._set_force_mode("counts")
        self.suptitle = fig.suptitle(f"{title} - waiting for data", fontsize=10, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.97))

    V_PER_RPM = 0.00201   # m/s per rpm: two-reference-body airspeed (6.10 m/s at 3036 rpm), 17 Nov runs

    def _speed_source(self) -> str:
        """'cal' (--speed-cal table) or 'rpm' (V_PER_RPM x rpm). The BMP pressure pair reads a
        leaking box, so it is not used for the airspeed panel (its dp has its own panel)."""
        return "cal" if self.buf.speed_cal is not None else "rpm"

    def _set_speed_source(self):
        src = self._speed_source()
        if src == self._v_source:
            return
        self._v_source = src
        label = {"cal": "Airspeed [m/s]\n(--speed-cal)", "rpm": "Airspeed [m/s]\n(from fan rpm)"}[src]
        self.axes[2].set_ylabel(label)

    def _airspeed(self):
        if self._v_source == "cal":
            return list(self.buf.speed)
        return [r * self.V_PER_RPM if _valid(r) else NAN for r in list(self.buf.rpm)]

    def _set_force_mode(self, unit: str, n_hidden: int = 0):
        ax = self.axes[-1]
        if unit == "N":
            ax.set_ylabel(self.FORCE_LABEL)
            title = "Calibrated force from the firmware (force_N_or_NA, 6 decimals)"
            if n_hidden:
                # one axis cannot show N and counts: the uncalibrated part stays in the CSV
                title += f"; {n_hidden} earlier uncalibrated samples not shown (counts, see CSV)"
        else:
            ax.set_ylabel(self.COUNTS_LABEL)
            title = ("NO_CAL: raw HX711 counts minus the first valid sample "
                     "(force is NA until 'cal <counts_per_N>'; ~219000 counts/N)")
        if (unit, title) != self._unit:
            self._unit = (unit, title)
            ax.set_title(title, fontsize=9, color=INK_2, loc="left")
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)

    def update(self):
        buf = self.buf
        t = list(buf.t)
        if not t:
            return
        n = len(t)

        def series(d):
            s = list(d)[:n]
            return t[:len(s)], s

        self.l_rpm.set_data(*series(buf.rpm))
        self.l_tbmp.set_data(*series(buf.t_bmp))
        self.l_tntc.set_data(*series(buf.t_ntc))
        self._set_speed_source()
        self.l_v.set_data(*series(self._airspeed()))
        self.l_dp.set_data(*series(buf.dp))
        fs = buf.force_series(self.avg_s)
        n_hidden = 0
        if fs["unit"] == "N":
            n_hidden = sum(1 for f, c in zip(list(buf.force), list(buf.counts))
                           if not _valid(f) and _valid(c))
        self._set_force_mode(fs["unit"], n_hidden)
        self.l_raw.set_data(fs["t"], fs["y"])
        self.l_avg.set_data(fs["t"], fs["avg"])
        for ax in self.axes:
            ax.relim()
            ax.autoscale_view()
        self.suptitle.set_text(self._headline(fs))

    def _headline(self, fs) -> str:
        row = self.buf.latest or {}
        parts = [self.title]
        rpm = row.get("rpm")
        if rpm is not None:
            v = self.buf.speed_cal(rpm) if self.buf.speed_cal is not None else rpm * self.V_PER_RPM
            parts.append(f"{rpm:.0f} rpm")
            if v is not None:
                parts.append(f"v {v:.2f} m/s")
        if row.get("T_bmp_C") is not None:
            parts.append(f"T {row['T_bmp_C']:.1f} C")
        if row.get("p_Pa") is not None:
            parts.append(f"p {row['p_Pa'] / 100:.1f} hPa")
        acc = row.get("acc_rms_g")
        parts.append("vib " + (f"{acc * 1000:.1f} mg" if acc is not None else "NA"))
        y = [v for v in fs["y"] if _valid(v)]
        last = y[-1] if y else None
        if fs["unit"] == "N":
            parts.append(f"F {fmt_force(last)} N ({self.avg_s:g} s mean {fmt_force(fs['avg'][-1])} N)")
        else:
            parts.append(f"counts {fmt_force(last, 'counts')} "
                         f"({self.avg_s:g} s mean {fmt_force(fs['avg'][-1], 'counts')})")
        return "  |  ".join(parts)

    def save(self, path):
        self.update()
        path = Path(path)
        if path.parent and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(path, dpi=110)
        return path

    def close(self):
        self.plt.close(self.fig)


def run_live_plot(session: LoggerSession, live_plot: LivePlot, refresh_s: float = 0.5):
    """Refresh the plot window until it is closed or the session stops."""
    plt = live_plot.plt
    plt.ion()
    try:
        live_plot.fig.canvas.manager.set_window_title(live_plot.title)
    except Exception:
        pass
    closed = threading.Event()
    live_plot.fig.canvas.mpl_connect("close_event", lambda _evt: closed.set())
    live_plot.fig.show()
    while not session.stop_event.is_set() and not closed.is_set():
        live_plot.update()
        plt.pause(refresh_s)
    session.stop_event.set()


# --------------------------------------------------------------------------------------------
# Port selection and main
# --------------------------------------------------------------------------------------------
def list_serial_ports():
    return sorted(list_ports.comports(), key=lambda p: p.device) if list_ports else []


def choose_port(requested: str | None) -> str:
    if requested:
        return requested
    ports = list_serial_ports()
    if not ports:
        raise SystemExit("No serial ports found. Plug in the ESP32 (USB) and check the driver (CP210x / CH340).")
    if len(ports) == 1:
        print(f"Using the only serial port: {ports[0].device} ({ports[0].description})")
        return ports[0].device
    print("Serial ports:")
    for i, p in enumerate(ports, 1):
        print(f"  {i}: {p.device}  {p.description}")
    while True:
        choice = input("Choose port number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(ports):
            return ports[int(choice) - 1].device
        print("Please type one of the numbers above.")


def open_port(name: str, baud: int, reset: bool):
    ser = serial.Serial()
    ser.port = name
    ser.baudrate = baud
    ser.timeout = 0.2
    # Keep DTR/RTS released so opening the port does NOT reset the ESP32. A reset briefly
    # leaves GPIO25 undriven and the fan runs at full speed until the firmware starts.
    ser.dtr = reset
    ser.rts = reset
    ser.open()
    if reset:
        ser.dtr = False
        ser.rts = False
    return ser


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="ENR206 wind tunnel USB logger: saves the ESP32 CSV stream, shows a live "
                    "plot, or replays a saved serial text through the same code.",
        epilog="Examples:  --port COM5 --plot   |   --replay wokwi.txt --plot-out replay.png   |   "
               "--port COM5 --plot --speed-cal speed_cal_example.csv  (the example table is a "
               "PREDICTION, not a measurement)")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--port", help="serial port, e.g. COM5 or /dev/ttyUSB0 (asked if omitted)")
    src.add_argument("--replay", type=Path, metavar="FILE",
                     help="replay a captured serial text (info '#' lines + CSV lines, e.g. copied "
                          "from the Wokwi serial monitor) instead of opening a port")
    ap.add_argument("--baud", type=int, default=DEFAULT_BAUD, help="serial speed (default 115200)")
    ap.add_argument("--outdir", type=Path, default=DEFAULT_DATA_DIR,
                    help="folder for raw_*.csv / replay_*.csv (default: <project>/data)")
    ap.add_argument("--no-save", action="store_true", help="do not write a CSV file")
    ap.add_argument("--plot", action="store_true", help="show the live plot window (matplotlib)")
    ap.add_argument("--plot-out", type=Path, metavar="PNG",
                    help="save the final plot as PNG; without --plot it runs headless (no window)")
    ap.add_argument("--avg-s", type=float, default=DEFAULT_AVG_S, metavar="S",
                    help="rolling-average window drawn over the force trace (default 2.5 s; "
                         "2-3 s recommended)")
    ap.add_argument("--window-s", type=float, metavar="S",
                    help="seconds of history in the plot (default 60 live, whole file in --replay)")
    ap.add_argument("--speed-cal", type=Path, metavar="FILE",
                    help="rpm -> airspeed table: CSV with header 'rpm,v_mps', >= 2 rows, "
                         "'#' comments allowed; linear interpolation, clamped outside the table, "
                         "v = 0 at rpm = 0")
    ap.add_argument("--replay-speed", type=float, default=0.0, metavar="X",
                    help="replay pace: 0 = as fast as possible (default), 1 = real time, 10 = 10x")
    ap.add_argument("--echo", choices=["all", "info", "none"], default="info",
                    help="console output: every line, info lines + a summary every 2 s (default), "
                         "or nothing")
    ap.add_argument("--reset", action="store_true",
                    help="reset the ESP32 when opening the port (normally not wanted)")
    ap.add_argument("--list", action="store_true", help="list serial ports and exit")
    return ap


def main(argv=None) -> int:
    ap = build_arg_parser()
    args = ap.parse_args(argv)
    if args.avg_s <= 0:
        ap.error("--avg-s must be > 0")
    if args.replay_speed < 0:
        ap.error("--replay-speed must be >= 0")
    if args.window_s is not None and args.window_s <= 0:
        ap.error("--window-s must be > 0")

    if args.list:
        if serial is None:
            print("pyserial is not installed: python -m pip install pyserial")
            return 1
        for p in list_serial_ports():
            print(f"{p.device}\t{p.description}")
        return 0

    speed_cal = None
    if args.speed_cal is not None:
        try:
            speed_cal = load_speed_cal(args.speed_cal)
        except (OSError, ValueError) as exc:
            print(f"Could not read the speed calibration: {exc}")
            return 1
        print(f"Speed calibration {args.speed_cal}: {len(speed_cal)} points, "
              f"{speed_cal.rpm[0]:g}-{speed_cal.rpm[-1]:g} rpm -> "
              f"{speed_cal.v[0]:g}-{speed_cal.v[-1]:g} m/s (clamped outside)")

    plt = None
    if args.plot or args.plot_out is not None:
        try:
            plt = import_pyplot(headless=not args.plot)
        except ImportError:
            print("matplotlib is not installed: python -m pip install matplotlib")
            return 1

    window = args.window_s
    if window is None:
        window = None if args.replay is not None else DEFAULT_LIVE_WINDOW_S
    buffer = LiveBuffer(seconds=window, speed_cal=speed_cal)

    if args.replay is not None:
        try:
            port = ReplayPort(args.replay, speed=args.replay_speed)
        except OSError as exc:
            print(f"Could not read {args.replay}: {exc}")
            return 1
        source, prefix, title = f"replay of {args.replay}", "replay", f"ENR206 replay {args.replay.name}"
    else:
        if serial is None:
            print("pyserial is not installed: python -m pip install pyserial")
            return 1
        port_name = choose_port(args.port)
        try:
            port = open_port(port_name, args.baud, args.reset)
        except serial.SerialException as exc:
            print(f"Could not open {port_name}: {exc}")
            return 1
        source, prefix, title = f"port {port_name} {args.baud} baud", "raw", "ENR206 wind tunnel - live"

    path = None if args.no_save else unique_path(make_output_path(args.outdir, prefix=prefix))
    writer = RawCsvWriter(path, info=source)
    session = LoggerSession(port, writer, buffer, echo=args.echo)
    session.start()
    target = path if path is not None else "(not saved: --no-save)"
    if args.replay is not None:
        print(f"Replaying {args.replay} ({len(port)} lines) -> {target}")
        if args.plot:
            print("Close the plot window to stop.")
    else:
        print(f"Logging {port_name} -> {target}")
        print("Type commands for the ESP32 (help, tare, cal <counts_per_N>, duty <pct>, auto, i2cscan).")
        print("Type 'quit' or press Ctrl+C to stop.")
        session.send_command("header")   # record the firmware header in the file
        threading.Thread(target=command_input_loop, args=(session,), name="keyboard", daemon=True).start()

    live_plot = None
    try:
        if args.plot:
            live_plot = LivePlot(buffer, avg_s=args.avg_s, title=title, plt=plt)
            run_live_plot(session, live_plot)
        elif args.replay is not None:
            while not port.eof.wait(0.2) and not session.stop_event.is_set():
                pass
        else:
            while not session.stop_event.wait(0.2):
                pass
    except KeyboardInterrupt:
        pass
    finally:
        session.stop()
        saved = f"saved to {path}" if path is not None else "counted (not saved: --no-save)"
        print(f"\nStopped. {writer.data_rows} data rows and {writer.other_lines} other lines {saved}")
        print(session.final_force_text(args.avg_s))

    if args.plot_out is not None:
        if live_plot is None:
            live_plot = LivePlot(buffer, avg_s=args.avg_s, title=title, plt=plt)
        out = live_plot.save(args.plot_out)
        print(f"Plot saved to {out}")
    if live_plot is not None:
        live_plot.close()
    return 0 if session.error is None else 2


if __name__ == "__main__":
    sys.exit(main())
