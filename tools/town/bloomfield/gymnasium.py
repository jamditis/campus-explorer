"""Bloomfield's gymnasium: a high brick hall with a flat roof and a low wing along its east side.

Places and heights are from the 2023 scan and the 2020 aerial. The sides to Liberty Street and
Oakland Avenue, the windows, the steps and the ramp's wall with their red rails, the shrubs and the
evergreen at the corner are as seen in the street (October 2016 to November 2024); the low wing's
windows and doors, the machines on its roof, the fence and the white vans of the car park as seen
from the air. UNVERIFIED: the fifth window on Oakland Avenue and the third on Liberty Street, the
sizes of the windows and of the low block at the south end, the wing's side to the car park from
the ground.
"""

import math

import garden
import windows
from collegehall import BLACK, MATS, STEP
from facade import Wall
from houseparts import rod
from library import flat
from looks import material
from quad import LOW, Frame
from shapely.ops import unary_union

ID = "786603381"
WIDE, WING, LONG = 21.4, 27.25, 37.8
ROOF, EAST, TOP = 47.2, 47.6, 48.1  # the hall's roof falls to the west
LANDING = (22.9, 27.2, LONG - 0.05, 40.4)
DOOR = 40.3
MACHINES = [(22.9, 25.7, 25.2, 29.2, 47.95), (23.4, 26.3, 20.1, 22.0, 46.1),
            (23.2, 25.7, 12.1, 16.1, 48.0), (22.0, 23.0, 24.6, 29.8, 45.9),
            (22.0, 23.3, 11.6, 16.8, 45.9)]  # fmt: skip

BLOCK = (5.6, 10.2, -1.9, 0.05, 42.3)  # the low block at the south end
RAMP = (10.4, 22.95, 38.5, 40.1)  # west, east, south, north
RAILS = (0.45, 0.95)  # heights over the floor

PALE = ("plaster", "trim_d6d2c8", "#d6d2c8")  # thin stone round the windows
PANEL = ("plaster", "trim_c3c6c5", "#c3c6c5")
COPING = ("concrete", "trim_98958d", "#98958d")
FOOT = ("plaster", "wall_c8c3b8", "#c8c3b8")  # the wing's base
DOORS = ("metal", "trim_f1f0ea", "#f1f0ea")
RAMPART = ("concrete", "trim_a7a8a5", "#a7a8a5")
UNIT, GRILLE = ("metal", "duct_cdc6b4", "#cdc6b4"), ("metal", "trim_4a4d4d", "#4a4d4d")
DUCT = ("metal", "duct_b9bab4", "#b9bab4")
RED = ("metal", "trim_a8282c", "#a8282c")
LOOK = {
    **MATS,
    "wall": material("brick", "#8a5648"),
    "sash": PALE,
    "trim": PALE,
    "coping": COPING,
    "base": FOOT,
    "door": DOORS,
    "panel": PANEL,
}
HIGH = (43.35, 46.35)  # foot and head of the hall's windows
FENCE = ((358.6, -151.0), (356.1, -179.6))  # chain link along the car park's east edge
VANS = [(356.9, -156.4), (356.2, -163.0), (355.8, -169.6), (355.2, -176.2)]  # on the aerial


def frame(m=None):
    return Frame(m, (310.45, -189.02), -4.81)


def footprint():
    f = frame()
    e0, e1, n0, n1 = LANDING
    parts = [(0, WING, 0, LONG), (e0, e1, n0, n1 + 0.9), BLOCK[:4], RAMP]
    return unary_union([f.ring(flat(*q)) for q in parts]).buffer(0)


def plaza():
    f = frame()  # the walk from the foot of the ramp to the sidewalk
    return f.ring(flat(8.6, 10.45, 38.5, 45.6))


