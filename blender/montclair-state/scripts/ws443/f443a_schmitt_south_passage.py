"""CHAIN: the open passage at Schmitt Hall's south end, under the glazed bridge to Finley Hall.

The model closed this place with a three-storey stucco neck under the main tile roof. Photos of December 1, 2026
(refs schmitt-hall/joe-20261201-*) show a one-storey glazed bridge on white square piers with a walk under it; the
NJ 2020 ortho shows its flat white roof and one walk running through, and the 2017 LiDAR puts that roof at 145.2 m,
6.6 m over the walk.

Local frame: n runs along the bridge from Finley (93.1) to Schmitt's south wall (99.2), u along the walk, eastward.
Read from the photos and UNVERIFIED: the soffit height, the pier places, the pane sizes, the door's place.
"""

import math

import bmesh
import bpy
from mathutils import Vector, geometry

TAG = "FCPASS"
CN, SN = 0.3945, 0.9189
D, M = bpy.data.objects, bpy.data.materials


def xyz(n, u, z):
    return Vector((n * CN + u * SN, n * SN - u * CN, z))


def nu(v):
    return v.x * CN + v.y * SN, v.x * SN - v.y * CN


WALLS, ROOF = "Schmitt Hall walls", "Schmitt Hall roof (LiDAR)"
TILES, TAILS = (
    "Schmitt Hall barrel tile eave course",
    "Schmitt Hall eave soffit + fascia + rafter tails",
)
TRIM = (
    "OK_Schmitt_punched_window_cast_stone_sills",
    "OK_Schmitt_punched_window_mullion_grids",
    "OM_Schmitt_sill_drip_grime",
)
INFILL = "ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED"
FINLEY = "Finley Hall walls (ws426 openings UNVERIFIED)"
JOINTS = "Footpath control + expansion joints (3h)"
MATS = {
    "white": "Wall_stucco_mission",
    "red": "QF_CCIS_red_frame_photo",
    "maroon": "WS321_link_spandrel_maroon_PH10",
    "glass": "WS322_link_glass_sky_reflective_PH10",
    "roof": "WS134_roof_membrane_white",
    "lamp": "WS327_passage_downlight_warm",
    "door": "WS321_Schmitt_door_grey_steel_PH10",
    "frame": "WS321_Schmitt_door_frame_dark_PH10",
    "sconce": "WS321_Schmitt_wall_light_PH10",
    "letters": "OI_Schmitt_lettering_dark_bronze",
    "base": "OI_Schmitt_pier_block_plinth_UNVERIFIED",
    "pipe": "OH_Schmitt_win_frame_red_brown",
    "brick": "WS134_cream_brick_modular_UV_UNVERIFIED",
    "walk": "WS4_Concrete_walk_broom_nogrid",
    "lawn": "Ground_ortho_grass",
}
missing = [o for o in (WALLS, ROOF, TILES, TAILS, *TRIM, INFILL, FINLEY, JOINTS) if o not in D]
missing += [m for m in MATS.values() if m not in M]
if missing:
    raise SystemExit(f"{TAG} missing {missing}")
report = []


def islands(bm):
    seen = set()
    for f0 in bm.faces:
        if f0 in seen:
            continue
        seen.add(f0)
        part, todo = [], [f0]
        while todo:
            f = todo.pop()
            part.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        yield part


def box_of(faces):
    vs = {v for f in faces for v in f.verts}
    ns, us = zip(*(nu(v.co) for v in vs), strict=True)
    zs = [v.co.z for v in vs]
    return min(ns), max(ns), min(us), max(us), min(zs), max(zs)


def edit(name, fn):
    bm = bmesh.new()
    bm.from_mesh(D[name].data)
    n0 = sum(len(f.verts) - 2 for f in bm.faces)
    fn(bm)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    n1 = sum(len(f.verts) - 2 for f in bm.faces)
    if n0 == n1:
        raise SystemExit(f"{TAG} nothing changed in {name}")
    bm.to_mesh(D[name].data)
    bm.free()
    report.append(n1 - n0)


