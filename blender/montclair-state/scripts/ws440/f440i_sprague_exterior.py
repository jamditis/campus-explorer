"""Sprague Library: the whole exterior rebuilt from photos.

Every old wall, window, parapet and patch goes; one mesh stays.
1993 addition (south half): brown brick ground storey, buff brick above, green window frames,
the great arch on the green.
1963 building (north half): brown brick panels between pale fins with grey screens, as in the
photos of its east and south fronts. Its north and west fronts follow the same system
(no photo of them was found: UNVERIFIED).
Sizes: brick counts in the MSU photos; outline and roof heights: the LiDAR outline the old
walls stood on.
"""

import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
for p in (HERE, os.environ.get("FRONTS_DIR", "")):
    if p and p not in sys.path:
        sys.path.insert(0, p)
from fronts import Build, Frame, Wall, arch, glaze, rect  # noqa: E402

# ---------------------------------------------------------------- out with the old
NEED = [
    "Sprague Library L0 (LiDAR 141.8 m east strip",
    "Sprague Library L1 main",
    "Sprague L0_parapet coping",
    "Sprague L1_parapet coping",
    "Sprague SW raised block",
    "Sprague L2_raised_6_parapet",
    "Sprague arched glass bay",
    "Sprague arched bay",
    "Sprague bay ",
    "Sprague L1 east precast band",
    "SPR_win_",
    "dg2 SPR_win_",
    "de Sprague ",
    "df Sprague ",
    "dg Sprague letter",
    "S06_Sprague_east_door_closed",
]
gone = []
for pre in NEED:
    hit = [o for o in bpy.data.objects if o.name.startswith(pre)]
    if not hit:
        raise SystemExit(f"f_sprague_exterior: nothing named {pre!r}")
    gone += hit
gone = list(dict.fromkeys(gone))
COLL = next(o for o in gone if o.name.startswith("Sprague Library L1 main")).users_collection[0]
import bmesh  # noqa: E402

# the cafe's script sign next door carries 29,000 faces for 2.5 m of letters:
# flatten its curves to what shows
sign = next(
    (o for o in bpy.data.objects if o.name.startswith('da_CafeDiem sign "Cafe Diem"')), None
)
if sign is None:
    raise SystemExit("f_sprague_exterior: the Cafe Diem sign is missing")
bm = bmesh.new()
bm.from_mesh(sign.data)
sign_was = sum(len(f.verts) - 2 for f in bm.faces)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
bmesh.ops.dissolve_limit(
    bm, angle_limit=math.radians(14), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"}
)
bm.to_mesh(sign.data)
sign_now = sum(len(f.verts) - 2 for f in bm.faces)
bm.free()
sign.data.update()
old_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in gone if o.type == "MESH")
n_gone = len(gone)
bpy.data.batch_remove(gone)


