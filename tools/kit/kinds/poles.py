"""Utility poles, street lamps and traffic signals of a New Jersey town.

The three utility poles share one shaft and one set of wires: `WIRES` gives, for each of them, the
(y, z) at x = 0 of every wire that passes, in the order three primaries, neutral, cable, telephone.
"""

import math

from shape import prop, shade

WOOD, ARM_WOOD, CHECK = "#7c7165", "#8b8174", "#5b5147"
STEEL, ALUMINIUM, ZINC = "#8b9092", "#a6a9a9", "#989d9e"
BROWN, TANK, PALE, BLACK = "#5a3b2e", "#9ba1a2", "#c9c8c1", "#26282a"
YELLOW, RED, GREEN = "#d9a21b", "#e8402c", "#35e3a4"
DARK_RED, DARK_AMBER, DARK_GREEN = "#4c1a18", "#584019", "#173b30"
HAND = "#ee7a2a"

TOP, R_FOOT, R_TOP = 11.9, 0.148, 0.094
ARM_Z, WIRE_Z = 11.52, 11.8
PHASES = (-1.12, 0.42, 1.12)
NEUTRAL_Z, CABLE_Z, PHONE_Z = 9.25, 6.85, 6.5
WIRE_SIZES = (1500, 380, 60)


def pole_r(z):
    """The wood pole's radius at a height."""
    return R_FOOT + (R_TOP - R_FOOT) * z / TOP


WIRES = dict.fromkeys(
    ("utility_pole", "utility_pole_transformer", "utility_pole_lamp"),
    [
        *((y, WIRE_Z) for y in PHASES),
        (round(pole_r(NEUTRAL_Z) + 0.13, 3), NEUTRAL_Z),
        (round(pole_r(CABLE_Z) + 0.1, 3), CABLE_Z),
        (round(pole_r(PHONE_Z) + 0.1, 3), PHONE_Z),
    ],
)


# ---- shared forms ----
def full(n):
    """How much a round thing of `n` sides must grow to look as wide as the round one."""
    return math.pi / n / math.sin(math.pi / n)


def rod(s, path, r, colour, n=6, caps=True):
    """A round bar whose mean width does not change with its sides."""
    r = [v * full(n) for v in r] if isinstance(r, list | tuple) else r * full(n)
    s.tube(path, r, "paint", colour, n, caps)


def turned(s, profile, colour, n, at=(0, 0)):
    """A turned form whose mean width does not change with its sides."""
    s.lathe([(r * full(n), z) for r, z in profile], "paint", colour, n, at)


def block(s, c, size, colour, bevel=0.0):
    s.box(c, size, "paint", colour, bevel)


def bolts(s, spread, z, r=0.018, high=0.05):
    """Four anchor bolts with their nuts on a base plate."""
    for x in (-spread, spread):
        for y in (-spread, spread):
            turned(
                s, [(r, z), (r, z + high * 0.6), (0, z + high * 0.8)], shade(STEEL, 0.8), 6, (x, y)
            )


def ellipse_arm(length, rise, n):
    """The points of an arm that leaves its pole steeply and comes out level."""
    return [(length * i / n, 0, rise * (1 - (1 - i / n) ** 2)) for i in range(n + 1)]


# ---- wood poles ----
def shaft(s, lod):
    """The wood pole: tapered, darker at its foot, with the long cracks that drying opens."""
    if lod == 2:
        turned(s, [(R_FOOT, 0), (R_TOP, TOP)], shade(WOOD, 0.98), 5)
        s.poly(ring(5, R_TOP * full(5), TOP), "paint", ARM_WOOD)
        return
    n = 14 if lod == 0 else 10
    heights = (0, 0.35, 1.6, 5.2, TOP - 0.02, TOP) if lod == 0 else (0, 0.35, 5.2, TOP)
    tones = (0.9, 0.95, 0.98, 1.02, 1.0) if lod == 0 else (0.9, 0.97, 1.01)
    # a stain ends at another height on each side, so that no ring shows round the pole
    ragged = {0.35: 0.16, 1.6: 0.5, 5.2: 1.5}
    rows = []
    for z in heights:
        cut = 0.012 if lod == 0 and z == TOP else 0
        row = []
        for x, y, _ in ring(n, full(n), 0):
            up = z + ragged.get(z, 0) * math.sin(5 * math.atan2(y, x) + 9 * z) * 0.9
            row.append((x * (pole_r(up) - cut), y * (pole_r(up) - cut), up))
        rows.append(row)
    for low, high, tone in zip(rows, rows[1:], tones, strict=False):
        for i in range(n):
            j = (i + 1) % n
            streak = 1 + 0.045 * math.sin(i * 2.4 * 14 / n + 1)
            s.poly([low[i], low[j], high[j], high[i]], "paint", shade(WOOD, tone * streak))
    s.poly(rows[-1], "paint", shade(WOOD, 0.8))
    if lod:
        return
    for i in range(18):
        a, z = (i * 5 % n + 0.5) * 2 * math.pi / n, 0.45 + (i * 0.618 % 1) * 7.5
        long, wide = 0.5 + 0.9 * (i * 0.37 % 1), 0.006 + 0.003 * (i % 3)
        pts = []
        for du, dz in ((0, 0), (wide, long * 0.45), (0, long), (-wide, long * 0.6)):
            r = pole_r(z + dz) * full(n) * math.cos(math.pi / n) + 0.004
            pts.append(
                (r * math.cos(a) - du * math.sin(a), r * math.sin(a) + du * math.cos(a), z + dz)
            )
        s.poly(pts, "paint", CHECK)


