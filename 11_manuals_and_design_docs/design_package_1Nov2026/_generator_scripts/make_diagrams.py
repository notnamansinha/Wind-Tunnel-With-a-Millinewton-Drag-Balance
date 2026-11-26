"""Diagrams for the ENR206 professor submission (all numbers from tunnel_spec.json / paper_design)."""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch, FancyBboxPatch, Circle

ROOT = r"<home>\Desktop\ENR206_Wind_Tunnel_R3_FINAL"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

for f in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"):
    fm.fontManager.addfont(os.path.join(r"C:\Windows\Fonts", f))
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9, "axes.unicode_minus": False})

spec = json.load(open(os.path.join(ROOT, "99_Source_Files", "design", "tunnel_spec.json")))
S = spec["summary"]
st, sz = S["stations"], S["sizes"]
ZC, T = sz["ZC"], sz["T"]
A, H, B = sz["A"], sz["H"], sz["B"]

INK = "#1f2933"
MUTED = "#52606d"
C_SET = "#dbeafe"
C_CON = "#e0e7ff"
C_TS = "#dcfce7"
C_DIF = "#fef3c7"
C_FAN = "#e5e7eb"
ACC = "#1d4ed8"
RED = "#b91c1c"


def dim_h(ax, x0, x1, y, text, color=ACC, fs=8, off=3):
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + off, text, ha="center", va="bottom", fontsize=fs, color=color)


def dim_v(ax, x, y0, y1, text, color=ACC, fs=8, side="left"):
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(x + (-3 if side == "left" else 3), (y0 + y1) / 2, text, ha="right" if side == "left" else "left",
            va="center", fontsize=fs, color=color, rotation=90)


def half(x):
    """Inner half-height of the duct at station x."""
    if x <= st["con_w0"]:
        return H / 2
    if x <= st["con_w1"]:
        return H / 2 - (H / 2 - A / 2) * (x - st["con_w0"]) / (st["con_w1"] - st["con_w0"])
    if x <= st["dif_w0"]:
        return A / 2
    if x <= st["dif_w1"]:
        return A / 2 + (B / 2 - A / 2) * (x - st["dif_w0"]) / (st["dif_w1"] - st["dif_w0"])
    return B / 2