def wall(f, a, b, z0, z1, top, high=(), small=(), step=0.0):
    """A brick wall with a thin coping of dull stone; `high`: the middles of the hall's windows,
    `small`: other windows; `step`: metres at its far end where the coping lies higher."""
    w = Wall(f.m, f.at(*a), f.at(*b), LOOK)
    foot, head = HIGH
    holes = [(s - 1.1, s + 1.1, foot, head) for s in high]
    windows.row(w, z0, z1, [], (), wall="wall") if not (holes or small) else None
    s = 0.0
    for q in sorted([*holes, *small]):
        w.flat(s, q[0], z0, z1, "wall")
        w.flat(q[0], q[1], z0, q[2], "wall")
        w.flat(q[0], q[1], q[3], z1, "wall")
        s = q[1]
    if s:
        w.flat(s, w.len, z0, z1, "wall")
        w.mats = {**windows.MATS, **w.mats}
    for q in small:
        windows.window(w, q, 2, 1, False)
    for a0, b0, c, d in holes:  # shut with plain panels, a dark band of glass at the top
        windows.reveal(w, a0, b0, c, d, 0.14, "trim")
        w.flat(a0, b0, c, d - 0.62, "panel", -0.1)
        w.flat(a0, b0, d - 0.62, d, "glass", -0.12)
        for k in (1, 2):
            t = a0 + (b0 - a0) * k / 3
            w.flat(t - 0.025, t + 0.025, c, d, "trim", -0.09)
        w.slab(a0, b0, d - 0.66, d - 0.6, -0.05, "trim", back=-0.12)
        for p, q, y, z in ((a0 - 0.13, a0, c - 0.12, d + 0.12), (b0, b0 + 0.13, c - 0.12, d + 0.12),
                           (a0, b0, d, d + 0.12), (a0, b0, c - 0.12, c)):  # fmt: skip
            w.slab(p, q, y, z, 0.035, "trim")
    w.flat(0, w.len, z1, top - 0.12, "wall")
    w.slab(0, w.len - step, top - 0.12, top, 0.05, "coping", -0.35)
    if step:
        w.slab(w.len - step, w.len, top - 0.12, top + 0.2, 0.0, "wall", -0.3)
        w.slab(w.len - step, w.len, top + 0.2, top + 0.32, 0.05, "coping", -0.35)
    return w


def build(m, p):
    f = frame(m)
    sw, se, ne, nw = flat(0, WIDE, 0, LONG)
    wall(f, ne, nw, LOW, ROOF, TOP, high=(WIDE - 15.2, WIDE - 9.6, WIDE - 4.0))
    wall(f, nw, sw, LOW, ROOF, TOP, high=(4.6, 10.2, 15.8, 21.4, 27.0),
         small=[(33.4, 34.3, 40.9, 41.5)], step=8.6)  # fmt: skip
    wall(f, sw, se, LOW, ROOF, TOP, small=[(1.6, 2.5, 45.2, 46.0), (12.6, 13.5, 40.7, 41.3)])
    with f.m.inferred():
        wall(f, se, ne, 44.4, ROOF, TOP)
    west = ROOF + 0.05
    f.face([(0, 0, west), (WIDE, 0, EAST), (WIDE, LONG, EAST), (0, LONG, west)], BLACK)
    machine(f, 9.9, 11.4, 2.6, 5.3, 47.4, 49.0)
    wing(f, p)
    block(f)
    e0, e1, n0, n1 = LANDING
    f.solid(e0, e1, n0, n1, LOW, DOOR, RAMPART)
    low = p.z(*f.at((e0 + e1) / 2, n1 + 1.2))
    for k in range(1, 4):
        n = n1 + 0.3 * (k - 1)
        f.solid(e0, e1, n - 0.05, n + 0.3, LOW, DOOR - k * (DOOR - low) / 4, STEP)
    foot = n1 + 0.9
    for e in (e0 + 0.05, (e0 + e1) / 2, e1 - 0.05):  # red rails beside and between the steps
        rail(f, (e, n1, DOOR), (e, foot, low), 1)
    rail(f, (e1 - 0.05, n0 + 0.1, DOOR), (e1 - 0.05, n1, DOOR), 2)
    ramp(f, p)


def wing(f, p):
    """The low wing: a row of small windows and a white door with steps on the car park's side, a
    white double door to the landing, machines on its roof."""
    sw, se, ne, nw = flat(WIDE, WING, 0, LONG)
    w = wall(f, ne, nw, LOW, 44.45, 44.95)
    door(w, 3.0, 1.9, DOOR + 0.02, 2)
    wall(f, sw, se, LOW, 44.45, 44.95)
    half, mid = 0.5, LONG / 2
    row = [mid + d for d in (-15.4, -12.1, -8.8, -5.5, -2.7, 2.7, 5.5, 8.8, 12.1, 15.4)]
    w = wall(f, se, ne, LOW, 44.45, 44.95, small=[(s - half, s + half, 42.3, 43.15) for s in row])
    floor, ground = 40.45, lambda out: p.z(*w.at(mid, 0, out)[:2])
    for a, b in ((0, mid - 0.6), (mid + 0.6, w.len)):
        w.slab(a, b, LOW, 40.55, 0.04, "base")
    door(w, mid, 1.0, floor, 1)
    low = ground(2.4)
    count = max(2, math.ceil((floor - low) / 0.18))
    w.slab(mid - 0.8, mid + 0.8, LOW, floor, 1.1, "base", under=False)
    for k in range(1, count):
        w.slab(mid - 0.8, mid + 0.8, LOW, floor - (floor - low) * k / count, 1.1 + 0.28 * k, "base",
               back=1.1, under=False)  # fmt: skip
    f.flats([(WIDE, WING, 0, LONG)], 44.45, BLACK)
    for *area, top in MACHINES[:3]:
        machine(f, *area, 44.45, top)
    for *area, top in MACHINES[3:]:
        f.solid(*area, 44.75, top, DUCT, True)
        for n in area[2:]:
            q = n + (0.2 if n == area[2] else -0.2)
            f.solid(area[0] + 0.2, area[1] - 0.2, q - 0.05, q + 0.05, 44.4, 44.8, GRILLE)
    f.solid(23.9, 24.6, 16.1, 25.2, 44.8, 45.35, DUCT, True)  # from one machine to the next
    for n in (17.6, 20.6, 23.6):
        f.solid(24.0, 24.5, n - 0.05, n + 0.05, 44.4, 44.85, GRILLE)