def ring(n, r, z):
    return [
        (r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)
    ]


def insulator(s, x, y, lod):
    """A brown porcelain pin insulator on its steel pin, on top of the crossarm."""
    z = ARM_Z + 0.057
    if lod == 2:
        s.lathe([(0.095, z), (0, WIRE_Z + 0.04)], "paint", BROWN, 3, (x, y))
        return
    n = 10 if lod == 0 else 6
    turned(s, [(0.016, z), (0.016, z + 0.115)], STEEL, 4 if lod == 0 else 3, (x, y))
    if lod == 0:
        form = [
            (0, 0.1),
            (0.072, 0.086),
            (0.043, 0.132),
            (0.061, 0.143),
            (0.032, 0.182),
            (0.04, 0.212),
            (0, 0.229),
        ]
    else:
        form = [(0, 0.088), (0.07, 0.088), (0.038, 0.222), (0, 0.229)]
    turned(s, [(r, z + h) for r, h in form], BROWN, n, (x, y))


def crossarm(s, lod):
    """The 2.4 m arm on the pole's +x face, its two flat braces and its three insulators."""
    x = pole_r(ARM_Z) + 0.04
    block(s, (x, 0, ARM_Z), (0.092, 2.44, 0.114), ARM_WOOD, 0.008 if lod == 0 else 0)
    for y in PHASES:
        insulator(s, x, y, lod)
    if lod == 2:
        return
    foot = ARM_Z - 0.55
    for side in (-1, 1):
        rod(
            s,
            [(x + 0.02, side * 0.68, ARM_Z - 0.052), (pole_r(foot) + 0.012, side * 0.012, foot)],
            0.016,
            STEEL,
            4,
            caps=False,
        )
    if lod:
        return
    block(s, (pole_r(foot) + 0.022, 0, foot), (0.03, 0.06, 0.06), shade(STEEL, 0.85))
    block(s, (x + 0.05, 0, ARM_Z), (0.02, 0.06, 0.06), shade(STEEL, 0.85))
    rod(s, [(x + 0.055, 0, ARM_Z), (x + 0.085, 0, ARM_Z)], 0.012, STEEL)
    rod(s, [(-pole_r(ARM_Z) - 0.03, 0, ARM_Z), (0, 0, ARM_Z)], 0.014, STEEL)


def neutral(s, lod):
    """A spool insulator in its steel clevis, on the +y side of the pole."""
    r, z = pole_r(NEUTRAL_Z), NEUTRAL_Z
    if lod == 1:
        block(s, (0, r + 0.05, z), (0.05, 0.13, 0.1), "#6e5b52")
        return
    block(s, (0, r + 0.006, z), (0.05, 0.02, 0.17), STEEL)
    for up in (-0.055, 0.055):
        block(s, (0, r + 0.06, z + up), (0.045, 0.12, 0.008), STEEL)
    form = [(0.042, -0.048), (0.024, -0.012), (0.024, 0.012), (0.042, 0.048)]
    turned(s, [(q, z + h) for q, h in form], BROWN, 10, (0, r + 0.088))
    rod(s, [(0, r + 0.088, z - 0.085), (0, r + 0.088, z + 0.075)], 0.008, STEEL, 4)


def comms(s, lod):
    """The clamps that hold the cable company's and the telephone company's strands."""
    for z in (CABLE_Z, PHONE_Z):
        r = pole_r(z)
        if lod == 1:
            block(s, (0, r + 0.048, z), (0.14, 0.095, 0.055), STEEL)
            continue
        rod(s, [(0, -r - 0.05, z), (0, r + 0.12, z)], 0.009, STEEL, 4, False)
        block(s, (0, -r - 0.006, z), (0.07, 0.016, 0.07), STEEL)
        block(s, (0, r + 0.03, z), (0.05, 0.07, 0.05), STEEL)
        block(s, (0, r + 0.087, z), (0.15, 0.04, 0.06), shade(STEEL, 0.9))


def ground_wire(s, lod):
    """The ground wire down the -x side, in a grey moulding as far as a hand reaches, and a tag."""
    if lod == 0:
        rod(
            s, [(-pole_r(z) - 0.007, 0.03, z) for z in (2.5, NEUTRAL_Z)], 0.006, "#6f7a68", 4, False
        )
        rod(s, [(-pole_r(z) - 0.007, 0.03, z) for z in (0, 2.5)], 0.016, "#8f8d86", 6)
        for z, high in ((1.86, 0.05), (1.78, 0.09)):
            x = pole_r(z) + 0.004
            block(s, (x, 0, z), (0.008, 0.05, high), PALE if high > 0.06 else "#b9a44a")
    else:
        rod(s, [(-pole_r(z) - 0.007, 0.03, z) for z in (0, 2.5)], 0.016, "#8f8d86", 3, False)
        s.poly(
            [
                (pole_r(1.8) * full(10) + 0.005, y, z)
                for y, z in ((-0.025, 1.735), (0.025, 1.735), (0.025, 1.885), (-0.025, 1.885))
            ],
            "paint",
            PALE,
        )


def wood_pole(s, lod):
    """All that the three utility poles share."""
    shaft(s, lod)
    crossarm(s, lod)
    if lod < 2:
        neutral(s, lod)
        comms(s, lod)
        ground_wire(s, lod)