def drop(bm, faces):
    bmesh.ops.delete(bm, geom=list(faces), context="FACES")


# ---- 1. Schmitt: the neck goes, the south pavilion gets its own closed south and east walls ----
A, B = Vector((-25.15, 118.91, 0)), Vector((-16.56, 115.04, 0))  # the south wall's ends
P, Q = Vector((-21.36, 117.28, 0)), Vector((-17.85, 115.59, 0))  # where the neck met it
S = Vector((-14.67, 119.41, 0))  # the east wall's far end
FOOT, TOP = 138.0, 149.06


def walls(bm):
    uv = bm.loops.layers.uv["facade"]

    def gone(f):
        n, u = nu(f.calc_center_median())
        return (n < 99.0 and -66.3 < u < -61.8) or (u > -61.0 and u < -60.2 and 99.2 < n < 103.9)

    faces = [f for f in bm.faces if gone(f)]
    drop(bm, faces)
    for a, b in ((P, Q), (B, S)):
        f = bm.faces.new(
            [bm.verts.new((p.x, p.y, z)) for p, z in ((a, FOOT), (b, FOOT), (b, TOP), (a, TOP))]
        )
        # the stucco's own facade scale (1 unit a metre), away from the shader's window rows
        for lp, (s, t) in zip(f.loops, ((0, FOOT), (1, FOOT), (1, TOP), (0, TOP)), strict=True):
            lp[uv].uv = (s * (b - a).length, t - 1138.67)
    for v in (
        bm.verts
    ):  # level, and just under the roof: the corner's top was pulled down to the neck's roof
        n, u = nu(v.co)
        if v.co.z > 148.5 and 99.1 < n < 99.45 and -70.2 < u < -60.5:
            v.co.z = TOP - 0.05


edit(WALLS, walls)


def trim(bm):
    for part in list(islands(bm)):
        n0, n1, u0, u1, _, _ = box_of(part)
        if (n1 < 98.9 and u0 > -66.3 and u1 < -61.8 and n0 > 92.9) or (
            u0 > -61.2 and u1 < -60 and n0 > 99.0 and n1 < 104
        ):
            drop(bm, part)


for o in TRIM:
    edit(o, trim)
D.remove(D[INFILL])
panes = []  # the window instances (glass, frame, room) that stood in the neck and in the east wall
for o in D:
    n, u = nu(o.matrix_world.translation)
    if o.name.startswith("SCH_win_") and (
        (91 < n < 98.9 and -66.5 < u < -61.5) or (99.2 < n < 103.9 and -61 < u < -60.2)
    ):
        panes.append(o)
if len(panes) < 5:
    raise SystemExit(f"{TAG} window instances {[o.name for o in panes]}")
names = sorted(o.name for o in panes)
for o in panes:
    D.remove(o)


# ---- 2. its roof: one hip end over the south wall, level eaves ----
PEAK, EAVE, OUT = Vector((-19.03, 121.20, 151.34)), 148.43, 0.9


def roof(bm):
    deform = [bm.verts.layers.float_color[k] for k in bm.verts.layers.float_color.keys()]
    ring = bm.faces.layers.float.get("em_ringforce")

    def gone(f):
        n0, n1, u0, u1, z0, z1 = box_of([f])
        n, u = nu(f.calc_center_median())
        big = (
            f.calc_area() > 4
            and n < 101.6
            and n0 < 99.4
            and n1 < 104.5
            and u0 > -70.3
            and u1 < -60.0
        )
        rim = (
            f.calc_area() <= 4
            and z1 < 149.1
            and -71.2 < u < -59.0
            and (n < 99.4 or (u > -60.75 and n < 103.4))
        )
        return big or rim

    faces = [f for f in bm.faces if gone(f)]
    cols = [tuple(faces[0].verts[0][k]) for k in deform]
    drop(bm, faces)
    a, b, s = (Vector((p.x, p.y, TOP)) for p in (A, B, S))
    e, w = Vector((SN, -CN, 0)), Vector((-SN, CN, 0))
    south = Vector((-CN, -SN, 0))
    low = Vector((0, 0, EAVE - TOP))
    a1, b1 = a + (w + south) * OUT + low, b + (e + south) * OUT + low
    s1 = s + e * OUT + south * OUT + low  # the valley with the next south-facing eave
    a2 = Vector((-24.70, 119.95, TOP)) + w * OUT + low
    a3 = Vector((-24.70, 119.95, TOP))
    skin = [(a, b, PEAK), (a1, b1, b, a), (b1, s1, s, b), (a2, a1, a, a3)]
    drip = Vector((0, 0, -0.32))
    rims = [(p + drip, q + drip, q, p) for p, q in ((a1, b1), (b1, s1), (a2, a1))]
    for k, quads in ((4, skin), (2, rims)):
        for q in quads:
            vs = [bm.verts.new(p) for p in q]
            for v in vs:
                for lay, c in zip(deform, cols, strict=True):
                    v[lay] = c
            f = bm.faces.new(vs)
            f.material_index = k
            f.normal_update()
            if k == 4 and f.normal.z < 0:
                f.normal_flip()
            if ring:
                f[ring] = 1.0