def door(w, s, wide, foot, leaves):
    """White metal doors in a white frame, a small window in each leaf."""
    w.slab(s - wide / 2 - 0.1, s + wide / 2 + 0.1, foot, foot + 2.3, 0.03, "door")
    leaf = wide / leaves
    for k in range(leaves):
        a = s - wide / 2 + leaf * k
        w.slab(a + 0.02, a + leaf - 0.02, foot + 0.02, foot + 2.18, 0.06, "door", back=0.03)
        c = a + leaf / 2
        w.flat(c - 0.12, c + 0.12, foot + 1.25, foot + 1.85, "glass", 0.065)
        grip = a + (leaf - 0.14 if k == 0 else 0.1)
        w.slab(grip, grip + 0.04, foot + 0.9, foot + 1.15, 0.12, "coping", back=0.06)


def machine(f, e0, e1, n0, n1, roof, top):
    """A beige grey machine on a frame over the roof: grilles in its sides, fans in its top."""
    low = roof + 0.35
    f.solid(e0, e1, n0, n1, low, top, UNIT, True)
    for e in (e0 + 0.08, e1 - 0.08):
        for n in (n0 + 0.08, n1 - 0.08):
            f.solid(e - 0.06, e + 0.06, n - 0.06, n + 0.06, roof - 0.05, low, GRILLE)
    for a, b in (((e1, n0), (e1, n1)), ((e0, n1), (e0, n0)), ((e1, n1), (e0, n1))):
        w = Wall(f.m, f.at(*a), f.at(*b), {"dark": GRILLE, "unit": UNIT})
        s0, s1, z0, z1 = 0.25, w.len * 0.62, low + 0.2, top - 0.25
        w.flat(s0, s1, z0, z1, "dark", 0.01)
        for k in range(1, n := max(3, round((z1 - z0) / 0.2))):
            z = z0 + (z1 - z0) * k / n
            w.flat(s0, s1, z - 0.03, z + 0.03, "unit", 0.02)
        w.flat(w.len * 0.7, w.len - 0.15, z0, z1, "dark", 0.01)
        w.flat(w.len * 0.7 + 0.04, w.len - 0.19, z0 + 0.04, z1 - 0.04, "unit", 0.02)
    count = max(1, round((n1 - n0) / 1.4))
    for k in range(count):
        c = f.at((e0 + e1) / 2, n0 + (n1 - n0) * (k + 0.5) / count)
        r = min(0.52, (e1 - e0) * 0.32)
        ring = [(c[0] + r * math.cos(math.pi * i / 5), c[1] + r * math.sin(math.pi * i / 5))
                for i in range(10)]  # fmt: skip
        f.m.prism(ring, top, top + 0.12, GRILLE)


def rail(f, a, b, count):
    """Two red bars from a to b, a post at each end and `count` - 1 between."""
    for up in RAILS:
        rod(f, (*a[:2], a[2] + up), (*b[:2], b[2] + up), 0.025, RED)
    for k in range(count + 1):
        e, n, z = (a[i] + (b[i] - a[i]) * k / count for i in range(3))
        f.solid(e - 0.03, e + 0.03, n - 0.03, n + 0.03, z - 0.3, z + RAILS[1] + 0.02, RED)


def ramp(f, p):
    """The long ramp behind a wall of grey concrete, red rails on the wall and before it."""
    e0, e1, n0, n1 = RAMP
    low = p.z(*f.at(e0, (n0 + n1) / 2)) + 0.03
    f.face([(e0, n0, low), (e1, n0, DOOR), (e1, n1, DOOR), (e0, n1, low)], STEP)
    f.face([(e0, n0, LOW), (e1, n0, LOW), (e1, n0, DOOR), (e0, n0, low)], RAMPART, (0, -1, 0))
    a, b, wide = low + 0.75, DOOR + 0.35, 0.2
    for n, way in ((n1 - wide, -1), (n1, 1)):
        f.face([(e0, n, LOW), (e1, n, LOW), (e1, n, b), (e0, n, a)], RAMPART, (0, way, 0))
    f.face([(e0, n1 - wide, a), (e1, n1 - wide, b), (e1, n1, b), (e0, n1, a)], RAMPART)
    for e, z, way in ((e0, a, -1), (e1, b, 1)):
        f.face([(e, n1 - wide, LOW), (e, n1, LOW), (e, n1, z), (e, n1 - wide, z)], RAMPART,
               (way, 0, 0))  # fmt: skip
    rail(f, (e0 + 0.05, n1 - 0.1, a - 0.35), (e1, n1 - 0.1, b - 0.35), 8)
    rail(f, (e0 + 0.05, n0 + 0.07, low), (e1, n0 + 0.07, DOOR), 8)
    front = [(e, n1 + 0.45, p.z(*f.at(e, n1 + 0.45))) for e in (e0 + 0.05, e1 - 0.4)]
    rail(f, *front, 7)


