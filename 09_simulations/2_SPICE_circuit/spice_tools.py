"""Small helpers for the ENR206 ngspice decks: run ngspice, read raw files, read RESULT lines.

Only numpy is required. Raw files may be binary or ASCII and may hold several plots
(ngspice 'write' with 'set appendwrite').
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# Everything is relative to this file, so the folder can be copied anywhere (e.g. the hand-over
# package 06_Simulations/2_SPICE_circuit/) and still run.
HERE = Path(__file__).resolve().parent
DECKS = HERE / "decks"
OUT = HERE / "out"
PLOTS = HERE / "plots"
LTSPICE_DECKS = HERE / "ltspice"                 # the two original LTspice decks (unchanged)
LTSPICE_REF = LTSPICE_DECKS / "reference"         # LTspice 26.1.1 results saved in the 30 Oct hand-off

# ------------------------------------------------------------------ tool discovery
# Order for each tool: command-line option -> environment variable -> known locations -> PATH.
NGSPICE_ENV = "NGSPICE_CON"
LTSPICE_ENV = "LTSPICE_EXE"


def _known_ngspice() -> list[Path]:
    home = Path.home()
    c = [home / "Downloads" / "ENR206_tools" / "ngspice47" / "Spice64" / "bin" / "ngspice_con.exe",
         HERE / "tools" / "ngspice" / "Spice64" / "bin" / "ngspice_con.exe",
         HERE.parent / "tools" / "ngspice" / "Spice64" / "bin" / "ngspice_con.exe",
         Path(r"C:\Spice64\bin\ngspice_con.exe"),
         Path(r"C:\Program Files\Spice64\bin\ngspice_con.exe"),
         Path(r"C:\Program Files\ngspice\bin\ngspice_con.exe"),
         Path("/usr/bin/ngspice"), Path("/usr/local/bin/ngspice"), Path("/opt/homebrew/bin/ngspice")]
    return c


def _known_ltspice() -> list[Path]:
    home = Path.home()
    lad = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
    return [lad / "Programs" / "ADI" / "LTspice" / "LTspice.exe",
            Path(r"C:\Program Files\ADI\LTspice\LTspice.exe"),
            Path(r"C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe")]


def _resolve(cli: str | Path | None, env: str, known: list[Path], path_names: list[str]) -> tuple[Path | None, list[str]]:
    tried = []
    if cli:
        p = Path(cli).expanduser()
        tried.append(f"--option: {p}")
        return (p if p.is_file() else None), tried
    if os.environ.get(env):
        p = Path(os.environ[env]).expanduser()
        tried.append(f"${env}: {p}")
        if p.is_file():
            return p, tried
    for p in known:
        tried.append(str(p))
        if p.is_file():
            return p, tried
    for n in path_names:
        w = shutil.which(n)
        tried.append(f"PATH: {n}")
        if w:
            return Path(w), tried
    return None, tried


def find_ngspice(cli: str | Path | None = None) -> Path:
    """ngspice console executable: --ngspice PATH, then $NGSPICE_CON, then known locations, then PATH.
    Raises FileNotFoundError with every location tried."""
    p, tried = _resolve(cli, NGSPICE_ENV, _known_ngspice(), ["ngspice_con", "ngspice"])
    if p is None:
        raise FileNotFoundError(
            "ngspice not found. Tried:\n  " + "\n  ".join(tried) +
            f"\nInstall ngspice (https://ngspice.sourceforge.io, Windows: ngspice-47_64.7z, use Spice64\\bin\\ngspice_con.exe)"
            f" and pass --ngspice PATH or set the environment variable {NGSPICE_ENV}=PATH."
            "\nOr run 'python run_all.py --no-sim' to re-process existing out/*.raw files.")
    return p


def find_ltspice(cli: str | Path | None = None) -> tuple[Path | None, list[str]]:
    """LTspice executable (optional): --ltspice PATH, then $LTSPICE_EXE, then known locations.
    Returns (path or None, locations tried)."""
    return _resolve(cli, LTSPICE_ENV, _known_ltspice(), ["LTspice", "ltspice"])


@dataclass
class Plot:
    title: str
    name: str
    flags: str
    names: list[str]
    data: dict[str, np.ndarray] = field(default_factory=dict)

    def __getitem__(self, key: str) -> np.ndarray:
        return self.data[key.lower()]

    @property
    def scale(self) -> np.ndarray:
        return self.data[self.names[0]]


def read_raw(path: str | Path) -> list[Plot]:
    """Read every plot in an ngspice raw file (binary or ASCII, real or complex)."""
    buf = Path(path).read_bytes()
    plots: list[Plot] = []
    pos = 0
    n = len(buf)
    while pos < n:
        header: dict[str, str] = {}
        names: list[str] = []
        # header lines
        while True:
            end = buf.index(b"\n", pos)
            line = buf[pos:end].decode("latin-1").rstrip("\r")
            pos = end + 1
            if line.startswith("Variables:"):
                nvar = int(header["No. Variables"])
                for _ in range(nvar):
                    end = buf.index(b"\n", pos)
                    parts = buf[pos:end].decode("latin-1").split()
                    pos = end + 1
                    names.append(parts[1].lower())
                continue
            if line.startswith("Binary:") or line.startswith("Values:"):
                mode = line[:-1]
                break
            if ":" in line:
                k, v = line.split(":", 1)
                header[k.strip()] = v.strip()
        nvar = int(header["No. Variables"])
        npts = int(header["No. Points"])
        cplx = "complex" in header.get("Flags", "")
        if mode == "Binary":
            width = 2 if cplx else 1
            count = npts * nvar * width
            arr = np.frombuffer(buf, dtype="<f8", count=count, offset=pos)
            pos += count * 8
            arr = arr.reshape(npts, nvar * width)
            if cplx:
                arr = arr[:, 0::2] + 1j * arr[:, 1::2]
        else:  # ASCII
            vals = np.zeros((npts, nvar), dtype=complex if cplx else float)
            for p in range(npts):
                for v in range(nvar):
                    end = buf.index(b"\n", pos)
                    tok = buf[pos:end].decode("latin-1").split()[-1]
                    pos = end + 1
                    if cplx:
                        re_, im_ = tok.split(",")
                        vals[p, v] = complex(float(re_), float(im_))
                    else:
                        vals[p, v] = float(tok)
            arr = vals
            # skip blank line(s) between plots
        while pos < n and buf[pos:pos + 1] in (b"\n", b"\r"):
            pos += 1
        plot = Plot(header.get("Title", ""), header.get("Plotname", ""), header.get("Flags", ""), names)
        for i, nm in enumerate(names):
            col = arr[:, i]
            if cplx and i == 0:
                col = col.real
            plot.data[nm] = np.array(col)
        plots.append(plot)
    return plots


RESULT_RE = re.compile(r"^RESULT\s+(\S+)\s+(\S+)\s*$")


def read_results(log_path: str | Path) -> dict[str, float]:
    """Collect 'RESULT key value' lines written by the decks' .control blocks."""
    out: dict[str, float] = {}
    for line in Path(log_path).read_text(encoding="latin-1").splitlines():
        m = RESULT_RE.match(line.strip())
        if m:
            try:
                out[m.group(1)] = float(m.group(2))
            except ValueError:
                pass
    return out