edit(ROOF, roof)


def copies(bm, pick, near, steps):
    """Delete the parts `pick` names, then lay copies of the whole part nearest `near` at `steps` (dn, du, dz)."""
    parts = [(p, box_of(p)) for p in islands(bm)]

    def off(p):
        b = p[1]
        return abs((b[0] + b[1]) / 2 - near[0]) + abs((b[2] + b[3]) / 2 - near[1])

    model = min(parts, key=off)
    for dn, du, dz in steps:
        got = bmesh.ops.duplicate(bm, geom=model[0] + list({v for f in model[0] for v in f.verts}))[
            "geom"
        ]
        bmesh.ops.translate(
            bm, verts=[g for g in got if isinstance(g, bmesh.types.BMVert)], vec=xyz(dn, du, dz)
        )
    for p, b in parts:
        if pick(b):
            drop(bm, p)


def south_or_east(b):  # the south eave with the neck's, and the east eave up to the next corner
    return (
        b[0] > 91
        and (b[1] < 99.36 or (b[2] > -61.2 and b[1] < 103.4))
        and b[2] > -71
        and b[3] < -59
    )


def tiles(bm):
    copies(bm, south_or_east, (98.68, -69.64), [(0, -1.12 + 0.2489 * i, 0) for i in range(45)])


def tiles_east(bm):
    copies(bm, lambda b: False, (99.50, -70.68), [(-0.80 + 0.2515 * i, 11.0, 0) for i in range(19)])


def tails(bm):
    # the soffit and fascia strips that ran round the neck, then one level run along the south and east eaves
    drop(bm, [f for f in bm.faces if f.calc_area() > 0.12 and (lambda b: b[0] > 92 and b[1] < 104 and b[2] > -70.8
              and -69.9 < b[3] < -59.8)(box_of([f]))])  # fmt: skip
    n0, n1, n2, u0, u1, u2 = 98.59, 99.34, 103.19, -70.77, -60.60, -59.84
    for q in (
        ((n0, u0, 148.07), (n0, u2, 148.07), (n1, u2, 148.07), (n1, u0, 148.07)),
        ((n0, u0, 148.07), (n0, u2, 148.07), (n0, u2, 148.57), (n0, u0, 148.57)),
        ((n1, u1, 148.07), (n2, u1, 148.07), (n2, u2, 148.07), (n1, u2, 148.07)),
        ((n0, u2, 148.07), (n2, u2, 148.07), (n2, u2, 148.57), (n0, u2, 148.57)),
    ):
        bm.faces.new([bm.verts.new(xyz(*p)) for p in q])
    copies(bm, south_or_east, (98.99, -69.61), [(0, 0.6 * i, 0) for i in range(16)])


edit(TILES, tiles)
edit(TILES, tiles_east)
edit(TAILS, tails)


# ---- 3. Finley: the east end and the corner beside the bridge, plain tan brick ----
BRIDGE_W, BRIDGE_E = -65.8, -62.4


