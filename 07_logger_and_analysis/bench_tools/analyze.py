"""Analyse bring-up 'log' files: python analyze.py <log file> [<log file> ...]
Per file: trend, 10 s block means, detrended noise of hx_raw, and means of the other columns."""
import math
import statistics as st
import sys


def load(path):
    hdr, rows = None, []
    for l in open(path, encoding="utf-8", errors="replace"):
        l = l.strip()
        if l.startswith("LOGHDR,"):
            hdr = l.split(",")[1:]
        elif l.startswith("LOG,"):
            p = l.split(",")[1:]
            try:
                rows.append([float(x) for x in p])
            except ValueError:
                pass
    return hdr, rows


def col(hdr, rows, name):
    i = hdr.index(name)
    return [r[0] / 1000 for r in rows if not math.isnan(r[i])], [r[i] for r in rows if not math.isnan(r[i])]


def fit(t, y):
    tm, ym = st.fmean(t), st.fmean(y)
    sxx = sum((a - tm) ** 2 for a in t)
    b = sum((a - tm) * (c - ym) for a, c in zip(t, y)) / sxx if sxx else 0
    return ym - b * tm, b


def describe(path):
    hdr, rows = load(path)
    print("== %s  (%d rows, %.0f s)" % (path, len(rows), rows[-1][0] / 1000 if rows else 0))
    t, hx = col(hdr, rows, "hx_raw")
    # the HX711 updates at ~11 Hz; the 10 Hz rows repeat values, so use the distinct consecutive values
    u = [hx[0]] + [b for a, b in zip(hx, hx[1:]) if b != a]
    a, b = fit(t, hx)
    res = [y - (a + b * x) for x, y in zip(t, hx)]
    blocks = [st.fmean(hx[i:i + 100]) for i in range(0, len(hx) - 99, 100)]
    step = [y - x for x, y in zip(u, u[1:])]
    print("  hx_raw mean %.0f  sd %.1f  trend %.1f counts/min  detrended sd %.1f  sample-to-sample sd/sqrt2 %.1f"
          % (st.fmean(hx), st.stdev(hx), b * 60, st.stdev(res), st.stdev(step) / math.sqrt(2)))
    print("  hx 10 s block means:", " ".join("%.0f" % v for v in blocks))
    for name in ("p1_Pa", "p2_Pa", "dp_Pa", "t1_C", "t2_C", "t_ntc_C", "rpm", "acc_rms_mg"):
        tt, y = col(hdr, rows, name)
        if len(y) > 1:
            bl = [st.fmean(y[i:i + 10]) for i in range(0, len(y) - 9, 10)]
            print("  %-10s mean %10.2f  sd %7.2f  1 s-block sd %6.2f  first10s %10.2f  last10s %10.2f"
                  % (name, st.fmean(y), st.stdev(y), st.stdev(bl) if len(bl) > 1 else 0, st.fmean(y[:100]), st.fmean(y[-100:])))


if __name__ == "__main__":
    for p in sys.argv[1:]:
        describe(p)