# ---------------------------------------------------------------- plain materials
def lin(c):
    return tuple((v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c)


def plain(name, rgb, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (*lin(rgb), 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    nt.links.new(bs.outputs[0], out.inputs[0])
    m.diffuse_color = (*lin(rgb), 1)
    return name


M = dict(
    buff=plain("SPR_brick_buff", (192, 176, 169)),
    brown=plain("SPR_brick_brown", (134, 103, 87)),
    purple=plain("SPR_brick_purple", (92, 70, 74)),
    frame=plain("SPR_frame_green", (52, 84, 72), 0.5),
    sage=plain("SPR_band_sage", (142, 165, 156), 0.55),
    panel=plain("SPR_panel_grey", (172, 184, 192), 0.5),
    pale=plain("SPR_panel_pale", (206, 208, 200), 0.6),
    cream=plain("SPR_trim_cream", (190, 182, 168), 0.6),
    arch=plain("SPR_frame_arch_green", (104, 132, 120), 0.5),
    glass=plain("SPR_glass_dark", (34, 42, 46), 0.08),
    lintel=plain("SPR_lintel_sandstone", (164, 100, 76)),
    coping=plain("SPR_coping_light", (196, 190, 180), 0.6),
    fin=plain("SPR_fin_concrete", (176, 168, 152)),
    screen=plain("SPR_screen_grey", (122, 120, 116), 0.7),
    roofw=plain("SPR_roof_membrane_white", (222, 222, 218)),
    roofg=plain("SPR_roof_membrane_grey", (168, 168, 166)),
    seam=plain("SPR_penthouse_grey", (112, 116, 120), 0.5),
    alu=plain("SPR_door_frame_silver", (176, 180, 182), 0.4),
    letter=plain("SPR_letters_white", (232, 234, 234), 0.5),
)

b = Build("Sprague Library exterior (photos; LiDAR outline)", M)

# ---------------------------------------------------------------- levels (m) and corners
ZB, BAND, LOW, FL2, PAR, TALL = 132.8, 138.70, 143.46, 141.95, 146.55, 147.9
ROOF, ROOF_T = 146.25, 147.3
P0 = (-100.3, -10.2)
DX, DY = 0.9726, -0.2325  # along the arch front, west to east
NX, NY = -0.2325, -0.9726  # out of it (to the green)


def W(u, v):
    """Plan point: u along the arch front, v behind it."""
    return (P0[0] + DX * u - NX * v, P0[1] + DY * u - NY * v)


SE, NE, NX2 = (
    (-59.0, -16.0),
    (-47.9, 31.0),
    (-58.1, 33.45),
)  # addition: south-east, north-east, end of north wall
OE, ON, OS, AW = (
    (-51.35, 65.9),
    (-101.0, 77.4),
    (-112.0, 31.0),
    (-91.4, 26.2),
)  # 1963: corners; AW meets the addition
AS, BN, BW = (
    (-97.2, 1.9),
    (-104.0, 3.5),
    (-105.9, -4.8),
)  # addition west wall foot, west block corners
V2 = 3.97  # the walls behind the arch front


def between(a, c):
    """Frame on the wall from a (left, seen from outside) to c, and its length."""
    dx, dy = c[0] - a[0], c[1] - a[1]
    n = math.hypot(dx, dy)
    return Frame((a[0], a[1], 0), (dy, -dx)), n


def coping(F, u0, u1, z, back=0.4, out=0.06):
    b.box(F, u0, u1, z, z + 0.12, -back, out, "coping", "d")


# ---------------------------------------------------------------- window kinds
def unit(w, u, z0=142.02, z1=145.28, wide=2.95, panel=0.66, dep=0.24):
    """Upper window of the addition: two pairs of sashes, a cream post, grey panels below."""
    F = w.F
    w.hole(rect(u, z0, wide, z1 - z0), dep)
    g0 = z0
    if panel:
        g0 = z0 + panel
        d = -dep + 0.05
        b.quad(F, u, u + wide, z0, g0 + 0.1, -dep + 0.02, "frame")
        a = wide * 0.36
        for x0, x1, mt in (
            (0.06, a - 0.04, "panel"),
            (a + 0.04, wide - a - 0.04, "pale"),
            (wide - a + 0.04, wide - 0.06, "panel"),
        ):
            b.quad(F, u + x0, u + x1, z0 + 0.06, g0 - 0.06, d, mt)
        b.quad(F, u, u + wide, g0 + 0.0, g0 + 0.07, d, "cream")
        g0 += 0.07
    glaze(b, F, rect(u, g0, wide, z1 - g0), dep, cols=[0.25, 0.75], rows=3, border=0.07, bar=0.05)
    b.quad(F, u + wide / 2 - 0.07, u + wide / 2 + 0.07, g0 + 0.07, z1 - 0.07, -dep + 0.055, "cream")


def low(w, uc, z0=138.3, wide=1.45):
    """Ground storey window: a flat sandstone head with a shallow arch cut in it."""
    F, h, n = w.F, wide / 2, 8
    sh = arch(uc - h, z0, wide, 2.02, 0.30, n)
    w.hole(sh, 0.24)
    glaze(b, F, sh, 0.24, cols=2, rows=[0.28, 0.66], border=0.06, bar=0.05)
    zs, top = z0 + 2.02, z0 + 2.74
    cut = [
        (uc + h * math.cos(math.pi * i / n), zs + 0.30 * math.sin(math.pi * i / n))
        for i in range(n + 1)
    ]
    b.poly(
        F,
        [cut + [(uc - h - 0.08, zs), (uc - 1.02, top), (uc + 1.02, top), (uc + h + 0.08, zs)]],
        "lintel",
        0.02,
    )
    b.box(F, uc - h - 0.08, uc + h + 0.08, z0 - 0.1, z0, 0, 0.07, "lintel", "b")


def belt(F, u0, u1):
    b.box(F, u0, u1, FL2 - 0.08, FL2, 0, 0.05, "lintel", "b")
    b.quad(F, u0, u1, FL2 - 0.42, FL2 - 0.28, 0.012, "purple")


def two_storey(F, L, ups, lows, u0=0.0, brown_to=0.0, belts=True):
    """Addition wall: brown below, buff above.

    brown_to: the wall stays brown to the roof up to this u.
    """
    g = Wall(b, F, rect(u0, ZB, L - u0, FL2 - ZB), "brown")
    for c in lows:
        low(g, c)
    g.build()
    if brown_to > u0:
        b.quad(F, u0, brown_to, FL2, PAR, 0, "brown")
    s = max(u0, brown_to)
    t = Wall(b, F, rect(s, FL2, L - s, PAR - FL2), "buff")
    for x in ups:
        unit(t, x)
    t.build()
    if belts:
        belt(F, s, L)
    coping(F, u0, L, PAR)


# ======== the arch front
S = Frame((*P0, 0), (NX, NY))
T0, T1, E1 = 3.6, 19.96, 24.5
A0, A1, SP, CR = 4.87, 18.9, 143.81, 146.37  # arch: jambs, spring, crown
SILL = 138.87

bat = 0.32  # the foot leans out
b.face([S.p(0, ZB, bat), S.p(E1, ZB, bat), S.p(E1, BAND - 0.14, 0), S.p(0, BAND - 0.14, 0)], "buff")
b.quad(S, 0, E1, BAND - 0.14, BAND, 0, "purple")
for u, sgn in ((0, -1), (E1, 1)):  # the leaning ends
    q = [S.p(u, ZB, bat), S.p(u, BAND, 0), S.p(u, BAND, -0.6), S.p(u, ZB, -0.6)]
    b.face(q if sgn < 0 else q[::-1], "buff")

up = Wall(
    b,
    S,
    [(0, BAND), (E1, BAND), (E1, LOW), (T1, LOW), (T1, TALL), (T0, TALL), (T0, LOW), (0, LOW)],
    "buff",
)
half, rise = (A1 - A0) / 2, CR - SP
R = (half * half + rise * rise) / (2 * rise)
th = math.asin(half / R)
mid = (A0 + A1) / 2
N = 20
curve = [
    (mid + R * math.sin(th - 2 * th * i / N), CR - R + R * math.cos(th - 2 * th * i / N))
    for i in range(N + 1)
]
DEEP, GL = 1.25, 0.45
up.holes.append([(A0, SILL), (A1, SILL)] + curve)
b.edge(S, [(A1, SILL)] + curve + [(A0, SILL)], -DEEP, 0, "buff", closed=False, inward=True)
b.quad(S, A0, A1, SILL, SILL, 0, "lintel")
b.face([S.p(A0, SILL, 0), S.p(A1, SILL, 0), S.p(A1, SILL, -DEEP), S.p(A0, SILL, -DEEP)], "lintel")

BB, BT = 142.10, 143.11  # the sage band across the arch
lun = [(A0, BT), (A1, BT)] + curve
fr = [(u - A0) / (A1 - A0) for u in (6.1, 7.35, 8.6, 9.85, 11.1, 12.35, 13.6, 14.85, 16.1, 17.35)]
glaze(
    b,
    S,
    lun,
    GL,
    cols=fr,
    rows=[(143.65 - BT) / (CR - BT), (144.93 - BT) / (CR - BT)],
    border=0.1,
    bar=0.095,
    frame="arch",
)
b.box(S, A0, A1, BB, BT, -DEEP, -0.2, "sage", "lrb")
for u in (6.1, 7.35, 8.6, 9.85, 11.1, 12.35, 13.6, 14.85, 16.1, 17.35):
    b.quad(S, u - 0.012, u + 0.012, BB, BT, -0.192, "frame")

CU, CRAD = 11.15, 0.66  # the round brick column
L1, R0 = 10.05, 12.45  # inner edges of the two great windows
for a, c, jamb in ((A0, L1, 1), (R0, A1, 0)):
    b.quad(S, a, c, SILL, SILL + 0.2, -GL + 0.06, "pale")
    b.face(
        [
            S.p(a, SILL + 0.2, -GL + 0.06),
            S.p(c, SILL + 0.2, -GL + 0.06),
            S.p(c, SILL + 0.2, -GL),
            S.p(a, SILL + 0.2, -GL),
        ],
        "pale",
    )
    g0, g1 = (a, c - 0.2) if jamb else (a + 0.2, c)
    glaze(
        b,
        S,
        rect(g0, SILL + 0.2, g1 - g0, BB - SILL - 0.2),
        GL,
        cols=[0.18, 0.46, 0.74] if jamb else [0.26, 0.54, 0.82],
        rows=4,
        border=0.09,
        bar=0.075,
        heavy=(1,),
        frame="arch",
    )
    j = (c - 0.2, c) if jamb else (a, a + 0.2)
    b.box(S, *j, SILL, BB, -GL - 0.12, -GL + 0.08, "cream", "btd")
    side = S.side(c, True) if jamb else S.side(a, False)
    s0, s1 = (GL + 0.12, DEEP) if jamb else (-DEEP, -GL - 0.12)
    b.quad(side, s0, s1, SILL, BB, 0, "glass")
    for z in (139.83, 140.59, 141.34):
        b.quad(side, s0, s1, z - 0.03, z + 0.03, 0.012, "frame")
b.quad(S, L1, R0, SILL, BB, -DEEP, "glass")
ring = [
    (CU + CRAD * math.cos(2 * math.pi * i / 20), CRAD * math.sin(2 * math.pi * i / 20))
    for i in range(20)
]
for i in range(20):
    (u0, d0), (u1, d1) = ring[i], ring[(i + 1) % 20]
    if d0 + d1 < -0.4:
        continue
    c = -0.62
    b.face(
        [S.p(u1, SILL, d1 + c), S.p(u0, SILL, d0 + c), S.p(u0, BB, d0 + c), S.p(u1, BB, d1 + c)],
        "brown",
    )
PI0, PI1 = 10.55, 13.6  # the brown pier under it
b.box(S, PI0, PI1, ZB, SILL - 0.16, 0, 0.5, "brown", "btd")
b.box(S, PI0 - 0.1, PI1 + 0.1, SILL - 0.16, SILL, 0, 0.6, "lintel", "b")
for a, c in ((A0, PI0 - 0.1), (PI1 + 0.1, A1)):
    b.box(S, a, c, SILL - 0.16, SILL, 0, 0.12, "lintel", "b")

for u0, wd, z0, z1 in ((1.25, 2.15, 140.06, 142.25), (20.55, 2.3, 139.73, 142.04)):
    sh = rect(u0, z0, wd, z1 - z0)
    up.hole(sh, 0.24)
    glaze(b, S, sh, 0.24, cols=1, rows=[0.36], border=0.07, bar=0.06)
    b.quad(S, u0 + wd / 2 - 0.08, u0 + wd / 2 + 0.08, z0 + 0.05, z1 - 0.05, -0.18, "cream")
    b.box(S, u0 - 0.06, u0 + wd + 0.06, z0 - 0.1, z0, 0, 0.06, "buff", "b")
up.build()
coping(S, T0, T1, TALL, 0.6)
coping(S, 0, T0, LOW, 0.6)
coping(S, T1, E1, LOW, 0.6)

# ends and back of the arch front, the tall room behind it
we, ee = S.side(0, False), S.side(E1, True)  # west end (u negative inward), east end
b.quad(we, -0.6, 0, BAND, LOW, 0, "buff")
b.quad(ee, 0, V2, ZB, LOW, 0, "buff")
coping(ee, 0, V2, LOW)
tw, te = S.side(T0, False), S.side(T1, True)
b.quad(tw, -0.95, 0, LOW, TALL, 0, "buff")
b.quad(te, 0, 0.95, LOW, TALL, 0, "buff")
bk = Frame((*W(T1, 0.95), 0), (-NX, -NY))
b.quad(bk, 0, T1 - T0, ROOF_T, TALL, 0, "buff")
b.quad(te, 0.95, 9.0, LOW, ROOF_T, -0.02, "buff")
# west side of the tall room: a green fascia over a corner window; the glazed link under it
tl = S.side(T0 + 0.25, False)
gw = Wall(b, tl, rect(-V2, LOW, V2 - 0.95, 145.6 - LOW), "frame")
gw.build()
glaze(
    b,
    tl,
    rect(-V2 + 0.05, LOW + 0.1, V2 - 1.05, 145.5 - LOW),
    -0.02,
    cols=[0.25, 0.75],
    rows=3,
    border=0.07,
    bar=0.05,
)
b.quad(tl, (-V2 - 0.95) / 2 - 0.07, (-V2 - 0.95) / 2 + 0.07, LOW + 0.17, 145.43, 0.08, "cream")
b.quad(tl, -9.0, -0.95, 145.6, ROOF_T, 0.05, "sage")
lk = S.side(0.35, False)
b.quad(lk, -V2, -0.6, ZB, 138.95, 0, "brown")
b.quad(lk, -V2, -0.6, 138.95, 139.55, 0, "panel")
glaze(
    b,
    lk,
    rect(-V2, 139.55, V2 - 0.6, 141.95 - 139.55),
    0.02,
    cols=[0.25, 0.75],
    rows=3,
    border=0.07,
    bar=0.05,
)
b.quad(lk, (-V2 - 0.6) / 2 - 0.07, (-V2 - 0.6) / 2 + 0.07, 139.6, 141.9, 0.04, "cream")
b.quad(lk, -V2, -0.6, 141.95, LOW, 0, "sage")
coping(lk, -V2, -0.6, LOW, 0.3)

# ======== west block and the walls behind the arch front
F, _ = between(W(-6.70, V2), W(T0 + 0.25, V2))
L = T0 + 0.25 + 6.70
g = Wall(b, F, rect(0, ZB, L, FL2 - ZB), "brown").build()
b.quad(F, 0, 3.4, FL2, PAR, 0, "brown")
t = Wall(b, F, rect(3.4, FL2, L - 3.4, PAR - FL2), "buff")
unit(t, 4.0)
unit(t, 7.35, z0=143.2, panel=0)
t.build()
belt(F, 3.4, 7.0)
coping(F, 0, L, PAR)
F, L = between(
    (W(-6.70, V2)[0] + 1.93, W(-6.70, V2)[1] + 8.30), W(-6.70, V2)
)  # west block, west wall
b.quad(F, 0, L, ZB, PAR, 0, "brown")
coping(F, 0, L, PAR)
BNc = (W(-6.70, V2)[0] + 1.93, W(-6.70, V2)[1] + 8.30)
F, L = between(AS, BNc)
b.quad(F, 0, L, ZB, PAR, 0, "brown")
coping(F, 0, L, PAR)
F, L = between(AW, AS)  # the addition's plain west wall with its two small windows
w = Wall(b, F, rect(0, ZB, L, PAR - ZB), "brown")
for u in (6.5, 16.5):
    sh = rect(u, 142.9, 1.5, 1.5)
    w.hole(sh, 0.22)
    glaze(b, F, sh, 0.22, cols=2, rows=2, border=0.06, bar=0.05)
w.build()
coping(F, 0, L, PAR)

F, L = between(W(T1, V2), SE)  # south wing
o = -T1
two_storey(F, L, [28.3 + o, 32.35 + o, 36.4 + o], [29.8 + o, 33.85 + o, 37.9 + o], u0=E1 + o + 2.85)
t = Wall(b, F, rect(0, LOW, E1 + o + 2.85, PAR - LOW), "buff")
sl = rect(23.45 + o, 143.6, 0.32, 1.68)
t.hole(sl, 0.24)
b.poly(F, [sl], "glass", -0.24)
unit(t, 24.4 + o, z0=143.6, panel=0)
t.build()
b.quad(F, E1 + o, E1 + o + 2.85, ZB, LOW, 0, "buff")
coping(F, 0, E1 + o + 2.85, PAR)

F, L = between(SE, NE)  # east front: thirteen bays
PITCH, MARG = 3.66, (L - 12 * 3.66 - 2.95) / 2
two_storey(
    F, L, [MARG + i * PITCH for i in range(13)], [MARG + 1.475 + i * PITCH for i in range(13)]
)
EAST, EASTL = F, L

F, L = between(NE, NX2)  # north front at the terrace
g = Wall(b, F, rect(0, ZB, L, FL2 - ZB), "brown")
low(g, 2.15)
g.build()
t = Wall(b, F, rect(0, FL2, 4.2, PAR - FL2), "buff")
unit(t, 0.68)
t.build()
b.quad(F, 4.2, L, FL2, PAR, 0, "brown")
belt(F, 0, 4.2)
coping(F, 0, L, PAR)
NORTH = F


# ======== the 1963 building
def old_front(F, L, groups, z0, storeys=2, brick_from=ZB, fins=3, pitch=1.5):
    """Brown brick with tall recesses: pale fins, grey screens over dark windows."""
    w = Wall(b, F, rect(0, brick_from, L, 146.0 - brick_from), "brown")
    top = 146.0
    for uc in groups:
        wd = (fins - 1) * pitch
        a, c = uc - wd / 2, uc + wd / 2
        w.hole(rect(a, z0, wd, top - z0), 0.22, reveal="fin")
        h = (top - z0) / storeys
        for s in range(storeys):
            y = z0 + s * h
            b.quad(F, a, c, y, y + h * 0.47, -0.22, "glass")
            b.quad(F, a, c, y + h * 0.47, y + h, -0.1, "screen")
            b.quad(F, a, c, y + h - 0.12, y + h, -0.08, "fin")
        for i in range(fins):
            u = a + i * pitch
            b.box(F, u - 0.11, u + 0.11, z0 - 0.15, top, -0.22, 0.34, "fin", "bt")
        b.box(F, a - 0.11, c + 0.11, z0 - 0.3, z0, 0, 0.2, "fin", "b")
    w.build()
    b.box(F, -0.35, L + 0.35, 146.0, 146.55, -0.5, 0.38, "coping", "b")


def spaced(L, n):
    return [L * (i + 0.5) / n for i in range(n)]


F, L = between(OS, AW)
old_front(F, L, spaced(L, 3), 137.7)
F, L = between(ON, OS)
old_front(F, L, spaced(L, 7), 137.7)
F, L = between(OE, ON)
old_front(F, L, spaced(L, 7), 138.5, fins=3)
F, L = between(NX2, OE)  # east front over the cafe roof
b.quad(F, 0, L, ZB, 142.3, 0, "brown")
old_front(F, L, [3.0, 12.4, 18.6], 142.6, storeys=1, brick_from=142.3)
pb = (20.6, 26.6)  # grey metal plant room standing out of the wall
b.box(F, *pb, 142.0, 148.3, -5.0, 0.9, "seam", "d")
for i in range(1, 12):
    u = pb[0] + i * 0.5
    b.quad(F, u - 0.02, u + 0.02, 142.0, 148.3, 0.915, "screen")
dr = rect(0.35, 137.95, 3.9, 3.3)  # library entrance: two pairs of sliding doors under the canopy
glaze(
    b,
    F,
    dr,
    -0.06,
    cols=[0.235, 0.47, 0.60, 0.80],
    rows=[0.72],
    border=0.09,
    bar=0.08,
    heavy=(1, 2),
    frame="alu",
)

# ======== roofs and parapet backs
add = [
    BNc,
    W(-6.70, V2),
    W(T0 + 0.25, V2),
    W(T0 + 0.25, 9.0),
    W(T1, 9.0),
    W(T1, V2),
    SE,
    NE,
    NX2,
    AW,
    AS,
]
FLAT = Frame((0, 0, 0), (0, -1))


def slab(pts, z, mat):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y in pts]]):
        a, c, e = (pts[i] for i in tri)
        s = (c[0] - a[0]) * (e[1] - a[1]) - (e[0] - a[0]) * (c[1] - a[1])
        if abs(s) < 1e-6:
            continue
        q = (a, c, e) if s > 0 else (a, e, c)
        b.face([Vector((x, y, z)) for x, y in q], mat)