# ---------------------------------------------------------------- 1. air path, side view to scale
def airpath():
    fig, ax = plt.subplots(figsize=(11.0, 4.4), dpi=220)
    xs = [0, st["con_w0"], st["con_w1"], st["dif_w0"], st["dif_w1"], st["J4"]]
    # section fills
    fills = [(0, st["J1"], C_SET), (st["J1"], st["J2"], C_CON), (st["J2"], st["J3"], C_TS),
             (st["J3"], st["J4"], C_DIF)]
    import numpy as np
    for x0, x1, c in fills:
        xx = np.linspace(x0, x1, 60)
        top = [ZC + half(x) for x in xx]
        bot = [ZC - half(x) for x in xx]
        ax.fill_between(xx, bot, top, color=c, lw=0)
    # walls
    xx = np.linspace(0, st["J4"], 400)
    ax.plot(xx, [ZC + half(x) for x in xx], color=INK, lw=1.4)
    ax.plot(xx, [ZC - half(x) for x in xx], color=INK, lw=1.4)
    # flanges (joint planes)
    for x, hh in [(0, H), (st["J1"], H), (st["J2"], A), (st["J3"], A), (st["J4"], B)]:
        ax.add_patch(Rectangle((x - T / 2, ZC - hh / 2 - 15), T, hh + 30, color="#94a3b8", lw=0))
    # straws (honeycomb) X 3..41
    hc0, hc1 = 3.0, 3.0 + sz["L_HC"]
    ax.add_patch(Rectangle((hc0, ZC - H / 2 + 1), hc1 - hc0, H - 2, facecolor="#fde68a", edgecolor="#a16207",
                           hatch="||||", lw=0.6))
    # screens
    for x in (1.0, st["J1"]):
        ax.plot([x, x], [ZC - H / 2, ZC + H / 2], color="#7c3aed", lw=1.6, ls=(0, (2, 1.2)))
    # model + sting
    xm = st["model"]
    ax.add_patch(Rectangle((xm - 6, ZC - 6), 12, 12, facecolor="#334155", edgecolor=INK))
    ax.plot([xm, xm], [S["cell"]["sting"][0], ZC - 6], color=INK, lw=1.4)
    # balance box (under the floor)
    bx0, bx1 = S["balance_box"]["x"]
    bz0, bz1 = S["balance_box"]["z"]
    ax.add_patch(Rectangle((bx0, bz0), bx1 - bx0, bz1 - bz0, facecolor="#fee2e2", edgecolor=RED, lw=0.9, ls="--"))
    ax.add_patch(Rectangle((xm - 6.35, S["cell"]["z_axis"] - 6.35), 12.7, 12.7, facecolor="#fca5a5", edgecolor=RED))
    ax.text((bx0 + bx1) / 2, bz0 + 6, "sealed\nbalance box\n(1 kg load cell\n+ HX711 + BMP280 #2)",
            ha="center", va="bottom", fontsize=6.5, color=RED)
    # fan
    ax.add_patch(Rectangle((st["fan_in"], ZC - 60), 25, 120, facecolor="#374151", edgecolor=INK))
    ax.add_patch(Rectangle((st["fan_in"] + 8, ZC - 21), 9, 42, facecolor="#9ca3af", edgecolor=INK, lw=0.5))
    # base + saddles + feet
    ax.add_patch(Rectangle((-20, 0), 690, 3, facecolor="#cbd5e1", edgecolor=INK, lw=0.6))
    for k, v in S["saddles"].items():
        for x in v["x"]:
            ax.add_patch(Rectangle((x - 1.5, 3), 3, ZC - half(x) - 3 - 2, facecolor="#cbd5e1", edgecolor=MUTED, lw=0.5))
    for x in (38, 284.66, 319.66, 354.66, 478.5, 579.9):
        ax.add_patch(Rectangle((x - 7.5, -6), 15, 6, facecolor="#111827", lw=0))
    # BMP280 #1 pod (outside +Y wall, at X 57) - shown as marker on the settling chamber
    ax.add_patch(Rectangle((40, ZC - 14), 34, 28, facecolor="none", edgecolor="#0f766e", lw=1.0, ls=":"))
    ax.text(57, ZC, "BMP280\n#1 pod\n(+Y wall)", ha="center", va="center", fontsize=5.6, color="#0f766e")

    # flow arrows
    for x0, x1, y in [(-88, -30, ZC + 45), (st["fan_out"] + 6, st["fan_out"] + 60, ZC)]:
        ax.annotate("", xy=(x1, y), xytext=(x0, y), arrowprops=dict(arrowstyle="-|>", color=ACC, lw=2.2))
    ax.text(-60, ZC + 6, "room air\nin", fontsize=7.5, color=ACC, ha="left", va="bottom")
    ax.text(st["fan_out"] + 60, ZC + 6, "out", fontsize=7.5, color=ACC, ha="right", va="bottom")
    for x in (150, 450):
        ax.annotate("", xy=(x + 22, ZC + 25 if x < 300 else ZC + 20), xytext=(x - 22, ZC + 25 if x < 300 else ZC + 20),
                    arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.0, alpha=0.6))

    # lengths across the top
    yd = ZC + H / 2 + 30
    dim_h(ax, 3, 73, yd, "settling 70 mm")
    dim_h(ax, st["con_w0"], st["con_w1"], yd, "contraction 164.7 mm")
    dim_h(ax, st["ts_w0"], st["ts_w1"], yd, "test section 140 mm")
    dim_h(ax, st["dif_w0"], st["dif_w1"], yd, "diffuser 165.7 mm")
    dim_h(ax, st["fan_in"], st["fan_out"], yd, "fan 25 mm", fs=7)
    dim_h(ax, -20, 670, -14, "base 690 × 240 mm   (overall 690 mm long × 260 mm wide incl. the speed knob × 214 mm high)", color=INK, off=-9)
    # heights
    dim_v(ax, -14, ZC - H / 2, ZC + H / 2, "140 × 140 mm", side="left")
    dim_v(ax, st["ts_w1"] - 8, ZC - A / 2, ZC + A / 2, "70 × 70 mm", side="left")
    dim_v(ax, st["dif_w1"] - 6, ZC - B / 2, ZC + B / 2, "99 × 99 mm", side="left")
    dim_v(ax, 652, 0, ZC, "centreline 120 mm", color=MUTED, side="right")
    ax.text(-88, 228, "ALL DIMENSIONS\nIN MILLIMETRES (mm)", fontsize=7.5, fontweight="bold", color=INK, ha="left",
            va="top", linespacing=1.2, bbox=dict(boxstyle="square,pad=0.35", facecolor="white", edgecolor=INK, lw=0.8))

    # call-outs
    def call(x, y, tx, ty, text, color=INK):
        ax.annotate(text, xy=(x, y), xytext=(tx, ty), fontsize=7, color=color, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.6))
    call(1, ZC - H / 2 + 8, -8, 30, "(1) inlet mesh\n(fibreglass net)", "#7c3aed")
    call(22, ZC - H / 2 + 20, 60, 22, "(2) straw honeycomb\n529 straws Ø6 × 38 mm (L/D 7)", "#a16207")
    call(st["J1"], ZC - H / 2 + 6, 150, 32, "(3) settling chamber + (4) turbulence screen\nat the joint J1", "#7c3aed")
    call(200, ZC + half(200) - 2, 175, ZC + H / 2 + 10, "(5) contraction 4:1, 12°", INK)
    call(xm + 6, ZC + 4, 300, ZC + H / 2 + 10, "(6) model (12 mm cube) on Ø2 mm sting", INK)
    call(480, ZC + half(480) - 2, 470, ZC + H / 2 + 10, "(7) diffuser 5°, area ratio 2", INK)
    call(st["fan_in"] + 12, ZC + 55, 600, ZC + H / 2 + 10, "(8) Arctic P12 Pro 120 mm\n(sucks air through)", INK)

    # speed labels at the 5 m/s design point
    for x, t in [(57, "1.25 m/s"), (st["model"] - 40, "5.0 m/s"), (520, "2.5 m/s")]:
        ax.text(x, ZC - half(x) + 4 if x != 57 else ZC + 40, t, fontsize=7.5, color=ACC, ha="center",
                va="bottom", fontweight="bold")
    ax.text(330, -34, "Side view, to scale. All dimensions in millimetres (mm). Air flows left → right. Speeds shown at the 5 m/s design point; "
                      "full fan speed gives ~6.3 m/s in the test section.", fontsize=7.5, color=MUTED, ha="center")
    ax.set_xlim(-92, 680)
    ax.set_ylim(-40, 232)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "D1_airpath_side_view.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 2. flow-conditioning chain