# ---- street lamps ----
def led_head(s, lod):
    """A flat LED road light that starts at the origin and reaches 0.72 m along +x: 0.33 m wide,
    0.12 m high, its glass under the outer part."""

    def section(x, w, low, mid, high):
        if lod == 2:
            return [(x, w, low), (x, w * 0.8, high), (x, -w * 0.8, high), (x, -w, low)]
        return [
            (x, w, low + 0.012),
            (x, w, mid),
            (x, w * 0.62, high),
            (x, -w * 0.62, high),
            (x, -w, mid),
            (x, -w, low + 0.012),
            (x, -w * 0.9, low),
            (x, w * 0.9, low),
        ]

    if lod == 2:
        # the glass is a part of the underside: laid on it, it would flicker from afar
        a, b = section(0, 0.1, -0.04, 0, 0.05), section(0.7, 0.155, -0.045, 0, 0.035)
        m = [tuple(p + (q - p) * 0.45 for p, q in zip(a[i], b[i], strict=True)) for i in (0, 3)]
        for i in range(3):
            s.poly([a[i], a[i + 1], b[i + 1], b[i]], "paint", STEEL)
        s.poly(b, "paint", STEEL)
        s.poly([a[3], a[0], m[0], m[1]], "paint", STEEL)
        s.poly([m[1], m[0], b[0], b[3]], "lens", "#e9e6d8")
        return
    rows = [
        section(0, 0.045, -0.04, 0.01, 0.045),
        section(0.12, 0.07, -0.045, 0.02, 0.06),
        section(0.25, 0.165, -0.045, 0.012, 0.062),
        section(0.62, 0.165, -0.045, 0.0, 0.04),
        section(0.72, 0.12, -0.04, -0.012, 0.012),
    ]
    s.loft(rows, "paint", STEEL)
    x0, x1, y, z = 0.28, 0.62, 0.115, -0.053
    under = [(x0, -y, z), (x0, y, z), (x1, y, z), (x1, -y, z)]
    s.poly(under, "lens", "#e9e6d8")
    if lod:
        return
    rim = [
        (x0 - 0.012, -y - 0.012),
        (x0 - 0.012, y + 0.012),
        (x1 + 0.012, y + 0.012),
        (x1 + 0.012, -y - 0.012),
    ]
    s.loft([under, [(a, b, -0.044) for a, b in rim]], "paint", shade(STEEL, 0.75), caps=False)
    turned(s, [(0.04, 0.055), (0.04, 0.1), (0.033, 0.112), (0, 0.114)], "#55606a", 10, (0.31, 0))
    for y in (-0.075, -0.045, 0.045, 0.075):
        block(s, (0.47, y, 0.053), (0.22, 0.008, 0.022), shade(STEEL, 0.92))


def lamp_arm(s, length, rise, lod, r=(0.038, 0.029)):
    """A curved bracket from the origin toward +x, with the LED head on its end."""
    path = ellipse_arm(length, rise, (8, 5, 2)[lod])
    radii = [r[0] + (r[1] - r[0]) * p[0] / length for p in path]
    rod(s, path, radii, ALUMINIUM, (10, 6, 3)[lod], caps=False)
    with s.move(length - 0.04, 0, rise):
        led_head(s, lod)


@prop("lamp_cobra", most=WIRE_SIZES, solid=(-0.17, -0.17, 0.17, 0.17, 8.5), reach=420)
def lamp_cobra(s, lod):
    """A street lamp of 8.5 m: a tapered round aluminium pole, 0.2 m wide at its foot, with a curved
    arm of 2.4 m and an LED head; sizes from the makers' usual 28 ft pole and 8 ft arm."""
    if lod == 2:
        turned(s, [(0.1, 0), (0.057, 8.5)], ALUMINIUM, 6)
        s.poly(ring(6, 0.057 * full(6), 8.5), "paint", ALUMINIUM)
    else:
        n = 16 if lod == 0 else 10
        turned(
            s,
            [(0.1, 0.03), (0.078, 4.4), (0.056, 8.46), (0.064, 8.462), (0.06, 8.49), (0, 8.51)],
            ALUMINIUM,
            n,
        )
    if lod < 2:
        block(s, (0, 0, 0.015), (0.34, 0.34, 0.03), shade(ALUMINIUM, 0.9), 0.012 if lod == 0 else 0)
    if lod == 0:
        turned(s, [(0.135, 0.03), (0.135, 0.09), (0.103, 0.12)], ALUMINIUM, 16)
        bolts(s, 0.13, 0.03)
        block(s, (-0.094, 0, 0.55), (0.02, 0.095, 0.17), shade(ALUMINIUM, 0.88), 0.008)
        for z in (7.9, 8.06):
            turned(
                s,
                [(0.06, z - 0.03), (0.068, z - 0.028), (0.068, z + 0.028), (0.06, z + 0.03)],
                shade(ALUMINIUM, 0.9),
                16,
            )
    with s.move(0, 0, 7.98):
        lamp_arm(s, 2.4, 0.62, lod)


@prop("lamp_double", most=(1500, 380, 80), solid=(-0.17, -0.17, 0.17, 0.17, 8.4), reach=420)
def lamp_double(s, lod):
    """A tall black street lamp with a curved arm to each side, as at the corner of Darwin Place and
    Ridgewood Avenue. UNVERIFIED: its sizes."""
    n = (14, 8, 4)[lod]
    turned(s, [(0.13, 0), (0.13, 0.5), (0.085, 0.75), (0.055, 8.0)], BLACK, n)
    for k in (0, 180):
        with s.move(0, 0, 7.6, turn=k):
            path = [(0, 0, 0), (0.12, 0, 0.45), (0.55, 0, 0.78), (1.1, 0, 0.72), (1.45, 0, 0.5)]
            path = path if lod < 2 else [path[0], path[2], path[4]]
            rod(s, path, 0.03, BLACK, (8, 5, 3)[lod], caps=False)
            with s.move(1.4, 0, 0.45):
                led_head(s, lod)