slab(add, ROOF, "roofw")
slab([W(T0 + 0.25, 0.9), W(T1, 0.9), W(T1, 9.0), W(T0 + 0.25, 9.0)], ROOF_T, "roofw")
bk = Frame((*W(T1, 9.0), 0), (-NX, -NY))
b.quad(bk, 0, T1 - T0 - 0.25, ROOF, ROOF_T, 0, "buff")
slab([W(0.35, 0.5), W(T0 + 0.25, 0.5), W(T0 + 0.25, V2), W(0.35, V2)], LOW, "roofw")
slab([W(T1, 0.5), W(E1, 0.5), W(E1, V2), W(T1, V2)], LOW, "roofw")
slab([OS, AW, NX2, OE, ON], ROOF, "roofg")


# ======== SPRAGUE LIBRARY on both faces of the north-east corner
def letters(F, uc, rows):
    n = 0
    for txt, z, width in rows:
        cu = bpy.data.curves.new("SPR_tmp_text", "FONT")
        cu.body, cu.size, cu.align_x = txt, 0.40, "CENTER"
        cu.resolution_u, cu.extrude, cu.offset, cu.space_character = 3, 0.03, 0.006, 1.6
        ob = bpy.data.objects.new("SPR_tmp_text", cu)
        COLL.objects.link(ob)
        me = bpy.data.meshes.new_from_object(
            ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        )
        xs = [v.co.x for v in me.vertices]
        k, c = width / (max(xs) - min(xs)), (max(xs) + min(xs)) / 2
        for p in me.polygons:
            if p.normal.z > -0.5:
                b.face(
                    [
                        F.p(
                            uc + (me.vertices[i].co.x - c) * k,
                            z + me.vertices[i].co.y,
                            0.06 + me.vertices[i].co.z,
                        )
                        for i in p.vertices
                    ],
                    "letter",
                )
                n += len(p.vertices) - 2
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        bpy.data.meshes.remove(me)
    return n