def flow_chain():
    steps = [
        ("Room air", "still air at room\npressure", "#f1f5f9"),
        ("(1) Inlet mesh", "fibreglass net,\nopen area 0.64:\nkeeps out debris,\nevens the inflow", "#ede9fe"),
        ("(2) Straw honeycomb", "529 straws Ø6 × 38 mm,\nL/D 7: removes swirl\nand side-flow; cell\nRe ≈ 450 (laminar)", "#fef3c7"),
        ("(3) Settling chamber", "140 × 140 × 70 mm\nat 1.25 m/s: straw\nwakes mix out", "#dbeafe"),
        ("(4) Turbulence screen", "2nd net at J1:\nbreaks eddies into\nsmall ones that decay", "#ede9fe"),
        ("(5) Contraction 4:1", "speeds air up 4×;\nmean non-uniformity\ncut ~16× (1/CR²)", "#e0e7ff"),
        ("(6) Test section", "70 × 70 × 140 mm:\nuniform core ±0.8 %,\nlaminar wall layer\n2.3 mm (CFD/eq. 26)", "#dcfce7"),
        ("(7) Diffuser 5°", "AR 2: slows air to\n2.5 m/s, recovers\npressure, eases\nthe fan", "#fef3c7"),
        ("(8) Fan (suction)", "P12 Pro at the END:\nits swirl and noise\nnever reach the\nmodel", "#e5e7eb"),
    ]
    fig, ax = plt.subplots(figsize=(11.0, 1.9), dpi=220)
    n = len(steps)
    w, gap = 1.0, 0.22
    for i, (t, d, c) in enumerate(steps):
        x = i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 0.35), w, 1.2, boxstyle="round,pad=0.02,rounding_size=0.06",
                                    facecolor=c, edgecolor="#94a3b8", lw=0.8))
        ax.text(x + w / 2, 1.42, t, ha="center", va="top", fontsize=7.4, fontweight="bold", color=INK)
        ax.text(x + w / 2, 1.13, d, ha="center", va="top", fontsize=6.3, color=MUTED, linespacing=1.25)
        if i < n - 1:
            ax.annotate("", xy=(x + w + gap - 0.02, 0.95), xytext=(x + w + 0.02, 0.95),
                        arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.4))
    ax.text(0, 0.17, "Flow conditioning for smooth, low-turbulence (laminar-like) flow at the model: "
                     "every element sits upstream of the model, the fan sits downstream. Sizes in mm.",
            fontsize=7.5, color=ACC, ha="left")
    ax.set_xlim(-0.05, n * (w + gap) - gap + 0.05)
    ax.set_ylim(0.08, 1.6)
    ax.axis("off")
    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT, "D2_flow_conditioning_chain.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 3. electronics block diagram