@prop("utility_pole", most=WIRE_SIZES, solid=(-0.16, -0.16, 0.16, 0.16, 11.9), reach=420)
def utility_pole(s, lod):
    """A wood pole of 11.9 m out of the ground with one 2.44 m crossarm: the usual 45 ft
    pole of class 3 (ANSI O5.1), 0.30 m wide at the ground and 0.19 m at its top, and
    an 8 ft arm."""
    wood_pole(s, lod)


@prop(
    "utility_pole_transformer", most=WIRE_SIZES, solid=(-0.16, -0.16, 0.16, 0.16, 11.9), reach=420
)
def utility_pole_transformer(s, lod):
    """The utility pole with one can transformer of about 37.5 kVA (a tank 0.52 m
    wide, 1.05 m high with its bushing: a maker's sheet has 20.5 in and 40.2 in), its
    fused cutout on the crossarm and its lightning arrester."""
    wood_pole(s, lod)
    y, low, r = -0.46, 9.2, 0.26
    if lod == 2:
        turned(s, [(r, low), (r, low + 0.86)], TANK, 5, (0, y))
        s.poly([(a, b + y, c) for a, b, c in ring(5, r * full(5), low + 0.86)], "paint", TANK)
        # its bracket, as deep as it needs to be to close the gap to the pole
        a, b, w = low + 0.12, low + 0.7, 0.05
        for x, near, far in ((w, -0.27, -0.08), (-w, -0.08, -0.27)):
            side = [(x, near, a), (x, far, a), (x, far, b), (x, near, b)]
            s.poly(side, "paint", shade(TANK, 0.85))
        s.poly([(a_, b_ + y, low) for a_, b_, _ in ring(5, r * full(5), 0)][::-1], "paint", TANK)
        return
    if lod == 1:
        turned(
            s,
            [(0, low), (r, low), (r, low + 0.77), (0.1, low + 0.85), (0, low + 0.85)],
            TANK,
            10,
            (0, y),
        )
        block(s, (0, -0.17, low + 0.41), (0.1, 0.14, 0.58), shade(TANK, 0.85))
        turned(
            s, [(0.045, low + 0.8), (0.03, low + 1.05), (0, low + 1.05)], BROWN, 5, (0.03, y - 0.06)
        )
        block(s, (0.24, -0.72, ARM_Z - 0.15), (0.08, 0.06, 0.36), "#77706a")
    else:
        turned(
            s,
            [
                (0, low),
                (r, low),
                (r, low + 0.72),
                (r + 0.014, low + 0.722),
                (r + 0.014, low + 0.755),
                (0.13, low + 0.835),
                (0, low + 0.85),
            ],
            TANK,
            14,
            (0, y),
        )
        for z in (low + 0.18, low + 0.62):
            block(s, (0, -0.16, z), (0.13, 0.13, 0.09), shade(TANK, 0.85))
        transformer_tops(s, y, low, r)
    cut = [(0.143, -1.12, WIRE_Z), (0.25, -0.86, ARM_Z + 0.16), (0.32, -0.72, ARM_Z + 0.03)]
    drop = [
        (0.32, -0.72, ARM_Z - 0.32),
        (0.31, -0.7, 10.98),
        (0.25, -0.64, 10.72),
        (0.12, -0.56, 10.52),
        (0.03, y - 0.06, low + 1.06),
    ]
    for path in (cut, drop):
        rod(s, path, 0.007, "#4a4c4b", 3, False)


def transformer_tops(s, y, low, r):
    """What a person sees of the can's fittings: bushings, arrester, cutout, the three low leads."""
    sheds = [
        (0.05, 0),
        (0.028, 0.04),
        (0.052, 0.06),
        (0.026, 0.1),
        (0.045, 0.12),
        (0.014, 0.18),
        (0, 0.25),
    ]
    turned(s, [(q, low + 0.81 + h) for q, h in sheds], BROWN, 7, (0.03, y - 0.06))
    # the arrester stands on a small shelf of the can
    ax, ay = 0.215, y - 0.21
    block(s, (0.185, y - 0.18, low + 0.63), (0.12, 0.12, 0.012), STEEL)
    grey = [
        (0.03, 0.63),
        (0.046, 0.67),
        (0.024, 0.7),
        (0.046, 0.74),
        (0.024, 0.77),
        (0.044, 0.81),
        (0, 0.9),
    ]
    turned(s, [(q, low + h) for q, h in grey], "#6d7173", 6, (ax, ay))
    rod(
        s,
        [(ax, ay, low + 0.89), (0.15, y - 0.17, low + 1.05), (0.03, y - 0.06, low + 1.04)],
        0.006,
        "#4a4c4b",
        4,
        False,
    )
    # the cutout: a leaning grey porcelain body and the fuse tube before it
    top, foot = (0.21, -0.72, ARM_Z + 0.0), (0.25, -0.72, ARM_Z - 0.3)
    spine = [tuple(a + (b - a) * i / 6 for a, b in zip(top, foot, strict=True)) for i in range(7)]
    rod(s, spine, [0.028, 0.045, 0.028, 0.045, 0.028, 0.045, 0.028], "#8d857e", 6)
    rod(s, [(0.3, -0.72, ARM_Z + 0.01), (0.33, -0.72, ARM_Z - 0.32)], 0.013, "#8a5a3c", 5)
    for a, b in ((top, (0.32, -0.72, ARM_Z + 0.03)), (foot, (0.34, -0.72, ARM_Z - 0.32))):
        rod(s, [a, b], 0.014, STEEL, 4)
    # low-voltage bushings on the can's side, and their leads to the neutral's rack
    for i, dy in enumerate((-0.1, 0.0, 0.1)):
        x = -math.sqrt(r * r - dy * dy)
        rod(s, [(x + 0.01, y + dy, low + 0.6), (x - 0.06, y + dy, low + 0.6)], 0.024, BROWN, 5)
        rod(
            s,
            [
                (x - 0.055, y + dy, low + 0.6),
                (x - 0.1, y + dy * 0.8, low + 0.38),
                (-0.18 - 0.02 * i, -0.08, low + 0.12),
                (-0.05, pole_r(low) + 0.09, NEUTRAL_Z - 0.02),
            ],
            0.01,
            "#343636",
            3,
            False,
        )


