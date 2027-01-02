"""The roof over the pumps of the fuel station on Bloomfield Avenue, a CITGO on 30 December 2026:
a white canopy of panels with the name toward the avenue's west, a grey wedge with the name over
the avenue, and one tall sign at the corner: the brand, the shop, four price rows. The names
stand in plain letters, without the companies' marks and colours. Outline and height are the
scan's, the sign's place is the 2020 aerial's. UNVERIFIED: how deep the edge is, the columns'
places, the pumps, the sign's measures."""

import looks
from facade import Wall
from letters import write
from shapely.geometry import Polygon

ID = "s-152_-160"
FOOT, U = (-157.38, -168.36), (0.8802, 0.4746)  # the south-west corner, along the long side
LONG, WIDE, TOP, EDGE = 17.4, 9.4, 4.5, 0.75
PYLON = (-137.4, -170.2)
BRAND, SHOP = "CITGO", "7-ELEVEN"  # another brand: change it here
MATS = {
    "white": looks.paint("#e6e5e0", "metal"),
    "slate": looks.paint("#4a4d50", "metal"),
    "ink": looks.paint("#26292c"),
    "led red": looks.paint("#ff3b30"),
    "led green": looks.paint("#35e05a"),
    "grey": looks.paint("#8b8f92", "metal"),
    "dark": looks.paint("#2b2e31", "metal"),
    "curb": looks.material("concrete", "#b9b5ab"),
}


def spot(s, t):
    return FOOT[0] + U[0] * s - U[1] * t, FOOT[1] + U[1] * s + U[0] * t


def footprint():
    """Nothing: the yard goes on under the canopy."""
    return Polygon()


def build(m, p):
    low = next(b["low"] for b in p.d["buildings"] if b["id"] == ID)
    mid, half, top = spot(LONG / 2, WIDE / 2), (LONG / 2, WIDE / 2), low + TOP
    m.box(mid, U, half, top - EDGE, top, MATS["white"], bottom=True)
    signs(m, top)
    with m.inferred():
        for s in (4.4, 13.0):
            for t in (2.4, 7.0):
                ground = p.z(*spot(s, t))
                m.box(spot(s, t), U, (0.17, 0.17), ground - 0.2, top - EDGE, MATS["grey"])
        for t in (2.4, 7.0):  # an island with two pumps between the columns
            at = spot(8.7, t)
            ground = p.z(*at)
            m.box(at, U, (3.6, 0.55), ground - 0.2, ground + 0.16, MATS["curb"])
            for s in (7.0, 10.4):
                c = spot(s, t)
                m.box(c, U, (0.42, 0.26), ground + 0.1, ground + 1.75, MATS["white"])
                m.box(c, U, (0.3, 0.275), ground + 1.05, ground + 1.55, MATS["dark"], bottom=True)
                m.box(c, U, (0.46, 0.29), ground + 1.75, ground + 2.0, MATS["slate"], bottom=True)
        ground = p.z(*PYLON)
        for e in (-0.52, 0.52):
            post = PYLON[0] + U[0] * e, PYLON[1] + U[1] * e
            m.box(post, U, (0.09, 0.09), ground - 0.2, ground + 2.3, MATS["grey"])
        m.box(PYLON, U, (0.72, 0.16), ground + 2.2, ground + 7.0, MATS["grey"], bottom=True)
        for way in (1, -1):
            u = U[0] * way, U[1] * way
            c = PYLON[0] + u[1] * 0.17, PYLON[1] - u[0] * 0.17
            ends = [(c[0] + u[0] * e, c[1] + u[1] * e) for e in (-0.72, 0.72)]
            tall_sign(Wall(m, *ends, MATS), ground + 2.2)


def signs(m, top):
    """The name on the canopy's edge: dark to the north-west, white on a wedge over the avenue."""
    w = Wall(m, spot(LONG, WIDE), spot(0, WIDE), MATS)
    write(w, BRAND, 0.42, 3.9, top - EDGE + 0.16, "ink", 0.03)
    w = Wall(m, spot(LONG, 0), spot(LONG, WIDE), MATS)
    ring = [(0, top - EDGE), (5.0, top - EDGE), (6.6, top), (0, top)]
    m.poly([w.at(s, z, 0.02) for s, z in ring], MATS["slate"])
    write(w, BRAND, 0.42, 2.4, top - EDGE + 0.16, "white", 0.04)


def tall_sign(w, z):
    """Four price rows (every segment lit: no real price), the shop, the brand."""
    mid = w.len / 2
    w.flat(0.06, w.len - 0.06, z + 0.06, z + 1.55, "slate", 0.01)
    for k, led in enumerate(("led green", "led green", "led red", "led red")):
        low = z + 0.14 + 0.36 * k
        w.flat(0.12, 0.8, low, low + 0.28, "dark", 0.02)
        write(w, "8.88", 0.22, 0.46, low + 0.03, led, 0.03)
    w.flat(0.06, w.len - 0.06, z + 1.63, z + 3.05, "white", 0.01)
    write(w, SHOP, 0.165, mid, z + 2.26, "ink", 0.02)
    w.flat(0.06, w.len - 0.06, z + 3.13, z + 4.72, "white", 0.01)
    write(w, BRAND, 0.27, mid, z + 3.78, "ink", 0.02)