def finley(bm):
    drop(
        bm,
        [
            f
            for f in bm.faces
            if (lambda n, u: u > -57.1 or (n > 92.4 and u > -61.95))(*nu(f.calc_center_median()))
        ],
    )


fin = D[FINLEY]
F_N = max(
    n for n, u in (nu(v.co) for v in fin.data.vertices) if -62.1 < u < -61.9
)  # its north wall's face at the bridge
edit(FINLEY, finley)

# ---- 4. new parts, one object a material ----
G = 138.80  # the walk under the bridge
parts = {k: bmesh.new() for k in MATS}


def box(mat, n0, n1, u0, u1, z0, z1):
    bm = parts[mat]
    v = [
        bm.verts.new(xyz(n, u, z))
        for z in (z0, z1)
        for n, u in ((n0, u0), (n0, u1), (n1, u1), (n1, u0))
    ]
    for q in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in q])


WALL_N = 99.30  # just inside Schmitt's south wall
F0 = F_N - 0.15
SOFFIT, BEAM, SILL, BAR, HEAD, FASCIA, RTOP = (
    G + 2.8,
    G + 3.2,
    G + 4.2,
    G + 4.85,
    G + 5.95,
    G + 6.2,
    G + 6.42,
)
box("white", F0, WALL_N, BRIDGE_W, BRIDGE_E, SOFFIT, BEAM)
box("white", F0, WALL_N, BRIDGE_W, BRIDGE_E, HEAD, FASCIA)
box("red", F0, WALL_N, BRIDGE_W - 0.12, BRIDGE_E + 0.12, FASCIA, RTOP)
box("roof", F0, WALL_N, BRIDGE_W - 0.04, BRIDGE_E + 0.04, RTOP, RTOP + 0.02)
PIERS, R = (94.75, 97.15), 0.16
bays = [(F_N, PIERS[0] - R), (PIERS[0] + R, PIERS[1] - R), (PIERS[1] + R, 99.2)]
for side, u in ((-1, BRIDGE_W), (1, BRIDGE_E)):
    lo, hi = sorted((u, u - side * 0.10))
    box("maroon", F0, WALL_N, lo, hi, BEAM, SILL)
    box("glass", F0, WALL_N, lo, hi, SILL, HEAD)
    lo, hi = sorted((u - side * 0.02, u + side * 0.05))
    for p in PIERS:
        a, b = sorted((u + side * 0.08, u - side * 0.26))
        box("white", p - R, p + R, a, b, G - 0.25, FASCIA)
    for i, (n0, n1) in enumerate(bays):
        for z in (BEAM, SILL - 0.03, BAR, HEAD - 0.06):
            box("red", n0, n1, lo, hi, z, z + 0.06)
        for n in (n0, n1 - 0.06) if i == 0 else (n0, (n0 + n1) / 2 - 0.03, n1 - 0.06):
            box("red", n, n + 0.06, lo, hi, BEAM, HEAD)
MID = (BRIDGE_W + BRIDGE_E) / 2
for n in (95.95, 98.2):
    box("lamp", n - 0.09, n + 0.09, MID - 0.09, MID + 0.09, SOFFIT - 0.015, SOFFIT)


def wall_n(u):  # Schmitt's south wall's face at u (two runs a hand apart, joined between P and Q)
    (np_, up), (nq, uq) = nu(P), nu(Q)
    t = max(0.0, min(1.0, (u - up) / (uq - up)))
    return np_ + (nq - np_) * t


# the door, its sign and its two lights on Schmitt's south wall, under the bridge
DU = -63.35
DN = wall_n(DU)
box("frame", DN - 0.06, DN + 0.1, DU - 0.97, DU + 0.97, G - 0.02, G + 2.2)
for s in (-1, 1):
    a, b = sorted((DU + s * 0.015, DU + s * 0.9))
    box("door", DN - 0.09, DN, a, b, G + 0.01, G + 2.13)
    a, b = sorted((DU + s * 0.12, DU + s * 0.2))
    box("frame", DN - 0.15, DN - 0.09, a, b, G + 0.95, G + 1.2)
    box("sconce", DN - 0.14, DN, DU + s * 1.12 - 0.06, DU + s * 1.12 + 0.06, G + 1.6, G + 2.3)
    for z in (1.56, 1.93, 2.3):
        box("frame", DN - 0.16, DN, DU + s * 1.12 - 0.08, DU + s * 1.12 + 0.08, G + z, G + z + 0.04)