@prop("utility_pole_lamp", most=WIRE_SIZES, solid=(-0.16, -0.16, 0.16, 0.16, 11.9), reach=420)
def utility_pole_lamp(s, lod):
    """The utility pole with a street lamp: a curved aluminium bracket of 2.5 m toward +y (across
    the wires) and an LED head at 8.5 m."""
    wood_pole(s, lod)
    z = 7.9
    if lod < 2:
        block(
            s,
            (0, pole_r(z) + 0.012, z + 0.02),
            (0.1, 0.03, 0.34),
            shade(ALUMINIUM, 0.9),
            0.008 if lod == 0 else 0,
        )
    with s.move(0, pole_r(z) - 0.02, z, turn=90):
        lamp_arm(s, 2.5, 0.62, lod)


# ---- signals ----
SECTION, HALF = 1.06 / 3, 0.17
BACK, DOOR, FACE, OUT = -0.07, 0.03, 0.07, 0.23


def octagon(x, z, half_y, half_z, cut):
    """A rectangle with cut corners across x, anticlockwise from +x."""
    a, b = half_y, half_z
    pts = [
        (a, -b + cut),
        (a, b - cut),
        (a - cut, b),
        (-a + cut, b),
        (-a, b - cut),
        (-a, -b + cut),
        (-a + cut, -b),
        (a - cut, -b),
    ]
    return [(x, y, z + h) for y, h in pts]


def visor(s, z, n, lod):
    """A cut-away visor round one lens: a black shell with a wall of 5 mm, open below."""
    r, wall = 0.153, 0.005
    outer, inner = [], []
    for i in range(n + 1):
        a = math.radians(-50 + 280 * i / n)
        reach = FACE + (OUT - FACE) * (0.42 + 0.58 * max(0, min(1, 0.5 + 0.75 * math.sin(a))))
        for row, q in ((outer, r), (inner, r - wall)):
            row.append([(x, q * math.cos(a), z + q * math.sin(a)) for x in (FACE - 0.002, reach)])
    s.loft([[p[0] for p in outer], [p[1] for p in outer]], "paint", BLACK, False, False)
    s.loft(
        [[p[1] for p in inner], [p[0] for p in inner]], "paint", shade(BLACK, 0.85), False, False
    )
    if lod == 0:
        s.loft(
            [[p[1] for p in outer], [p[1] for p in inner]], "paint", shade(BLACK, 1.3), False, False
        )


def lens_disc(s, z, colour, n, lod):
    """A round glass, a little domed."""
    q = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    rows = [
        [(FACE + dx, r * full(n) * y, z + r * full(n) * h) for y, h in q]
        for r, dx in (((0.142, 0.005), (0.08, 0.02)) if lod == 0 else ((0.142, 0.006),))
    ]
    if lod == 0:
        s.loft(rows, "paint", colour, caps=False)
    s.poly(rows[-1], "paint", colour)


def signal(s, lod, lit="green", plain=False, high=False):
    """A traffic light that faces +x, hung by the middle of its top; the `lit` lens is bright.
    `plain` and `high` choose the simpler forms that the mast's lights have from afar."""
    glass = [RED if lit == "red" else DARK_RED, DARK_AMBER, GREEN if lit == "green" else DARK_GREEN]
    if lod == 2:
        far_signal(s, lit, plain, high)
        return
    if lod == 1:
        side = octagon(0, -0.53, HALF, 0.53, 0.018)
        s.loft(
            [[(x, y, z) for _, y, z in side] for x in (BACK, DOOR, FACE)], "paint", [YELLOW, BLACK]
        )
    for i, colour in enumerate(glass):
        z = -SECTION * (i + 0.5)
        if lod == 0:
            size = ((BACK, 0.008), (DOOR, 0), (DOOR + 0.004, 0.004), (FACE, 0.008))
            rows = [octagon(x, z, HALF - k, SECTION / 2 - k * 0.6, 0.018) for x, k in size]
            s.loft(rows, "paint", [YELLOW, YELLOW, BLACK])
        visor(s, z, 8 if lod == 0 else 6, lod)
        lens_disc(s, z, colour, 14 if lod == 0 else 8, lod)


