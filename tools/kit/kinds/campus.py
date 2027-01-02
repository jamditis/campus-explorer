"""The lamps of Montclair State's own walks that its model lacks (tools/places/campus_props.json)."""

from kinds.poles import STEEL, block, bolts, rod, turned
from shape import prop, shade

BLACK, BRONZE = "#1b1c1e", "#2b2927"
LENS, GLOBE = "#e9e6d8", "#eef0ee"


@prop("lamp_campus", most=(700, 420, 60), solid=(-0.17, -0.17, 0.17, 0.17, 4.0), reach=380)
def lamp_campus(s, lod):
    """The campus's walk lamp, as blender/scripted/furniture.py post_lamp makes it: a black post
    of 4.6 m with a round pedestal and a white acorn globe."""
    high, n = 4.6, (14, 9, 4)[lod]
    foot = [(0.23, 0), (0.23, 0.05), (0.17, 0.1), (0.13, 0.24), (0.11, 0.36), (0.11, 1.12)]
    neck = [(0.135, 1.15), (0.135, 1.22), (0.08, 1.3), (0.055, 1.42), (0.042, high - 0.92)]
    cup = [
        (0.07, high - 0.9),
        (0.07, high - 0.85),
        (0.05, high - 0.8),
        (0.08, high - 0.7),
        (0.13, high - 0.58),
        (0.13, high - 0.54),
    ]
    globe = [
        (0.12, high - 0.56),
        (0.165, high - 0.5),
        (0.195, high - 0.36),
        (0.185, high - 0.25),
        (0.14, high - 0.14),
        (0.06, high - 0.06),
    ]
    if lod == 2:
        turned(s, [foot[1], foot[4], neck[3], neck[4], cup[4]], BLACK, n)
        s.lathe([globe[0], globe[2], (0, high - 0.05)], "globe", GLOBE, n)
        return
    turned(s, foot + neck + cup, BLACK, n)
    s.lathe([*globe, (0, high - 0.05)], "globe", GLOBE, n)
    turned(s, [(0.035, high - 0.075), (0.025, high - 0.03), (0, high)], BLACK, 6)


@prop("lamp_box_double", most=(420, 200, 70), solid=(-0.1, -0.1, 0.1, 0.1, 4.2), reach=380)
def lamp_box_double(s, lod):
    """A dark square post of 4.7 m with a flat box head to each side, 1.7 m from end to end, its
    glass underneath: the lower terrace of the Student Center Quad."""
    block(s, (0, 0, 2.35), (0.125, 0.125, 4.7), BRONZE, 0.008 if lod == 0 else 0)
    if lod < 2:
        block(s, (0, 0, 0.012), (0.3, 0.3, 0.024), shade(BRONZE, 1.1))
        block(s, (0, 0, 4.71), (0.14, 0.14, 0.03), BRONZE)
    if lod == 0:
        bolts(s, 0.11, 0.02)
    for turn in (0, 180):
        with s.move(0, 0, 4.57, turn=turn):
            block(s, (0.16, 0, 0), (0.22, 0.09, 0.12), BRONZE)
            s.box((0.56, 0, 0), (0.58, 0.4, 0.17), "paint", BRONZE, 0.01 if lod == 0 else 0)
            x0, x1, y, z = 0.33, 0.79, 0.15, -0.087
            s.poly([(x0, -y, z), (x0, y, z), (x1, y, z), (x1, -y, z)], "lens", LENS)


def flood(s, lod, wide, high):
    """A floodlight that looks along +x and 40 degrees down, from its back at the origin."""
    with s.move(0, 0, 0, pitch=40):
        s.box((0.1, 0, 0), (0.2, wide, high), "paint", BRONZE, 0.02 if lod == 0 else 0)
        if lod == 0:  # the visor round its glass
            for side in (-1, 1):
                block(s, (0.22, side * (wide / 2 - 0.01), 0), (0.06, 0.02, high), BRONZE)
            block(s, (0.22, 0, high / 2 - 0.01), (0.06, wide, 0.02), BRONZE)
        y, z = wide / 2 - 0.04, high / 2 - 0.05
        s.poly([(0.204, -y, -z), (0.204, y, -z), (0.204, y, z), (0.204, -y, z)], "lens", LENS)


@prop("flood_on_pole", most=(260, 140, 40), reach=380)
def flood_on_pole(s, lod):
    """A large floodlight on a steel bracket, for a wooden pole that stands already (its axis at
    the origin): beside the long stair west of Blanton Hall."""
    if lod < 2:
        rod(s, [(0.05, 0, -0.5), (0.1, -0.55, -0.5)], 0.03, STEEL, 6)
        rod(s, [(0.1, -0.55, -0.5), (0.12, -0.55, -0.2)], 0.03, STEEL, 6)
        block(s, (0.12, 0, -1.9), (0.12, 0.2, 0.42), "#9a9c9a")  # the switch box under it
    with s.move(0.12, -0.55, 0.05):
        flood(s, lod, 0.55, 0.6)


@prop("flood_on_pole_two", most=(360, 200, 60), reach=380)
def flood_on_pole_two(s, lod):
    """Two smaller floodlights on one bracket across a wooden pole that stands already."""
    if lod < 2:
        rod(s, [(0.14, -0.55, -0.2), (0.14, 0.55, -0.2)], 0.025, STEEL, 6)
    for y in (-0.45, 0.45):
        with s.move(0.16, y, 0, turn=18 if y > 0 else -18):
            flood(s, lod, 0.36, 0.4)


@prop("lamp_disc", most=(420, 220, 60), solid=(-0.12, -0.12, 0.12, 0.12, 5.6), reach=420)
def lamp_disc(s, lod):
    """A grey post of 6 m with one broad round shade, 1.8 m wide, over its lamp: Lot 24. Only its
    shade and its shadow are known, from above; the rest is a guess."""
    n = (18, 12, 7)[lod]
    turned(s, [(0.09, 0), (0.06, 5.75)], "#8d9292", (10, 7, 4)[lod])
    turned(s, [(0.9, 5.72), (0.86, 5.82), (0.35, 5.98), (0, 6.02)], "#b9c2c0", n)
    s.lathe([(0.06, 5.66), (0.62, 5.71)], "lens", LENS, n)
    if lod < 2:  # the rim underneath, seen from below
        s.lathe([(0.62, 5.71), (0.9, 5.72)], "paint", "#aab2b0", n)
        block(s, (0, 0, 0.012), (0.34, 0.34, 0.024), "#8d9292")