# split-face block base with a stone band, round the corner beside the door
UE = nu(B)[1]
for u0, u1 in ((nu(P)[1], DU - 0.97), (DU + 0.97, UE + 0.08)):
    n = min(wall_n(u0), wall_n(u1))
    box("base", n - 0.08, n + 0.2, u0, u1, G - 0.5, G + 1.2)
    box("white", n - 0.12, n + 0.2, u0, u1 + (0.04 if u1 > UE else 0), G + 1.2, G + 1.32)
NS = nu(S)[0]
box("base", nu(B)[0] - 0.08, NS, UE - 0.1, UE + 0.08, G - 0.5, G + 1.2)
box("white", nu(B)[0] - 0.12, NS, UE - 0.1, UE + 0.12, G + 1.2, G + 1.32)
# the corner's red downpipe on its brackets
box("pipe", 99.7, 99.84, UE + 0.1, UE + 0.24, G + 0.25, EAVE - 0.1)
for z in (1.6, 4.0, 6.4, 8.6):
    box("pipe", 99.62, 99.92, UE, UE + 0.26, G + z, G + z + 0.07)
box("white", 99.69, 99.85, UE + 0.09, UE + 0.25, G - 0.1, G + 0.25)

# Finley's brick, just in front of the parapet's pieces on the same two walls, with a grey metal coping
F_TOP = 146.18
bm = parts["brick"]
uv = bm.loops.layers.uv.new("UVMap")
W = [(93.1, -62.45), (93.32, -62.45), (93.58, -56.37), (71.66, -56.37), (71.66, -56.90)]
box("door", 71.6, 93.66, -56.92, -56.30, F_TOP, F_TOP + 0.12)
run = 0.0
for (n0, u0), (n1, u1) in zip(W, W[1:], strict=False):
    d = math.hypot(n1 - n0, u1 - u0)
    f = bm.faces.new(
        [
            bm.verts.new(xyz(n, u, z))
            for n, u, z in ((n0, u0, 137.6), (n1, u1, 137.6), (n1, u1, F_TOP), (n0, u0, F_TOP))
        ]
    )
    for lp, t in zip(
        f.loops,
        ((run, 0), (run + d, 0), (run + d, F_TOP - 137.6), (run, F_TOP - 137.6)),
        strict=True,
    ):
        lp[uv].uv = t
    run += d

# ---- 5. one walk: from the plaza by the quad, under the bridge, to the path on the Life Hall side ----
# viewer x, z traced on the 2020 ortho; the curved corner on the east follows it
RING = [
    (-36.97, -120.59), (-26.65, -115.36), (-8.21, -107.45), (-7.43, -107.01), (-6.74, -106.43),
    (-6.19, -105.72), (-5.79, -104.92), (-5.55, -104.05), (-5.49, -103.16), (-5.61, -102.27), (-5.9, -101.42),
    (-4, -100.7), (-1.6, -104.6), (0.4, -107.2), (0.9, -109.3), (-1.9, -109.65), (-4.2, -110.3),
    (-12.11, -113.75), (-24.97, -119.28), (-36.55, -124.25),
]  # fmt: skip
# mm over 138 m: the old walks and the ground, n 90 to 102 by u -84 to -42, every 2 m (modifiers applied)
TABLE = [
    [
        822,
        842,
        827,
        817,
        828,
        804,
        853,
        834,
        839,
        831,
        797,
        734,
        701,
        688,
        670,
        583,
        441,
        352,
        298,
        216,
        198,
        163,
    ],
    [
        831,
        844,
        812,
        833,
        803,
        828,
        838,
        834,
        842,
        826,
        761,
        734,
        728,
        676,
        652,
        606,
        493,
        385,
        322,
        266,
        214,
        172,
    ],
    [
        847,
        838,
        811,
        814,
        798,
        816,
        832,
        833,
        844,
        815,
        787,
        744,
        728,
        700,
        679,
        594,
        499,
        406,
        348,
        312,
        236,
        187,
    ],
    [
        801,
        799,
        769,
        752,
        745,
        761,
        787,
        782,
        790,
        796,
        801,
        784,
        744,
        691,
        627,
        587,
        526,
        457,
        407,
        334,
        242,
        185,
    ],
    [
        673,
        685,
        697,
        715,
        723,
        754,
        774,
        790,
        792,
        810,
        807,
        799,
        761,
        712,
        646,
        584,
        526,
        474,
        415,
        343,
        275,
        197,
    ],
    [
        653,
        661,
        682,
        703,
        731,
        751,
        780,
        771,
        797,
        803,
        813,
        791,
        751,
        696,
        645,
        572,
        505,
        439,
        414,
        359,
        284,
        216,
    ],
    [
        646,
        643,
        682,
        768,
        717,
        724,
        753,
        750,
        775,
        796,
        789,
        695,
        709,
        709,
        604,
        562,
        572,
        514,
        444,
        376,
        312,
        222,
    ],
]