def far_signal(s, lit, plain, high):
    """The traffic light from afar: a yellow box whose black front has a tooth for each visor."""
    w, b, f = HALF, BACK, 0.05
    bright = {"red": 0, "green": 2}[lit]
    tones = ["#402523", "#41331f", "#243a32"]
    tones[bright] = {"red": "#ab3a2e", "green": "#33ab82"}[lit]
    box = [(b, w), (f, w), (f, -w), (b, -w)]
    rows = [[(x, -y, z) for x, y in box] for z in (-1.06, 0)]
    pts = rows[0] + rows[1]
    s.tris(pts, [(0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)], "paint", YELLOW)
    s.poly(rows[1], "paint", YELLOW)
    if plain:
        # one flat front in two parts, its lit red lens and the rest, and no underside
        for low, z, tone in ((-SECTION, 0, tones[0]), (-1.06, -SECTION, tones[1])):
            s.poly([(f, -w, low), (f, w, low), (f, w, z), (f, -w, z)], "paint", tone)
        return
    if high:
        # one wedge for the three visors, and no underside
        nose = [OUT - 0.02 - (OUT - 0.02 - f) * i / 3 for i in range(4)]
        for i, tone in enumerate(tones):
            z, low = -SECTION * i, -SECTION * (i + 1)
            a, c = nose[i], nose[i + 1]
            s.poly([(c, -w, low), (c, w, low), (a, w, z), (a, -w, z)], "paint", tone)
        a = nose[0]
        s.poly([(f, -w, 0), (a, -w, 0), (a, w, 0), (f, w, 0)], "paint", BLACK)
        s.poly([(f, w, -1.06), (f, w, 0), (a, w, 0)], "paint", BLACK)
        s.poly([(f, -w, -1.06), (a, -w, 0), (f, -w, 0)], "paint", BLACK)
        return
    s.poly(rows[0][::-1], "paint", YELLOW)
    for i, tone in enumerate(tones):
        z, low = -SECTION * i, -SECTION * (i + 1)
        nose = OUT - 0.02
        s.poly([(f, -w, low), (f, w, low), (nose, w, z), (nose, -w, z)], "paint", tone)
        s.poly([(f, -w, z), (nose, -w, z), (nose, w, z), (f, w, z)], "paint", BLACK)
        s.poly([(f, w, low), (f, w, z), (nose, w, z)], "paint", BLACK)
        s.poly([(f, -w, low), (nose, -w, z), (f, -w, z)], "paint", BLACK)


def hanger(s, x, z, lod):
    """The clamp and the short pipe that hold a signal under the mast arm; `z` the arm's middle."""
    top = z - 0.3
    rod(s, [(x, 0, top - 0.01), (x, 0, z)], 0.024, ZINC, (8, 4, 3)[lod], False)
    if lod == 0:
        r = arm_r(x) + 0.012
        rod(s, [(x - 0.05, 0, z), (x + 0.05, 0, z)], r, shade(ZINC, 0.88), 12)
        turned(
            s,
            [(0.055, top - 0.002), (0.055, top + 0.02), (0.028, top + 0.035)],
            shade(ZINC, 0.85),
            10,
            (x, 0),
        )
    return top


def arm_r(x):
    return 0.095 - 0.05 * x / 6


def button(s, x, lod):
    """A pedestrian's push button at 1.07 m and the small sign over it, facing +x."""
    if lod == 1:
        block(s, (x + 0.02, 0, 1.07), (0.06, 0.1, 0.15), "#c79a26")
        block(s, (x + 0.012, 0, 1.36), (0.012, 0.23, 0.3), PALE)
        for y, z, wide, high in ((0, 1.315, 0.16, 0.13), (0, 1.455, 0.13, 0.025)):
            b, h, f = wide / 2, high / 2, x + 0.026
            face = [(f, y - b, z - h), (f, y + b, z - h), (f, y + b, z + h), (f, y - b, z + h)]
            s.poly(face, "paint", "#4c4e4f" if high > 0.1 else BLACK)
        return
    block(s, (x + 0.018, 0, 1.07), (0.055, 0.1, 0.15), "#c79a26")
    with s.move(x + 0.045, 0, 1.06, pitch=90):
        turned(s, [(0.036, 0), (0.036, 0.008), (0.024, 0.02), (0, 0.024)], "#b4b7b7", 8)
    block(s, (x + 0.004, 0, 1.36), (0.03, 0.05, 0.2), ZINC)
    with s.move(x + 0.022, 0, 1.36):
        s.plate(
            [(-0.115, -0.15), (0.115, -0.15), (0.115, 0.15), (-0.115, 0.15)],
            0.004,
            "paint",
            "#dfdfd8",
            STEEL,
        )
        # a plain arrow and a bar in place of the words
        s.poly(
            [
                (0.007, y, z)
                for y, z in ((-0.07, 0.085), (0.03, 0.085), (0.03, 0.105), (-0.07, 0.105))
            ],
            "paint",
            BLACK,
        )
        s.poly(
            [(0.007, y, z) for y, z in ((0.03, 0.065), (0.075, 0.095), (0.03, 0.125))],
            "paint",
            BLACK,
        )
        s.poly(
            [
                (0.007, y, z)
                for y, z in ((-0.08, -0.11), (0.08, -0.11), (0.08, 0.02), (-0.08, 0.02))
            ],
            "paint",
            "#4c4e4f",
        )


def far_sign(s, x):
    """The front of the push button's sign from afar: its white and its dark in one tone."""
    a, b, low, high = -0.115, 0.115, 1.21, 1.51
    s.poly([(x, a, low), (x, b, low), (x, b, high), (x, a, high)], "paint", "#a9a9a5")