def electronics():
    fig, ax = plt.subplots(figsize=(11.0, 6.3), dpi=220)

    def box(x, y, w, h, title, sub, fc, ec="#64748b"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.08",
                                    facecolor=fc, edgecolor=ec, lw=0.9))
        ax.text(x + w / 2, y + h - 0.1, title, ha="center", va="top", fontsize=7.6, fontweight="bold", color=INK)
        if sub:
            ax.text(x + w / 2, y + h - 0.38, sub, ha="center", va="top", fontsize=6.2, color=MUTED, linespacing=1.2)

    def line(pts, color, lw=1.1, ls="-", arrow=True):
        for (x0, y0), (x1, y1) in zip(pts[:-2], pts[1:-1]):
            ax.plot([x0, x1], [y0, y1], color=color, lw=lw, ls=ls, solid_capstyle="butt")
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>" if arrow else "-", color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0))

    def lab(x, y, t, color, ha="center"):
        ax.text(x, y, t, fontsize=5.9, color=color, ha=ha, va="bottom")

    PWR, MCU, SEN, UI = "#fee2e2", "#dbeafe", "#dcfce7", "#fef3c7"
    BRN = "#a16207"
    # power column
    box(0.0, 5.0, 1.7, 0.85, "12 V 2 A adapter", "mains → 12 V DC", PWR)
    box(0.0, 3.6, 1.7, 1.05, "Protection + switch", "DC jack → 1 A fuse →\n1N5822 (reverse polarity)\n→ KCD1 rocker = 12V_SW", PWR)
    box(0.0, 2.2, 1.7, 1.05, "INA219 (I2C 0x40)", "fan voltage, current\nand power\n(0.1 Ω shunt)", SEN)
    box(0.0, 0.15, 1.7, 1.2, "LM2596 buck → 5.00 V", "5V_AUX for the LCD,\nHX711 and level\nconverter (5 V side)", PWR)
    line([(0.85, 5.0), (0.85, 4.65)], RED, 1.5)
    line([(0.85, 3.6), (0.85, 3.25)], RED, 1.5)
    line([(0.0, 3.9), (-0.18, 3.9), (-0.18, 0.75), (0.0, 0.75)], RED, 1.3)
    lab(-0.12, 2.0, "12V_SW", RED, ha="right")
    # fan + driver
    box(2.35, 4.05, 1.95, 0.95, "2N2222A driver", "open collector on fan\npin 4, 25 kHz PWM", "#e5e7eb")
    box(2.35, 2.2, 1.95, 1.4, "Arctic P12 Pro fan", "120 mm, 12 V 0.33 A\n600-3000 rpm\nsucks air through the\ntunnel (at the exit)", "#e5e7eb")
    line([(1.7, 2.75), (2.35, 2.75)], RED, 1.5)
    lab(2.02, 2.78, "12V_FAN", RED)
    line([(3.3, 4.05), (3.3, 3.6)], "#475569")
    # analog inputs under the fan
    box(2.35, 1.0, 1.95, 0.95, "Knob + rocker", "10 kΩ pot sets fan speed;\nfan off until knob at 0", UI)
    box(2.35, 0.0, 1.95, 0.8, "NTC 10 kΩ bead", "air temperature (lid port)", SEN)
    # ESP32
    box(4.95, 1.55, 2.35, 3.25, "ESP32 DevKit V1", "fan PWM + start interlock\nreads every sensor at 10 Hz\nCSV line to the laptop\nfirmware compiles clean\n(354,743 B, 27 % flash)", MCU,
        ec=ACC)
    line([(4.95, 4.5), (4.3, 4.5)], ACC)
    lab(4.62, 4.52, "GPIO25 PWM", ACC)
    line([(4.3, 2.55), (4.95, 2.55)], ACC)
    lab(4.62, 2.57, "tach → GPIO27", ACC)
    line([(4.95, 1.85), (4.3, 1.45)], ACC, ls="--")
    lab(4.68, 1.72, "ADC", ACC)
    line([(4.95, 1.7), (4.3, 0.4)], ACC, ls="--")
    # laptop
    box(5.2, 0.0, 1.85, 0.95, "Laptop (USB)", "powers the ESP32; Python\nlogger, live plot, reduction", "#f1f5f9")
    ax.annotate("", xy=(6.12, 1.55), xytext=(6.12, 0.95), arrowprops=dict(arrowstyle="<|-|>", color=ACC, lw=1.1))
    lab(6.17, 1.18, "USB serial", ACC, ha="left")
    # I2C bus
    XB = 7.75
    ax.plot([XB, XB], [0.75, 5.25], color=ACC, lw=2.2)
    line([(7.3, 3.2), (XB, 3.2)], ACC, 2.0, arrow=False)
    ax.text(XB - 0.06, 0.62, "I2C bus 3.3 V\n(SDA 21 / SCL 22)", fontsize=5.9, color=ACC, ha="center", va="top")
    for y in (5.2, 3.85, 2.35, 0.95):
        line([(XB, y), (8.15, y)], ACC, 1.1)
    box(8.15, 4.75, 1.85, 0.95, "Level converter", "3.3 V ↔ 5 V, 4 channels\n(10 kΩ pull-ups)", UI)
    box(8.15, 3.25, 1.85, 1.25, "BMP280 #1 (0x76)", "settling-chamber pod:\nstatic pressure +\ntemperature → density", SEN)
    box(8.15, 1.75, 1.85, 1.25, "BMP280 #2 (0x77)", "in the balance box =\ntest-section static p\n→ airspeed from Δp", SEN)
    box(8.15, 0.25, 1.85, 1.25, "MPU6050 (0x68)", "vibration on the\nfan saddle (optional\nmonitor)", SEN)
    # 5 V devices
    box(10.35, 5.2, 1.6, 0.85, "16×2 LCD (I2C)", "rpm, duty, force", UI)
    box(10.35, 3.85, 1.6, 1.05, "HX711 24-bit ADC", "gain 128, 10 SPS,\nin the balance box", SEN)
    box(10.35, 2.3, 1.6, 1.25, "1 kg bar load cell", "bends with the\nmodel's drag (via\nthe Ø2 sting)", SEN, ec=RED)
    line([(10.0, 5.45), (10.35, 5.6)], BRN)
    line([(10.0, 5.0), (10.35, 4.5)], BRN)
    lab(10.15, 5.62, "5 V I2C", BRN)
    lab(10.12, 4.62, "DT / SCK", BRN, ha="left")
    line([(11.15, 3.55), (11.15, 3.85)], RED)
    lab(11.2, 3.62, "bridge mV", RED, ha="left")
    # notes
    ax.text(10.35, 1.95, "Grounds are common.\nThe ESP32 is powered from\nUSB only; 5V_AUX never\ngoes to its 5 V pin.\nIf USB is lost the fan\ndefaults to full speed:\nthe rocker is the hard stop.",
            fontsize=6.0, color=MUTED, va="top", linespacing=1.25)
    ax.text(-0.25, 6.3, "Red = 12 V power   Brown = 5 V side   Blue = 3.3 V signals, I2C bus and USB", fontsize=6.8,
            color=MUTED, va="top")
    ax.set_xlim(-0.35, 12.05)
    ax.set_ylim(-0.1, 6.35)
    ax.axis("off")
    fig.tight_layout(pad=0.1)
    fig.savefig(os.path.join(OUT, "D3_electronics_block_diagram.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 4. force balance (section looking downstream)
def balance():
    c = S["cell"]
    fig, ax = plt.subplots(figsize=(7.4, 5.2), dpi=220)
    yf, yx = c["y_fixed_end"], c["y_free_end"]
    zc = c["z_axis"]
    by0, by1 = S["balance_box"]["y"]
    G = "#cbd5e1"
    # test section walls (floor top at Z 85)
    ax.add_patch(Rectangle((-38, 82), 76, 3, facecolor=G, edgecolor=INK, lw=0.6))
    ax.add_patch(Rectangle((-38, 85), 3, 70, facecolor=G, edgecolor=INK, lw=0.6))
    ax.add_patch(Rectangle((35, 85), 3, 70, facecolor=G, edgecolor=INK, lw=0.6))
    ax.add_patch(Rectangle((-38, 155), 76, 3, facecolor=G, edgecolor=INK, lw=0.6))
    ax.text(0, 148, "test section 70 × 70 mm\n(air flows into the page)", ha="center", va="top", fontsize=6.6, color=MUTED)
    ax.add_patch(Rectangle((-4, 81.9), 8, 3.2, facecolor="white", edgecolor="none"))
    # balance box + base
    ax.add_patch(Rectangle((by0, 3), by1 - by0, 79, facecolor="#fff1f2", edgecolor=RED, lw=0.9, ls="--"))
    ax.text(by0, 84, "sealed balance box", fontsize=6.6, color=RED, va="bottom")
    ax.add_patch(Rectangle((-90, 0), 160, 3, facecolor=G, edgecolor=INK, lw=0.6))
    ax.text(-88, -2, "base", fontsize=6, color=MUTED, va="top")
    # pedestal, cell, clamp
    ax.add_patch(Rectangle((yf - 2, 3), 22, zc - 6.35 - 3, facecolor="#c7d2fe", edgecolor=INK, lw=0.6))
    ax.text(yf + 9, 28, "P03\npedestal\n(fixed end,\nM4 bolts)", ha="center", va="center", fontsize=6.0, color=INK)
    ax.add_patch(Rectangle((yf, zc - 6.35), 80, 12.7, facecolor="#fca5a5", edgecolor=RED, lw=0.9))
    ax.text((yf - 5) / 2, zc, "1 kg bar load cell 80 × 12.7 × 12.7 mm", ha="center", va="center", fontsize=6.0,
            color="#7f1d1d")
    ax.add_patch(Rectangle((-5, zc - 9), 19.5, 18, facecolor="none", edgecolor=INK, lw=0.9))
    lead = dict(arrowstyle="-", color=MUTED, lw=0.6)
    ax.annotate("P08 sting clamp (free end)", xy=(14.5, zc + 9), xytext=(41, 76), fontsize=6.0, color=INK,
                ha="left", va="center", arrowprops=lead)
    # sting + model
    ax.plot([0, 0], [zc + 9, 114], color=INK, lw=1.6)
    ax.add_patch(Rectangle((-6, 114), 12, 12, facecolor="#334155", edgecolor=INK))
    ax.annotate("12 mm cube\n(centre on the axis,\nZ 120 mm)", xy=(6, 120), xytext=(41, 128), fontsize=6.3,
                ha="left", va="center", arrowprops=lead)
    ax.annotate("Ø2 mm sting,\n29 mm in the flow", xy=(0.8, 100), xytext=(41, 100), fontsize=6.2,
                ha="left", va="center", arrowprops=lead)
    ax.annotate("Ø8 mm floor hole:\n3 mm gap round the sting", xy=(-3.5, 84), xytext=(-41, 97), fontsize=5.8,
                color=MUTED, ha="right", va="bottom", arrowprops=lead)
    # stops (schematic)
    ax.add_patch(Rectangle((-16, 38), 36, 9, facecolor="#e0e7ff", edgecolor=INK, lw=0.6))
    ax.text(2, 42.5, "P13 overload-stop frame", ha="center", va="center", fontsize=5.8)
    ax.text(2, 36, "M3 stop screws 0.1 mm from P08 (±X)", ha="center", va="top", fontsize=5.6, color=MUTED)
    # HX711 + BMP280 #2 on the +Y wall
    ax.add_patch(Rectangle((31, 12), 4, 21, facecolor="#86efac", edgecolor=INK, lw=0.5))
    ax.text(38, 22, "HX711", fontsize=6.2, ha="left", va="center")
    ax.add_patch(Rectangle((31, 52), 4, 11.5, facecolor="#5eead4", edgecolor=INK, lw=0.5))
    ax.text(38, 58, "BMP280 #2", fontsize=6.2, ha="left", va="center")
    ax.text(38, 40, "cable hole\n(Blu-Tack seal)", fontsize=5.6, ha="left", va="center", color=MUTED)
    ax.set_xlim(-92, 100)
    ax.set_ylim(-8, 162)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Force balance: section looking downstream (to scale; stop frame schematic)\n"
                 "All dimensions in millimetres (mm)", fontsize=7.6, color=INK)
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "D4_force_balance.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- 5. airspeed pair
def airspeed():
    import numpy as np
    fig, ax = plt.subplots(figsize=(9.0, 3.1), dpi=220)
    xx = np.linspace(0, st["J3"], 300)
    ax.fill_between(xx, [ZC - half(x) for x in xx], [ZC + half(x) for x in xx], color="#eef2ff", lw=0)
    ax.plot(xx, [ZC + half(x) for x in xx], color=INK, lw=1.2)
    ax.plot(xx, [ZC - half(x) for x in xx], color=INK, lw=1.2)
    ax.annotate("", xy=(60, ZC), xytext=(10, ZC), arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.6))
    ax.annotate("", xy=(385, ZC), xytext=(340, ZC), arrowprops=dict(arrowstyle="-|>", color=ACC, lw=1.6))
    ax.text(35, ZC + 6, "1.25 m/s", fontsize=6.5, color=ACC, ha="center")
    ax.text(362, ZC + 6, "5 m/s", fontsize=6.5, color=ACC, ha="center")
    ax.plot([57], [ZC + H / 2 - 1], marker="v", color="#0f766e", ms=6)
    ax.add_patch(Rectangle((32, ZC + H / 2 + 2), 50, 16, facecolor="#ccfbf1", edgecolor="#0f766e"))
    ax.text(57, ZC + H / 2 + 10, "BMP280 #1", ha="center", va="center", fontsize=6.5)
    ax.text(90, ZC + H / 2 + 10, "p_settle: Ø2 mm wall tap under a sealed pod (X 57 mm)", ha="left", va="center", fontsize=6.5,
            color="#0f766e")
    xm = st["model"]
    ax.add_patch(Rectangle((xm - 6, ZC - 6), 12, 12, facecolor="#334155"))
    ax.plot([xm, xm], [ZC - 35, ZC - 6], color=INK, lw=1.2)
    ax.add_patch(Rectangle((S["balance_box"]["x"][0], 15), 67, 67, facecolor="#fff1f2", edgecolor=RED, ls="--"))
    ax.add_patch(Rectangle((xm + 12, 55), 16, 12, facecolor="#ccfbf1", edgecolor="#0f766e"))
    ax.text(xm + 28, 51, "BMP280 #2", ha="right", va="top", fontsize=6.3)
    ax.text(S["balance_box"]["x"][1] + 6, 40, "p_test: the sealed box\nsees the test-section\nstatic pressure through\nthe Ø8 mm sting hole",
            ha="left", va="center", fontsize=6.3, color=RED)
    ax.text(470, 190, "Δp = p_settle − p_test = DP_K · ½ ρ v²\n"
                      "v = √(2 Δp / (ρ · DP_K)),  DP_K = 1.05\n\n"
                      "Δp = 1.3 Pa at 10 % fan … 24.5 Pa at 100 %\n"
                      "u(v) ≈ 4.5 % (1σ) at 4-6.3 m/s\n"
                      "zero learnt automatically with the fan stopped",
            fontsize=7.0, va="top", ha="left", color=INK, linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#f8fafc", edgecolor="#94a3b8"))
    ax.set_xlim(-5, 720)
    ax.set_ylim(10, 212)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Airspeed without an anemometer: the BMP280 pressure pair (R3.2). Side view to scale, mm",
                 fontsize=8, color=INK)
    fig.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT, "D5_airspeed_pressure_pair.png"), facecolor="white")
    plt.close(fig)


airpath()
flow_chain()
electronics()
balance()
airspeed()
print("ok", os.listdir(OUT))