ROWS = (("SPRAGUE", 141.56, 2.46), ("LIBRARY", 141.17, 2.33))
nl = letters(EAST, MARG + 1.475 + 12 * PITCH, ROWS) + letters(NORTH, 2.15, ROWS)

# paving in the corner between the north front, the terrace and the doors (bare lawn before)
if "bv_patio_pavers_light" not in bpy.data.materials:
    raise SystemExit("f_sprague_exterior: material bv_patio_pavers_light is missing")
slab(
    [
        tuple(NORTH.p(u, 0, d))[:2]
        for u, d in ((3.0, 0), (3.0, 2.6), (6.2, 2.6), (6.2, 4.7), (10.5, 4.7), (10.5, 0))
    ],
    137.965,
    "bv_patio_pavers_light",
)

ob = b.finish(COLL)


# ======== young junipers and tall grass along the foot of the arch front
def plant(name, faces, mats):
    v, f, mi = [], [], []
    for pts, k in faces:
        f.append(tuple(range(len(v), len(v) + len(pts))))
        v += pts
        mi.append(k)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set("material_index", mi)
    me.update()
    return me


rnd = random.Random(7)
fs = []
for k in range(7):  # seven skirts of ragged points, narrower to the top
    z0, r0, z1 = 0.1 + k * 0.36, 0.74 * (1 - k / 7.6), 0.1 + k * 0.36 + 0.72
    ph, n = rnd.random(), 7
    rim = []
    for i in range(2 * n):
        a = math.pi * (i + ph) / n
        q = r0 * (1.0 if i % 2 else 0.58) * rnd.uniform(0.88, 1.1)
        rim.append(
            (
                q * math.cos(a),
                q * math.sin(a),
                z0 + (0.0 if i % 2 else 0.16) + rnd.uniform(-0.05, 0.05),
            )
        )
    for i in range(2 * n):
        fs.append(([rim[i], rim[(i + 1) % (2 * n)], (0, 0, z1)], (i + k) % 2))