def walk_head(s, lod):
    """A pedestrian signal, 0.42 m square, that faces +x with its orange hand lit."""
    w = 0.21
    s.box((0, 0, 0), (0.17, 2 * w, 2 * w), "paint", YELLOW)
    if lod == 1:
        s.box((0.133, 0, 0), (0.1, 2 * w - 0.02, 2 * w - 0.02), "paint", BLACK)
        s.poly(
            [(0.188, y, z) for y, z in ((-0.13, -0.11), (0.0, -0.11), (0.0, 0.1), (-0.13, 0.1))],
            "paint",
            "#a3572a",
        )
        return
    # the open box of the visor: a frame round a sunk face
    square = lambda x, k: [(x, k, -k), (x, k, k), (x, -k, k), (x, -k, -k)]  # noqa: E731
    s.loft(
        [
            square(0.084, w - 0.008),
            square(0.2, w - 0.008),
            square(0.2, w - 0.018),
            square(0.1, w - 0.018),
        ],
        "paint",
        BLACK,
        (False, True),
    )
    with s.move(0.105, -0.075, -0.02):
        s.poly(
            [
                (0, y, z)
                for y, z in (
                    (-0.03, -0.1),
                    (0.03, -0.1),
                    (0.05, -0.04),
                    (0.05, 0.02),
                    (-0.05, 0.02),
                    (-0.05, -0.04),
                )
            ],
            "paint",
            HAND,
        )
        for i, high in enumerate((0.085, 0.11, 0.115, 0.095)):
            y = -0.0495 + 0.026 * i
            s.poly(
                [(0, y, 0.026), (0, y + 0.02, 0.026), (0, y + 0.02, high), (0, y, high)],
                "paint",
                HAND,
            )
        s.poly(
            [(0, y, z) for y, z in ((0.054, -0.04), (0.092, 0.02), (0.08, 0.034), (0.054, 0.004))],
            "paint",
            HAND,
        )
    for y in (0.055, 0.125):  # the countdown's two dark digits
        s.box((0.103, y, -0.02), (0.008, 0.05, 0.15), "paint", "#3a2c22")


@prop("signal_mast", most=(2400, 600, 90), solid=(-0.2, -0.2, 0.2, 0.2, 6.4), reach=420)
def signal_mast(s, lod):
    """A galvanised signal mast: a pole of 6.4 m, a tapered arm of 6 m at 6 m, two lights under the
    arm that leave 4.8 m free (the MUTCD asks 15 ft), one on the pole, a walk signal and its button.
    The street under the arm has green, so the light and the hand that face +x show stop."""
    rise = 0.035
    if lod == 2:
        turned(s, [(0.16, 0), (0.125, 6.4)], ZINC, 5)
        s.poly(ring(5, 0.125 * full(5), 6.4), "paint", ZINC)
        ends = [(0, 0, 6), (6, 0, 6 + 6 * rise)]
        rod(s, ends, [arm_r(0), arm_r(6)], ZINC, 3, (False, True))
        far_sign(s, 0.18)
    else:
        n = 16 if lod == 0 else 10
        cap = [(0.138, 6.362), (0.135, 6.385), (0, 6.42)] if lod == 0 else [(0, 6.42)]
        turned(s, [(0.16, 0.035), (0.126, 6.36), *cap], ZINC, n)
        block(s, (0, 0, 0.018), (0.46, 0.46, 0.035), shade(ZINC, 0.9), 0.015 if lod == 0 else 0)
        rod(
            s,
            [(0.1, 0, 6.0035), (6, 0, 6 + 6 * rise)],
            [arm_r(0.1), arm_r(6)],
            ZINC,
            12 if lod == 0 else 10,
            (False, True),
        )
        block(s, (0.15, 0, 6), (0.06, 0.3, 0.34), shade(ZINC, 0.92))
    if lod == 0:
        bolts(s, 0.18, 0.035, 0.022, 0.07)
        turned(s, [(0.178, 0.035), (0.16, 0.065)], shade(ZINC, 0.95), 16)
        block(s, (-0.156, 0, 0.5), (0.02, 0.12, 0.2), shade(ZINC, 0.88))
        block(s, (0.195, 0, 6), (0.03, 0.24, 0.26), shade(ZINC, 0.88))
        for y in (-0.08, 0.08):
            for z in (5.91, 6.09):
                rod(s, [(0.2, y, z), (0.226, y, z)], 0.017, shade(ZINC, 0.75), 6)
    for x, turn in ((3.3, -90), (5.6, 90)):
        top = hanger(s, x, 6 + x * rise, lod)
        with s.move(x, 0, top, turn=turn):
            signal(s, lod, high=True)
    if lod < 2:
        for z in (4.32, 3.12) if lod == 0 else (4.22, 3.2):
            rod(s, [(0.1, 0, z), (0.34, 0, z)], 0.024, ZINC, 8 if lod == 0 else 4, False)
            if lod == 0:
                rod(s, [(0.34, 0, z), (0.34, 0, 4.24 if z > 4 else 3.2)], 0.024, ZINC, 8)
                turned(
                    s,
                    [(0.13, z - 0.04), (0.158, z - 0.038), (0.158, z + 0.038), (0.13, z + 0.04)],
                    shade(ZINC, 0.88),
                    12,
                )
    with s.move(0.34, 0, 4.24):
        signal(s, lod, "red", plain=True)
    walk = (0.03, -0.44, 2.6)
    if lod == 2:
        far_walk(s, walk)
        return
    with s.move(*walk):
        walk_head(s, lod)
    for z in (2.5, 2.7):
        rod(s, [(0, -0.12, z), (0, -0.25, z)], 0.022, ZINC, 8 if lod == 0 else 3, False)
    button(s, 0.155, lod)


@prop("signal_mast_black", most=(2400, 600, 90), solid=(-0.2, -0.2, 0.2, 0.2, 6.4), reach=420)
def signal_mast_black(s, lod):
    """The same in black, housings too, as on Bloomfield Avenue and Glenwood Avenue."""
    was = ZINC, YELLOW
    try:
        globals().update(ZINC="#2b2d2f", YELLOW="#232527")
        signal_mast(s, lod)
    finally:
        globals().update(ZINC=was[0], YELLOW=was[1])