def block(f):
    e0, e1, n0, n1, top = BLOCK
    sw, se, ne, nw = flat(e0, e1, n0, n1)
    wall(f, nw, sw, LOW, top - 0.3, top, small=[(0.6, 1.4, 40.9, 41.5)])
    with f.m.inferred():
        wall(f, sw, se, LOW, top - 0.3, top)
        wall(f, se, ne, LOW, top - 0.3, top)
    f.flats([(e0, e1, n0, n1)], top - 0.25, BLACK)


# round shrubs along Oakland Avenue: n, before the wall, radius, height
SHRUBS = [(1.6, 1.0, 0.75, 1.3), (4.1, 1.2, 0.95, 1.6), (6.0, 0.9, 0.5, 0.8), (9.2, 1.1, 0.8, 1.4),
          (12.4, 1.0, 0.6, 1.0), (13.9, 1.3, 0.9, 1.5), (17.6, 1.0, 0.7, 1.2),
          (20.8, 1.2, 1.0, 1.7), (23.0, 0.9, 0.55, 0.9), (26.2, 1.1, 0.8, 1.3)]  # fmt: skip


def surround(m, p):
    """Shrubs at the walls to the streets, the broad evergreen and the great clipped bush at the
    corner, the fence and the college's vans at the car park."""
    f, kinds = frame(m), p.d["kinds"]
    at = f.at(-5.0, 33.6)
    p.d["trees"] = [t for t in p.d["trees"]
                    if all(math.dist(t[:2], q) > 3.0 for q in (at, f.at(-6.2, 28.6)))]  # fmt: skip
    if "WhitePine" in kinds:  # loose, as wide as high
        p.d["trees"].append([*at, 9.6, 4.7, kinds.index("WhitePine")])
    bush = f.at(-3.6, 29.2)
    garden.bush(m, bush, p.z(*bush) - 0.1, 2.1, 3.3)
    for n, out, r, high in SHRUBS:
        c = f.at(-out, n)
        garden.bush(m, c, p.z(*c) - 0.05, r, high)
    rounded(m, f.at(0.6, 38.75), f.at(8.4, 38.75), p.z, 0.85, 1.9)
    (x0, y0), (x1, y1) = FENCE
    long, props = math.dist(*FENCE), getattr(p, "props", None)
    u = ((x1 - x0) / long, (y1 - y0) / long)
    turn = math.atan2(u[1], u[0]) - math.pi / 2
    for k in range(int(long / 2.4)) if props else ():
        d = 1.2 + 2.4 * k
        props.put("fence_chain", x0 + u[0] * d, y0 + u[1] * d, turn, always=True)
    for k, (x, y) in enumerate(VANS) if props else ():
        props.car(x, y, math.atan2(u[1], u[0]), "gymnasium", k, kind="car_van")


def rounded(m, a, b, z, half, high):
    """A thick hedge with a round top from a to b on the ground z(x, y)."""
    u = garden.along(a, b)
    v, count = (-u[1], u[0]), max(2, round(math.dist(a, b) / 1.3))
    rows = []
    for k in range(count + 1):
        c = tuple(a[i] + (b[i] - a[i]) * k / count for i in (0, 1))
        size = (0.72 if k in (0, count) else 1.0) * (1 + 0.05 * math.sin(k * 2.3))
        low = z(*c)
        rows.append([(c[0] + v[0] * half * size * s, c[1] + v[1] * half * size * s,
                      low - 0.1 + (high * size + 0.1) * h)
                     for s, h in ((-0.9, 0), (-1, 0.55), (-0.72, 0.86), (0, 1), (0.72, 0.86),
                                  (1, 0.55), (0.9, 0))])  # fmt: skip
    for p, q in zip(rows, rows[1:], strict=False):
        for i in range(6):
            m.poly([p[i], q[i], q[i + 1], p[i + 1]], garden.HEDGE)
    m.poly(rows[0], garden.HEDGE)
    m.poly(rows[-1][::-1], garden.HEDGE)