JUN = plant(
    "SPR_young_juniper",
    fs,
    [
        plain("SPR_juniper_green", (74, 98, 66), 0.95),
        plain("SPR_juniper_green_light", (92, 116, 78), 0.95),
    ],
)
fs = []
for i in range(56):  # arching blades, three triangles each
    a, r, h, w = i * 2.39996, rnd.uniform(0.2, 0.72), rnd.uniform(0.85, 1.35), 0.017
    c, s = math.cos(a), math.sin(a)
    o = rnd.uniform(0.02, 0.2)
    p0, p1, p2 = (
        (o * c, o * s, 0),
        (0.45 * r * c + o * c, 0.45 * r * s + o * s, 0.68 * h),
        (r * c + o * c, r * s + o * s, h * rnd.uniform(0.8, 1)),
    )
    x, y = -s * w, c * w
    k = 1 if i % 3 == 0 else 0
    fs.append(
        (
            [
                (p0[0] - x, p0[1] - y, 0),
                (p0[0] + x, p0[1] + y, 0),
                (p1[0] + x, p1[1] + y, p1[2]),
                (p1[0] - x, p1[1] - y, p1[2]),
            ],
            k,
        )
    )
    fs.append(([(p1[0] - x, p1[1] - y, p1[2]), (p1[0] + x, p1[1] + y, p1[2]), p2], k))