def far_walk(s, at):
    """The walk signal from afar: a box without its underside or its top's far half."""
    x, y, z = at
    a, b, w = x - 0.085, x + 0.17, 0.21
    p = [(a, y - w, z - w), (b, y - w, z - w), (b, y + w, z - w), (a, y + w, z - w)]
    p += [(i, j, z + w) for i, j, _ in p]
    s.tris(
        p,
        [(0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)],
        "paint",
        ["#80632a"] * 4 + [YELLOW] * 2,
    )
    s.poly([p[1], p[2], p[6], p[5]], "paint", "#4a3022")


@prop("signal_mast_grey", most=(2400, 600, 90), solid=(-0.2, -0.2, 0.2, 0.2, 6.4), reach=420)
def signal_mast_grey(s, lod):
    """The mast in grey with black housings, as at Liberty Street and Montgomery Street."""
    was = YELLOW
    try:
        globals().update(YELLOW="#232527")
        signal_mast(s, lod)
    finally:
        globals().update(YELLOW=was)


@prop("lamp_cobra_banner", most=WIRE_SIZES, solid=(-0.17, -0.17, 0.17, 0.17, 8.5), reach=420)
def lamp_cobra_banner(s, lod):
    """The street lamp with a dark banner over the walk, as along Bloomfield Avenue."""
    lamp_cobra(s, lod)
    x0, x1, z0, z1 = -0.85, -0.12, 3.6, 5.2
    for side in (1, -1):
        for a, b, c in ((z0, z0 + 0.5, "#c9a24a"), (z0 + 0.5, z1, "#5a1f2b")):
            q = [(x0, 0.004 * side, a), (x1, 0.004 * side, a), (x1, 0.004 * side, b)]
            q.append((x0, 0.004 * side, b))
            s.poly(q if side < 0 else q[::-1], "paint", c)
    if lod < 2:
        for z in (z0, z1):
            rod(s, [(-0.05, 0, z), (x0, 0, z)], 0.014, ALUMINIUM, 4)


# ---- flashing lights ----
def beacon(s, lod, rows):
    """One signal head with lenses on four sides, its middle at 0: red to +x and -x, yellow to +y
    and -y. `rows`: how many lenses stand one over the other."""
    half, high = 0.17, SECTION * rows / 2
    amber = "#ffd75e"
    s.box((0, 0, 0), (2 * half, 2 * half, 2 * high), "paint", YELLOW, 0.015 if lod == 0 else 0)
    for k in range(4):
        with s.move(turn=90 * k):
            for i in range(rows):
                z, lit = high - SECTION * (i + 0.5), RED if k % 2 == 0 else amber
                if lod == 2:
                    o = [(half + 0.02, y, z + h) for y, h in ((-0.1, -0.1), (0.1, -0.1), (0.1, 0.1),
                                                              (-0.1, 0.1))]  # fmt: skip
                    s.poly(o, "paint", lit)
                    continue
                with s.move(half - FACE, 0, 0):
                    visor(s, z, 8 if lod == 0 else 6, lod)
                    lens_disc(s, z, lit, 14 if lod == 0 else 8, lod)


BEACON = (3400, 1300, 60)


def beacon_hung(s, lod, rows, stem):
    """The head with its middle 5.5 m over the road, on a pipe that goes up to `stem`."""
    with s.move(0, 0, 5.5):
        beacon(s, lod, rows)
    foot = 5.5 + SECTION * rows / 2 - 0.02
    rod(s, [(0, 0, foot), (0, 0, stem)], 0.024, ZINC, (8, 4, 3)[lod], False)


@prop("beacon_head", most=BEACON, reach=320)
def beacon_head(s, lod):
    """A flashing light, shown lit: one lens on each side, red to +x and -x, yellow to +y and -y. As
    at Park Avenue and State Street, seen in October 2026. UNVERIFIED: its sizes."""
    beacon_hung(s, lod, 1, 6.62)


@prop("beacon_head_two", most=(6400, 2400, 80), reach=320)
def beacon_head_two(s, lod):
    """The same with two lenses one over the other on each side, as at Park Street and State Street
    (2018)."""
    beacon_hung(s, lod, 2, 6.62)


@prop("beacon_mast", most=(1500, 500, 60), solid=(-0.17, -0.17, 0.17, 0.17, 6.6), reach=420)
def beacon_mast(s, lod):
    """The grey aluminium pole of a flashing light, with a long curved arm to +x whose end lies 7 m
    out and 6.6 m up, over a beacon_head. UNVERIFIED: its sizes."""
    n = (16, 10, 5)[lod]
    turned(s, [(0.11, 0.0), (0.09, 4.6)], ALUMINIUM, n)
    path = [
        (0, 0, 4.55),
        (0.06, 0, 5.1),
        (0.4, 0, 5.75),
        (1.2, 0, 6.2),
        (3.2, 0, 6.5),
        (7.05, 0, 6.6),
    ]
    path = path if lod < 2 else [path[0], path[2], path[5]]
    r = [0.09 - 0.05 * p[0] / 7 for p in path]
    rod(s, path, r, ALUMINIUM, (12, 8, 3)[lod], (False, True))
    if lod < 2:
        block(s, (0, 0, 0.015), (0.36, 0.36, 0.03), shade(ALUMINIUM, 0.9), 0.012 if lod == 0 else 0)
    if lod == 0:
        bolts(s, 0.14, 0.03)
