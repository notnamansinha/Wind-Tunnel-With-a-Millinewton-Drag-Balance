def steps(rows, before=20.0, settle=15.0, after=20.0, on_min=1000.0, min_n=80):
    """Force step at every fan switch (on->off and off->on).

    The 'before' window is the last `before` s of the old state (the final 1 s skipped);
    the 'after' window starts `settle` s into the new state and lasts `after` s.
    Zero drift between switches cancels because every step uses data <= 55 s apart.
    Returns a list of dicts (t, kind, F_mN, rpm, dp_Pa)."""
    segs = [s for s in segments(rows, on_min) if s["state"] != "trans"]
    merged = []
    for s in segs:          # an off run broken only by a plug-in bounce is one off run
        if merged and merged[-1]["state"] == s["state"]:
            merged[-1]["rows"] += s["rows"]
            merged[-1]["t1"] = s["t1"]
        else:
            merged.append(dict(s, rows=list(s["rows"])))
    segs = merged
    out = []
    for a, b in zip(segs, segs[1:]):
        if a["state"] == b["state"]:
            continue
        ta = (a["t1"] - 1.0 - before, a["t1"] - 1.0)
        tb = (b["t0"] + settle, b["t0"] + settle + after)
        if ta[0] < a["t0"] or tb[1] > b["t1"]:
            continue
        ma, _, na = window_mean(a["rows"], *ta)
        mb, _, nb = window_mean(b["rows"], *tb)
        if na < min_n or nb < min_n:
            continue
        on, off = (a, b) if a["state"] == "on" else (b, a)
        won, woff = (ta, tb) if a["state"] == "on" else (tb, ta)
        m_on = window_mean(on["rows"], *won)[0]
        m_off = window_mean(off["rows"], *woff)[0]
        rpm = st.median([r["rpm"] for r in on["rows"] if won[0] <= r["t"] <= won[1]])
        dp_on = st.fmean([r["p1"] - r["p2"] for r in on["rows"] if won[0] <= r["t"] <= won[1]])
        dp_off = st.fmean([r["p1"] - r["p2"] for r in off["rows"] if woff[0] <= r["t"] <= woff[1]])
        out.append({"t": b["t0"], "kind": "%s->%s" % (a["state"], b["state"]),
                    "F_mN": (m_on - m_off) / K_COUNTS_PER_N * 1000.0, "rpm": rpm, "dp_Pa": dp_on - dp_off})
    return out