GRA = plant(
    "SPR_tall_switch_clump",
    fs,
    [
        plain("SPR_switch_green", (132, 148, 72), 0.95),
        plain("SPR_switch_straw", (176, 160, 104), 0.95),
    ],
)


def put(me, u, d, i, lo, hi):
    o = bpy.data.objects.new(f"{me.name}_{i:02d}", me)
    o.location = S.p(u, 134.58 + 0.0525 * u, d)  # the lawn's height along this wall
    o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    o.scale = (1, 1, 1) if lo is None else [rnd.uniform(lo, hi)] * 3
    COLL.objects.link(o)


for i in range(13):
    u = 0.75 + i * 1.92
    put(JUN, u, 1.15 if PI0 - 0.4 < u < PI1 + 0.4 else 0.82, i, 0.85, 1.1)
    if i < 12:
        put(GRA, u + 0.96, 1.05, i, 0.85, 1.15)
tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
gra = sum(len(p.vertices) - 2 for p in GRA.polygons)
print(
    f"FSPRAGUE exterior rebuilt: {n_gone} objects ({old_tris} triangles) out,"
    f" 1 object ({tris} triangles, {len(ob.data.materials)} materials, letters {nl}) in,"
    f" 13 junipers of {len(JUN.polygons)} and 12 grass clumps of {gra} triangles;"
    f" Cafe Diem sign {sign_was} to {sign_now}"
)