def walk_z(x, y):
    n, u = nu(Vector((x, y, 0)))
    a, b = max(0, min(5.999, (n - 90) / 2)), max(0, min(20.999, (u + 84) / 2))
    i, j = int(a), int(b)
    a, b = a - i, b - j
    t = TABLE
    z = (t[i][j] * (1 - b) + t[i][j + 1] * b) * (1 - a) + (
        t[i + 1][j] * (1 - b) + t[i + 1][j + 1] * b
    ) * a
    return 138.018 + z / 1000


ring = [Vector((x, -z)) for x, z in RING]
dense = []
for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
    k = max(1, round((q - p).length / 2))
    dense += [p.lerp(q, j / k) for j in range(k)]
grid = [xyz(n, u, 0).xy for n in (97.0, 98.4) for u in range(-80, -47, 2)]
cv, _, cf, *_ = geometry.delaunay_2d_cdt(dense + grid, [], [list(range(len(dense)))], 2, 1e-5)
bm = parts["walk"]
uv = bm.loops.layers.uv.new("UVMap")
top = [bm.verts.new((c.x, c.y, walk_z(c.x, c.y))) for c in cv]
for f in cf:
    bm.faces.new([top[i] for i in f])
for f in bm.faces:
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
for e in [e for e in bm.edges if e.is_boundary]:
    f = e.link_faces[0]
    a, b = e.verts
    c, d = (bm.verts.new(v.co - Vector((0, 0, 0.12))) for v in (a, b))
    g = bm.faces.new([a, c, d, b])
    g.normal_update()
    mid = (a.co + b.co) / 2 - f.calc_center_median()
    if g.normal.dot(mid) < 0:
        g.normal_flip()
for v in [v for v in bm.verts if not v.link_faces]:
    bm.verts.remove(v)
for f in bm.faces:
    for lp in f.loops:
        lp[uv].uv = lp.vert.co.xy


# the lawn under the cracks, about a centimetre wide, where the ground's pieces meet beside the walk: 5 cm below it
# each strip: (n0, n1), then (u, mm over 138 m at n0, at n1)
bm = parts["lawn"]
uv = bm.loops.layers.uv.new("UVMap")
for (n0, n1), rows in (
    ((94.0, 95.2), ((-93, 699, 678), (-90, 763, 676), (-87, 759, 675), (-84, 791, 693), (-81, 759, 708), (-78, 759, 704),
                    (-75, 728, 694), (-72, 759, 722), (-69, 774, 735), (-66, 759, 745), (-63, 666, 681), (-57, 613, 589))),
    ((101.2, 102.4), ((-78, 579, 604), (-75, 635, 641), (-72, 697, 674), (-69, 697, 685))),
    ((101.2, 102.4), ((-60, 634, 642), (-58.5, 634, 639), (-57, 594, 624), (-55.5, 537, 590))),
    ((95.0, 97.4), ((-68.6, 735, 700), (-67.4, 735, 700))),
    ((95.0, 97.4), ((-60.5, 645, 670), (-59.3, 645, 670))),
):  # fmt: skip
    ends = [
        [bm.verts.new(xyz(n, u, 137.95 + z / 1000)) for n, z in ((n0, a), (n1, b))]
        for u, a, b in rows
    ]
    for (a, b), (c, d) in zip(ends, ends[1:], strict=False):
        f = bm.faces.new([a, c, d, b])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
