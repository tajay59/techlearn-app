"""Draw the series' figures: python draw.py (in a container with schemdraw).

Schematics share one MCU symbol so every figure numbers pins the same way.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import schemdraw
import schemdraw.elements as elm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = "/work/figures/"
schemdraw.config(fontsize=11, lw=1.4)
MCU_FILL = "#fff7d6"

# ATtiny2313 PDIP-20 pins (datasheet "Pin Configurations").
LEFT = [
    ("PA2/RESET", "1"),
    ("PD0", "2"),
    ("PD1", "3"),
    ("PA1", "4"),
    ("PA0", "5"),
    ("PD2", "6"),
    ("PD3", "7"),
    ("PD4", "8"),
    ("PD5", "9"),
    ("PD6", "11"),
]
RIGHT = [(f"PB{i}", str(12 + i)) for i in range(8)]


def mcu(d, left_names=None):
    pins = [
        elm.IcPin(name="VCC", pin="20", side="top", anchorname="VCC"),
        elm.IcPin(name="GND", pin="10", side="bot", anchorname="GND"),
    ]
    # schemdraw stacks side pins from the bottom up: reverse so pin 1 is on top.
    for name, num in reversed(LEFT):
        if left_names is None or name in left_names:
            pins.append(
                elm.IcPin(
                    name=name, pin=num, side="left", anchorname=name.split("/")[0]
                )
            )
    for name, num in reversed(RIGHT):
        pins.append(elm.IcPin(name=name, pin=num, side="right", anchorname=name))
    ic = elm.Ic(
        pins=pins, edgepadW=3.2, edgepadH=0.9, pinspacing=1.0, leadlen=0.6
    ).fill(MCU_FILL)
    ic = d.add(ic)
    d.add(elm.Label().at((ic.VCC[0], ic.GND[1] + 1.4)).label("ATtiny2313", fontsize=13))
    return ic


def reset_and_power(d, ic, reset_dx=2.2):
    """10k pull-up on RESET with a reset button to ground, and the supply rails."""
    vcc_top = (ic.VCC[0], ic.VCC[1] + 1.2)
    d.add(elm.Line().at(ic.VCC).to(vcc_top))
    d.add(elm.Vdd().at(vcc_top).label("+5 V"))
    gnd_bot = (ic.GND[0], ic.GND[1] - 1.0)
    d.add(elm.Line().at(ic.GND).to(gnd_bot))
    d.add(elm.Ground().at(gnd_bot))
    # RESET pull-up
    x = ic.PA2[0] - reset_dx
    d.add(elm.Line().at(ic.PA2).to((x, ic.PA2[1])))
    d.add(elm.Dot().at((x, ic.PA2[1])))
    r = d.add(
        elm.Resistor()
        .at((x, ic.PA2[1]))
        .up()
        .length(2.0)
        .label("10 kΩ", loc="top", ofst=0.15)
        .label("R1", loc="bottom")
    )
    d.add(elm.Line().at(r.end).to((x, vcc_top[1])))
    d.add(elm.Line().at((x, vcc_top[1])).to(vcc_top))
    d.add(elm.Dot().at(vcc_top))
    s = d.add(
        elm.Button()
        .at((x, ic.PA2[1]))
        .down()
        .length(2.0)
        .label("RESET", loc="bottom")
        .label("S1", loc="top")
    )
    d.add(elm.Line().at(s.end).to((x, gnd_bot[1])))
    d.add(elm.Line().at((x, gnd_bot[1])).to(gnd_bot))
    d.add(elm.Dot().at(gnd_bot))
    return gnd_bot


def led_array(d, ic, gnd_bot):
    """PB0..PB7 → 220 Ω → LED D1..D8 → ground rail on the right."""
    rail_x = ic.PB0[0] + 7.0
    for i in range(8):
        p = getattr(ic, f"PB{i}")
        r = d.add(
            elm.Resistor()
            .at(p)
            .right()
            .length(2.4)
            .label(f"R{i + 2}  220 Ω", loc="top", fontsize=9)
        )
        led = d.add(elm.LED().at(r.end).right().length(2.0))
        d.add(
            elm.Label()
            .at((led.end[0] + 0.45, p[1] + 0.22))
            .label(f"D{i + 1}", fontsize=10)
        )
        d.add(elm.Line().at(led.end).to((rail_x, p[1])))
        if i > 0:  # PB0's end is the rail's top corner; the rest are T-joins
            d.add(elm.Dot().at((rail_x, p[1])))
    top = ic.PB0[1]
    d.add(elm.Line().at((rail_x, top)).to((rail_x, gnd_bot[1])))
    d.add(elm.Line().at((rail_x, gnd_bot[1])).to(gnd_bot))


def save(d, name):
    d.save(OUT + name, dpi=160)
    print("wrote", name)


# ── Figure: LED array ─────────────────────────────────────────────────────────
with schemdraw.Drawing(show=False) as d:
    ic = mcu(d)
    g = reset_and_power(d, ic)
    led_array(d, ic, g)
    save(d, "led_array.png")

# ── Figure: LED array plus two buttons on PD2 and PD3 ─────────────────────────
with schemdraw.Drawing(show=False) as d:
    ic = mcu(d)
    g = reset_and_power(d, ic, reset_dx=4.6)
    led_array(d, ic, g)
    # PD2 goes further out than PD3, so no wire crosses another.
    for pin, sw, dx in (("PD2", "S2", 3.0), ("PD3", "S3", 1.4)):
        p = getattr(ic, pin)
        x = ic.PA2[0] - dx
        d.add(elm.Line().at(p).to((x, p[1])))
        b = d.add(elm.Button().at((x, p[1])).down().length(1.6).label(sw, loc="bottom"))
        d.add(elm.Line().at(b.end).to((x, g[1])))
        d.add(elm.Dot().at((x, g[1])))
    save(d, "led_array_buttons.png")

# ── Figure: seven-segment display ─────────────────────────────────────────────
with schemdraw.Drawing(show=False) as d:
    ic = mcu(d)
    g = reset_and_power(d, ic)
    segs = ["A", "B", "C", "D", "E", "F", "G", "DP"]
    disp = elm.Ic(
        pins=[
            elm.IcPin(name=s, side="left", anchorname=f"S{s}") for s in reversed(segs)
        ]
        + [
            elm.IcPin(name="CC", side="right", anchorname="CC1", slot="2/8"),
            elm.IcPin(name="CC", side="right", anchorname="CC2", slot="1/8"),
        ],
        pinspacing=1.0,
        edgepadW=1.4,
        edgepadH=0.6,
        leadlen=0.4,
        label="7-segment\ncommon cathode",
        lblsize=10,
    ).fill("#eef4ff")
    disp = d.add(disp.anchor("SA").at((ic.PB0[0] + 4.6, ic.PB0[1])))
    for i, s in enumerate(segs):
        p = getattr(ic, f"PB{i}")
        d.add(
            elm.Resistor()
            .at(p)
            .to(getattr(disp, f"S{s}"))
            .label(f"R{i + 2}  220 Ω", loc="top", fontsize=9)
        )
    rail_x = disp.CC1[0] + 1.2
    d.add(elm.Line().at(disp.CC1).to((rail_x, disp.CC1[1])))
    d.add(elm.Line().at(disp.CC2).to((rail_x, disp.CC2[1])))
    top_cc, low_cc = sorted((disp.CC1, disp.CC2), key=lambda q: -q[1])
    d.add(elm.Dot().at((rail_x, low_cc[1])))
    d.add(elm.Line().at((rail_x, top_cc[1])).to((rail_x, g[1])))
    d.add(elm.Line().at((rail_x, g[1])).to(g))
    save(d, "seven_segment.png")


# ── Figure: segment names, and the digit 2 lit ───────────────────────────────
def _segment(ax, cx, cy, horizontal, on):
    L, w = 1.5, 0.34  # segment length and thickness
    t = w / 2
    pts = [
        (-L / 2, 0),
        (-L / 2 + t, t),
        (L / 2 - t, t),
        (L / 2, 0),
        (L / 2 - t, -t),
        (-L / 2 + t, -t),
    ]
    if not horizontal:
        pts = [(y, x) for x, y in pts]
    ax.add_patch(
        plt.Polygon(
            [(cx + x, cy + y) for x, y in pts],
            fc="#d62828" if on else "#f1e3e3",
            ec="#7a1a1a" if on else "#c9b4b4",
            lw=1,
        )
    )


SEGS = {
    "A": (0, 1.8, True),
    "B": (0.9, 0.9, False),
    "C": (0.9, -0.9, False),
    "D": (0, -1.8, True),
    "E": (-0.9, -0.9, False),
    "F": (-0.9, 0.9, False),
    "G": (0, 0, True),
}
LABEL_AT = {
    "A": (0, 2.35),
    "B": (1.4, 0.9),
    "C": (1.4, -0.9),
    "D": (0, -2.4),
    "E": (-1.4, -0.9),
    "F": (-1.4, 0.9),
    "G": (0, 0.38),
}
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.9))
for ax, lit, title in (
    (axes[0], set(), "Segment names"),
    (axes[1], set("ABDEG"), "Showing 2: A, B, D, E, G on"),
):
    ax.set_xlim(-2.2, 2.6)
    ax.set_ylim(-3.2, 3.0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(
        FancyBboxPatch(
            (-1.7, -2.75),
            3.9,
            5.5,
            boxstyle="round,pad=0.02,rounding_size=0.2",
            fc="#2b2b2b",
        )
    )
    for s, (x, y, hz) in SEGS.items():
        _segment(ax, x, y, hz, s in lit)
    ax.add_patch(
        plt.Circle(
            (1.65, -1.95), 0.17, fc="#d62828" if "P" in lit else "#f1e3e3", ec="#c9b4b4"
        )
    )
    if not lit:
        for s, (x, y) in LABEL_AT.items():
            ax.text(
                x,
                y,
                s,
                ha="center",
                va="center",
                fontsize=11,
                color="white",
                weight="bold",
            )
        ax.text(
            1.65,
            -2.42,
            "DP",
            ha="center",
            va="center",
            fontsize=9,
            color="white",
            weight="bold",
        )
    ax.text(0.25, -3.1, title, ha="center", va="center", fontsize=10)
fig.savefig(OUT + "segments.png", dpi=160, bbox_inches="tight", facecolor="white")
print("wrote segments.png")

# ── Figure: pinout ────────────────────────────────────────────────────────────
PINOUT_L = [
    "PA2 / RESET",
    "PD0 / RXD",
    "PD1 / TXD",
    "PA1 / XTAL2",
    "PA0 / XTAL1",
    "PD2 / INT0",
    "PD3 / INT1",
    "PD4 / T0",
    "PD5 / T1",
    "GND",
]
PINOUT_R = [
    "VCC",
    "PB7 / SCK",
    "PB6 / MISO",
    "PB5 / MOSI",
    "PB4 / OC1B",
    "PB3 / OC1A",
    "PB2 / OC0A",
    "PB1 / AIN1",
    "PB0 / AIN0",
    "PD6 / ICP",
]
COL = {
    "PB": "#d4ecd4",
    "PD": "#d9e6fb",
    "PA": "#f3e0f5",
    "VC": "#fde2c8",
    "GN": "#e5e5e5",
}
fig, ax = plt.subplots(figsize=(7.2, 6.4))
ax.set_xlim(0, 10)
ax.set_ylim(-0.6, 11)
ax.axis("off")
ax.add_patch(
    FancyBboxPatch(
        (3.6, 0.2),
        2.8,
        10.3,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        fc="#2b2b2b",
    )
)
ax.add_patch(plt.matplotlib.patches.Wedge((5.0, 10.5), 0.35, 180, 360, fc="white"))
ax.text(
    5.0,
    5.3,
    "ATtiny2313",
    color="white",
    rotation=90,
    ha="center",
    va="center",
    fontsize=14,
)
for i in range(10):
    y = 9.8 - i
    for side, names, num, px, tx, ha in (
        ("L", PINOUT_L, i + 1, 3.3, 3.0, "right"),
        ("R", PINOUT_R, 20 - i, 6.4, 7.0, "left"),
    ):
        name = names[i]
        ax.add_patch(plt.Rectangle((px, y - 0.15), 0.3, 0.3, fc="#b0b0b0"))
        ax.text(
            px + 0.15 + (0.55 if side == "L" else -0.55),
            y,
            str(num),
            ha="center",
            va="center",
            color="white",
            fontsize=9,
        )
        ax.text(
            tx,
            y,
            name,
            ha=ha,
            va="center",
            fontsize=10,
            bbox=dict(boxstyle="round,pad=0.25", fc=COL[name[:2]], ec="none"),
        )
ax.text(
    5,
    -0.4,
    "PDIP-20, top view. Pin 1 is left of the notch.",
    ha="center",
    fontsize=9,
    color="#444",
)
fig.savefig(OUT + "pinout.png", dpi=160, bbox_inches="tight", facecolor="white")
print("wrote pinout.png")

# ── Figure: inside a microcontroller ─────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8.5, 3.8))
ax.set_xlim(0, 17)
ax.set_ylim(0, 7.6)
ax.axis("off")
ax.add_patch(
    FancyBboxPatch(
        (0.2, 0.2),
        16.6,
        7.2,
        boxstyle="round,pad=0.02,rounding_size=0.3",
        fc="#f6f6f6",
        ec="#888",
    )
)
ax.text(8.5, 6.9, "One chip: the ATtiny2313", ha="center", fontsize=12, weight="bold")
parts = [
    ("Flash\n2 KB\nprogram", "#fbd9c4"),
    ("SRAM\n128 B\nvariables", "#fbe9c4"),
    ("EEPROM\n128 B\nsettings", "#f6f0c0"),
    ("I/O ports\nA, B, D", "#cdeccd"),
    ("Timers\n0 and 1", "#e3d9f6"),
    ("USART\nUSI\nserial", "#f6d3ea"),
]
for i, (t, c) in enumerate(parts):
    x = 4.4 + i * 2.05
    ax.add_patch(
        FancyBboxPatch(
            (x, 3.8),
            1.7,
            2.2,
            boxstyle="round,pad=0.02,rounding_size=0.15",
            fc=c,
            ec="#555",
        )
    )
    ax.text(x + 0.85, 4.9, t, ha="center", va="center", fontsize=9)
    ax.add_patch(
        FancyArrowPatch(
            (x + 0.85, 3.75),
            (x + 0.85, 2.55),
            arrowstyle="<|-|>",
            mutation_scale=12,
            color="#666",
        )
    )
# The bus starts at the CPU box: the CPU reaches everything through it.
ax.add_patch(
    FancyArrowPatch(
        (3.6, 2.0),
        (16.6, 2.0),
        arrowstyle="-|>",
        mutation_scale=30,
        lw=10,
        color="#9aa",
        zorder=1,
    )
)
ax.add_patch(
    FancyBboxPatch(
        (0.8, 1.0),
        2.8,
        5.0,
        boxstyle="round,pad=0.02,rounding_size=0.2",
        fc="#cfe3f7",
        ec="#456",
        zorder=2,
    )
)
ax.text(2.2, 3.5, "CPU\n(AVR core)", ha="center", va="center", fontsize=11, zorder=3)
ax.text(10.0, 1.2, "internal buses: address, data, control", ha="center", fontsize=10)
fig.savefig(OUT + "inside_mcu.png", dpi=160, bbox_inches="tight", facecolor="white")
print("wrote inside_mcu.png")