def run_deck(ngspice: Path, deck: Path, log_name: str, cwd: Path = OUT) -> subprocess.CompletedProcess:
    """Run one deck in batch mode with cwd = out/ (decks include ../models/... relative paths)."""
    cwd.mkdir(parents=True, exist_ok=True)
    rel_deck = Path("..") / deck.relative_to(HERE)
    return subprocess.run([str(ngspice), "-b", str(rel_deck), "-o", log_name],
                          cwd=cwd, capture_output=True, text=True, timeout=1800)


def run_ltspice(ltspice: Path, deck: Path, workdir: Path) -> subprocess.CompletedProcess:
    """Copy an LTspice deck into workdir and run it in batch mode with ASCII raw output
    (LTspice -ascii -b deck.cir -> deck.raw, deck.log in workdir)."""
    workdir.mkdir(parents=True, exist_ok=True)
    dst = workdir / deck.name
    shutil.copyfile(deck, dst)
    for ext in (".raw", ".log", ".op.raw", ".db"):
        f = workdir / (deck.stem + ext)
        if f.exists():
            f.unlink()
    return subprocess.run([str(ltspice), "-ascii", "-b", dst.name], cwd=workdir,
                          capture_output=True, text=True, timeout=600)


def read_text_any(path: Path) -> str:
    """LTspice logs may be UTF-16LE (newer versions) or 8-bit."""
    b = Path(path).read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff") or (len(b) > 1 and b[1:2] == b"\x00"):
        return b.decode("utf-16-le", errors="replace").lstrip("﻿")
    return b.decode("latin-1")


def ngspice_version(ngspice: Path) -> str:
    p = subprocess.run([str(ngspice), "-v"], capture_output=True, text=True, timeout=60)
    for line in (p.stdout + p.stderr).splitlines():
        if "ngspice-" in line:
            return line.strip("* ").strip()
    return "unknown"


# ---------------------------------------------------------------- waveform helpers
def crossings(t: np.ndarray, y: np.ndarray, level: float, direction: str = "rise") -> np.ndarray:
    """Linear-interpolated times where y crosses level (direction 'rise' or 'fall')."""
    s = y - level
    if direction == "rise":
        idx = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    else:
        idx = np.where((s[:-1] > 0) & (s[1:] <= 0))[0]
    t0, t1, s0, s1 = t[idx], t[idx + 1], s[idx], s[idx + 1]
    return t0 + (t1 - t0) * (-s0) / (s1 - s0)


def first_after(times: np.ndarray, t0: float) -> float:
    later = times[times >= t0]
    return float(later[0]) if later.size else float("nan")