for f in bm.faces:
    for lp in f.loops:
        lp[uv].uv = lp.vert.co.xy


def joints(bm):  # the lines drawn on the two old walks
    ring3 = [p.to_tuple() for p in ring]

    def on(p):
        hit = False
        for (x0, y0), (x1, y1) in zip(ring3, ring3[1:] + ring3[:1], strict=True):
            if (y0 > p.y) != (y1 > p.y) and p.x < (x1 - x0) * (p.y - y0) / (y1 - y0) + x0:
                hit = not hit
        return hit

    drop(bm, [f for f in bm.faces if on(f.calc_center_median())])


edit(JOINTS, joints)

# ---- the new objects ----
home = D[WALLS].users_collection[0]
ground = bpy.data.collections["Paths_Roads_OSM"]
made = 0
for key, bm in parts.items():
    if not bm.faces:
        continue
    if key not in ("brick", "walk", "lawn"):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for lp in f.loops:
                n, u = nu(lp.vert.co)
                side = abs(f.normal.z) < 0.5
                along = u if abs(f.normal.x * CN + f.normal.y * SN) > 0.5 else n
                lp[uv].uv = (along, lp.vert.co.z - 138) if side else (n, u)
    name = f"WS443_Schmitt_S_passage_{key}_PH20261201_UNVERIFIED"
    if key == "brick":
        name = "WS443_Finley_E_end_tan_brick_PH20261201"
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if not me.polygons:
        continue
    mat = M[MATS[key]]
    if key == "brick":  # the cream brick's pattern in the photos' tan
        mat = mat.copy()
        mat.name = "WS443_Finley_tan_brick_PH20261201"
        wall = next(nd for nd in mat.node_tree.nodes if nd.type == "TEX_BRICK")
        wall.inputs["Color1"].default_value = (0.74, 0.68, 0.51, 1)
        wall.inputs["Color2"].default_value = (0.66, 0.60, 0.44, 1)
        wall.inputs["Mortar"].default_value = (0.30, 0.27, 0.22, 1)
    me.materials.append(mat)
    (ground if key == "walk" else home).objects.link(bpy.data.objects.new(name, me))
    made += sum(len(p.vertices) - 2 for p in me.polygons)

text = bpy.data.curves.new("WS443_sign", "FONT")
text.body, text.size, text.resolution_u, text.align_x, text.extrude = (
    "SCHMITT HALL",
    0.26,
    1,
    "CENTER",
    0.015,
)
sign = bpy.data.objects.new("WS443_sign", text)
me = sign.to_mesh().copy()
D.remove(sign)
east, up, out = Vector((SN, -CN, 0)), Vector((0, 0, 1)), Vector((-CN, -SN, 0))
at = xyz(DN - 0.02, DU, G + 2.38)
for v in me.vertices:
    c = v.co.copy()
    v.co = at + east * c.x + up * c.y + out * c.z
me.materials.clear()
me.materials.append(M[MATS["letters"]])
me.name = "WS443_Schmitt_S_door_letters_PH20261201"
home.objects.link(bpy.data.objects.new(me.name, me))
made += sum(len(p.vertices) - 2 for p in me.polygons)

# ---- 6. the loose door, canopy and rods at Finley's corner, where the photos show plain brick ----
gone = [o for o in D if o.name.startswith(("OF_NE_", "OFD_NE_"))]
for o in gone:
    D.remove(o)
print(
    f"{TAG} neck out, bridge in: edited meshes {sum(report):+d} triangles {report}, new {made}, {len(gone)} loose parts out, windows out {names}"
)
