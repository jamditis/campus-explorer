# partridge_exterior.py (hlo-cepar): Partridge Hall (School of Nursing / The Graduate School),
# exterior rebuilt whole. Plan: the published OpenStreetMap outline. Ground, eave, ridge and flat
# roof heights: 3DEP LiDAR (NJ_NW6Co_2017, after the renovation). East and north sides: the
# architect's photos and photos of Dec. 1, 2026. No photo shows the south and west sides: they
# repeat the north side's rhythm (UNVERIFIED). Every older wall, roof and window object goes.
# Needs fronts.py beside it. Tag FPAR1.
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = globals().get("FRONTS_DIR") or os.path.dirname(
    os.path.abspath(sys._getframe().f_code.co_filename)
)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import fronts as fr  # noqa: E402

rect, arch, Frame, Wall = fr.rect, fr.arch, fr.Frame, fr.Wall
NAME = "Partridge Hall exterior (photos, LiDAR; S and W UNVERIFIED)"
GONE = [
    "CM_Partridge_E_arcade_back_wall_UNVERIFIED",
    "CM_Partridge_E_arcade_doors_windows_UNVERIFIED",
    "CM_Partridge_E_arcade_shed_roof_v2_UNVERIFIED",
    "CM_Partridge_E_arcade_v2_UNVERIFIED",
    "CM_Partridge_E_centre_arched_window_v2_UNVERIFIED",
    "Partridge_E_entry_door_pane_UNVERIFIED",
    "Partridge_W_entry_door_pane_UNVERIFIED",
    "TX Partridge core",
    "TX Partridge entrances at OSM",
    "TX Partridge precast frame",
    "TX Partridge roof screens",
    "TY Partridge E/W spandrel weathering",
    "WS25_Partridge_corner_brackets",
    "WS25_Partridge_eave_fascia",
    "WS25_Partridge_eave_soffit",
    "WS25_Partridge_frieze_skirt",
    "WS25_Partridge_hip_roof_E",
    "WS25_Partridge_hip_roof_N",
    "WS25_Partridge_hip_roof_S",
    "WS25_Partridge_hip_roof_W",
    "WS25_Partridge_ridge_hip_caps",
    "WS26_Partridge_infill_stucco",
    "WS26_Partridge_window_frames",
    "WS26_Partridge_window_glass",
]
TEST = bool(globals().get("PAR_TEST"))  # an empty scene while iterating
if any(o.name.startswith(NAME[:40]) for o in bpy.data.objects):
    raise SystemExit("FPAR1 already applied")
old, was = [], 0
if not TEST:
    for start in GONE:
        hit = [o for o in bpy.data.objects if o.name.startswith(start)]
        if len(hit) != 1:
            raise SystemExit(f"FPAR1 expected one object named {start!r}, found {len(hit)}")
        old += hit
    keep = (
        "CM_Partridge_E_arcade_floor_and_walk",
        "TY Partridge entrance steps",
        "TY Partridge W areaway",
        "TY_footway",
        "UG_Partridge_E_seam_fill",
    )
    for o in bpy.data.objects:
        if (
            "Partridge" in o.name
            and o.type == "MESH"
            and not o.hide_render
            and len(o.data.polygons)
            and o not in old
        ):
            if not o.name.startswith(keep):
                raise SystemExit(f"FPAR1 unexpected object {o.name!r}: add it to GONE or to keep")
    was = sum(len(p.vertices) - 2 for o in old if not o.hide_render for p in o.data.polygons)
    names = {o.name for o in old}
    if "_OFF" in globals():  # merge208.py turns modifiers back on by object name
        _OFF[:] = [x for x in _OFF if x[0] not in names]  # noqa: F821
    COL = old[0].users_collection[0]
    for o in old:
        bpy.data.objects.remove(o)
else:
    COL = bpy.context.scene.collection


def plain(name, rgb, rough):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        s = m.node_tree.nodes["Principled BSDF"]
        s.inputs["Base Color"].default_value = (*rgb, 1)
        s.inputs["Roughness"].default_value = rough
        m.diffuse_color = (*rgb, 1)
    return name


M = dict(
    wall=plain("Partridge_stucco_cream_plain", (0.92, 0.86, 0.75), 0.85),
    trim=plain("Partridge_stucco_trim_plain", (0.93, 0.90, 0.82), 0.85),
    stone=plain("Partridge_base_block_plain", (0.74, 0.69, 0.59), 0.85),
    sill=plain("Partridge_base_cap_tan_plain", (0.66, 0.49, 0.30), 0.8),
    frame=plain("Partridge_frame_maroon_plain", (0.13, 0.018, 0.018), 0.5),
    wood=plain("Partridge_eave_maroon_plain", (0.16, 0.022, 0.02), 0.55),
    glass=plain("North_Feliciano_glass_dark", (0.05, 0.06, 0.07), 0.05),
    black=plain("North_lantern_black_metal", (0.03, 0.03, 0.03), 0.4),
    roof=plain("Partridge_roof_membrane_plain", (0.62, 0.62, 0.60), 0.8),
    floor=plain("Partridge_loggia_floor_plain", (0.24, 0.225, 0.20), 0.9),
    lamp=plain("Partridge_lantern_pane_plain", (0.75, 0.72, 0.62), 0.4),
)
M["dark"] = plain("Partridge_backing_dark_plain", (0.035, 0.04, 0.045), 0.9)
# the viewer casts no shade inside the loggia, so its walls are painted in shade: open and deep
M["shade"] = plain("Partridge_stucco_loggia_shade_plain", (0.36, 0.32, 0.265), 0.9)
M["shade_stone"] = plain("Partridge_base_loggia_shade_plain", (0.25, 0.23, 0.19), 0.9)
M["shade_cap"] = plain("Partridge_cap_loggia_shade_plain", (0.25, 0.18, 0.11), 0.9)
M["curb"] = plain("Partridge_low_concrete_plain", (0.66, 0.63, 0.56), 0.85)
M["tile"] = fr.roof_tile()
b = fr.Build(NAME, M)

# ---------------------------------------------------------------- plan: e metres east of the
# pavilion fronts, s north of
# the south-east corner. Heights are the model's own (the frames stand at z = 0).
ANG = math.radians(-3.65)
EX, NO = Vector((math.cos(ANG), math.sin(ANG), 0)), Vector((-math.sin(ANG), math.cos(ANG), 0))
L, W, PE, PN = (
    41.1,
    30.5,
    9.6,
    8.0,
)  # length, depth, pavilion widths on the long and the short sides
RE, RW, RN = 1.55, 1.6, 0.3  # how far the middles stand back
SE = Vector((-67.09, 276.48, 0)) - NO * L
Z0, ZG, ZP, ZS = (
    139.3,
    140.05,
    141.38,
    152.1,
)  # foot under ground, ground, plinth top, string course
SOF, EAVE, RIDGE, FLAT, OUT = 154.3, 154.68, 158.65, 155.5, 1.9


def pt(e, s, z=0.0):
    return SE + EX * e + NO * s + Vector((0, 0, z))


east, north = Frame(pt(0, 0), EX), Frame(pt(0, L), NO)
west, south = Frame(pt(-W, L), -EX), Frame(pt(-W, 0), -NO)
LOOP = [
    (0, 0),
    (0, PE),
    (-RE, PE),
    (-RE, L - PE),
    (0, L - PE),
    (0, L),
    (-PN, L),
    (-PN, L - RN),
    (PN - W, L - RN),
    (PN - W, L),
    (-W, L),
    (-W, L - PE),
    (RW - W, L - PE),
    (RW - W, PE),
    (-W, PE),
    (-W, 0),
    (PN - W, 0),
    (PN - W, RN),
    (-PN, RN),
    (-PN, 0),
]


def offset(loop, k):
    """The right-angled outline moved out by k metres (in, if negative)."""
    out, n = [], len(loop)
    for i in range(n):
        p, q, r = loop[i - 1], loop[i], loop[(i + 1) % n]
        x = y = 0
        for a, c in ((p, q), (q, r)):
            dx, dy = c[0] - a[0], c[1] - a[1]
            m = math.hypot(dx, dy)
            x, y = x + dy / m, y - dx / m
        out.append((q[0] + x * k, q[1] + y * k))
    return out


# ---------------------------------------------------------------- roof: a tiled ring round a flat
# middle
def ring(a, za, c, zc, mat, flip=False):
    for i in range(len(a)):
        j = (i + 1) % len(a)
        q = [pt(*a[i], za), pt(*a[j], za), pt(*c[j], zc), pt(*c[i], zc)]
        b.face(q[::-1] if flip else q, mat)


def cap(p, q, w=0.17, h=0.1):
    """A row of ridge tiles along a hip or ridge."""
    d = (q - p).normalized()
    x = d.cross(Vector((0, 0, 1))).normalized() * w
    up = Vector((0, 0, h))
    lo = Vector((0, 0, -0.06))
    b.face([p + x + lo, q + x + lo, q + up, p + up], "tile")
    b.face([p + up, q + up, q - x + lo, p - x + lo], "tile")


def roof():
    run = 5.88
    e0, e1, rg = offset(LOOP, OUT), offset(LOOP, OUT - 0.1), offset(LOOP, OUT - run)
    ring(LOOP, SOF, e1, SOF, "wood", True)
    ring(e1, SOF, e0, SOF + 0.14, "wood", True)
    ring(e0, SOF + 0.14, e0, EAVE, "wood")
    ring(e0, EAVE, rg, RIDGE, "tile")
    inner = offset(LOOP, OUT - run - 0.25)
    ring(rg, RIDGE, inner, RIDGE - 0.02, "roof")
    ring(inner, RIDGE - 0.02, inner, FLAT, "wall")
    fr.flat_roof(b, [tuple(pt(*p))[:2] for p in inner], FLAT, "roof")
    n = len(LOOP)
    for i in range(n):
        p, q, r = LOOP[i - 1], LOOP[i], LOOP[(i + 1) % n]
        if (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (
            r[0] - q[0]
        ) > 0:  # outside corner: a hip
            cap(pt(*e0[i], EAVE), pt(*rg[i], RIDGE))
        j = (i + 1) % n
        if math.dist(rg[i], rg[j]) > 0.5:
            cap(pt(*rg[i], RIDGE), pt(*rg[j], RIDGE))
    F = Frame(pt(0, 0), EX)
    for s in (9.2, 28.2):  # the two plant rooms on the flat middle
        b.box(F, s, s + 3.7, FLAT, 158.15, -21.5, -11.5, "roof", "d")
    b.box(F, 15.2, 18.2, FLAT, 157.0, -10.6, -8.6, "roof", "d")


# ---------------------------------------------------------------- pieces
def plinth(F, u0, u1, gaps=()):
    """Block base with its tan cap, left open at the gaps."""
    x = [u0] + [g for q in sorted(gaps) for g in q] + [u1]
    for a, c in zip(x[::2], x[1::2], strict=True):
        if c - a > 0.02:
            b.box(F, a, c, Z0, ZP, 0, 0.06, "stone", "bd")
            b.box(F, a - 0.02, c + 0.02, ZP, ZP + 0.1, 0, 0.1, "sill", "b")


def string(F, u0, u1, gaps=()):
    x = [u0] + [g for q in sorted(gaps) for g in q] + [u1]
    for a, c in zip(x[::2], x[1::2], strict=True):
        b.box(F, a, c, ZS, ZS + 0.12, 0, 0.08, "trim", "blr")


def lights(c, w, z0, top, gap=0.16, n=8):
    """Two lights side by side under one head; top(u) is the head's height."""
    out = []
    for a, e in ((c - w / 2, c - gap / 2), (c + gap / 2, c + w / 2)):
        out.append(
            [(a, z0), (e, z0)]
            + [(e + (a - e) * i / n, top(e + (a - e) * i / n)) for i in range(n + 1)]
        )
    return out


def two(w, c, wd, z0, z1, rows=1, **k):
    """A pair of plain lights with a stucco post between them."""
    for s in (
        rect(c - wd / 2, z0, wd / 2 - 0.08, z1 - z0),
        rect(c + 0.08, z0, wd / 2 - 0.08, z1 - z0),
    ):
        w.window(s, 0.2, cols=1, rows=rows, border=0.07, **k)


def bracket(F, u, out=1.45, h=1.15, w=0.2):
    """The big scrolled eave bracket."""
    v = SOF
    prof = [
        (0, v - h),
        (0.16, v - h),
        (0.24, v - h + 0.16),
        (0.3, v - h * 0.6),
        (0.52, v - h * 0.36),
        (out * 0.75, v - h * 0.26),
        (out, v - h * 0.24),
        (out, v),
        (0, v),
    ]
    b.poly(Frame(F.p(u + w / 2, 0), F.r), [[(-d, z) for d, z in prof][::-1]], "wood")
    b.poly(Frame(F.p(u - w / 2, 0), -F.r), [prof], "wood")
    for (d0, z0), (d1, z1) in zip(prof[:6], prof[1:7], strict=True):
        b.face(
            [
                F.p(u - w / 2, z0, d0),
                F.p(u + w / 2, z0, d0),
                F.p(u + w / 2, z1, d1),
                F.p(u - w / 2, z1, d1),
            ],
            "wood",
        )
    b.quad(F, u - w / 2, u + w / 2, v - h * 0.24, v, out, "wood")


def pipe(F, u, z0=ZG, z1=SOF - 0.45):
    """Square downpipe with its slanted neck from the gutter."""
    fr.downpipe(b, F, u, z0, z1, 0.13, "wood", 0.07)
    h = 0.07
    for s, o in ((-h, False), (h, True)):
        q = [
            F.p(u + s, z1, 0.07),
            F.p(u + s, z1, 0.2),
            F.p(u + s, EAVE - 0.1, OUT),
            F.p(u + s, SOF, OUT - 0.16),
        ]
        b.face(q[::-1] if o else q, "wood")
    b.face(
        [
            F.p(u - h, z1, 0.2),
            F.p(u + h, z1, 0.2),
            F.p(u + h, EAVE - 0.1, OUT),
            F.p(u - h, EAVE - 0.1, OUT),
        ],
        "wood",
    )
    b.face(
        [
            F.p(u + h, z1, 0.07),
            F.p(u - h, z1, 0.07),
            F.p(u - h, SOF, OUT - 0.16),
            F.p(u + h, SOF, OUT - 0.16),
        ],
        "wood",
    )


def outline(w, shape, wd=0.09, out=0.05):
    w.surround(shape, wd, out, "trim")


def panel(F, shape, wd=0.07, out=0.03):
    """A thin flat frame drawn on the wall: no side faces, they would be 3 cm."""
    o, n = fr.inset(shape, -wd), len(shape)
    for i in range(n):
        j = (i + 1) % n
        b.face([F.p(*o[i], out), F.p(*o[j], out), F.p(*shape[j], out), F.p(*shape[i], out)], "trim")


# ---------------------------------------------------------------- the pavilion with the arched
# windows
def pavilion(F, u0, u1):
    c = (u0 + u1) / 2
    w = Wall(b, F, rect(u0, Z0, u1 - u0, SOF - Z0))
    # ground floor: a round niche with a pair of lights under a flatter head
    sill, r = 141.0, 1.78
    niche = arch(c - r, sill, 2 * r, 0.5, n=16)
    w.hole(niche, 0.28)
    back = F.moved(d=-0.28)
    k = Wall(b, back, niche)
    for s in lights(
        c, 2.2, sill + 0.04, lambda u: 141.5 + math.sqrt(1.64**2 - (u - c) ** 2) - 0.06
    ):
        k.window(s, 0.14, cols=1, rows=[0.45, 0.87], border=0.07)
    k.build()
    b.box(F, c - r - 0.02, c + r + 0.02, sill - 0.1, sill, 0, 0.05, "sill", "b")
    b.box(F, c - r, c + r, Z0, sill - 0.1, 0, 0.02, "stone", "bdlr")
    plinth(F, u0, u1, [(c - r, c + r)])
    hood = arch(c - r, ZP + 0.1, 2 * r, 0.02, n=16)
    up = arch(c - r - 0.13, ZP + 0.1, 2 * r + 0.26, 0.02, n=16)
    for i in range(2, len(hood) - 1):
        b.face(
            [
                F.p(*hood[i], 0.05),
                F.p(*up[i], 0.05),
                F.p(*up[i + 1], 0.05),
                F.p(*hood[i + 1], 0.05),
            ],
            "trim",
        )
        b.face(
            [F.p(*up[i], 0.05), F.p(*up[i], 0), F.p(*up[i + 1], 0), F.p(*up[i + 1], 0.05)], "trim"
        )
    # second and third floors in one tall frame
    for z0, z1 in ((144.72, 146.42), (148.4, 150.1)):
        two(w, c, 2.24, z0, z1)
        b.box(F, c - 1.3, c + 1.3, z0 - 0.12, z0, 0, 0.1, "trim", "b")
        b.box(F, c - 1.3, c + 1.3, z1 + 0.02, z1 + 0.14, 0, 0.06, "trim", "b")
    for a in (c - 1.3, c + 1.18):
        b.box(F, a, a + 0.12, 144.6, 150.24, 0, 0.06, "trim", "btd")
    for a in (c - 1.06, c + 0.12):
        panel(F, rect(a + 0.12, 146.9, 0.7, 1.05))
    b.box(F, c - 1.52, c + 1.52, 143.75, 143.95, 0, 0.12, "trim", "b")
    b.box(F, c - 1.52, c + 1.52, 150.62, 150.76, 0, 0.12, "trim", "b")
    for a in (c - 1.5, c + 1.44):
        b.box(F, a, a + 0.06, 143.95, 150.62, 0, 0.05, "trim", "btd")
    # top floor: the arched pair in its moulded surround
    r, z0, zs = 1.08, 151.85, 152.85
    for s in lights(c, 2 * r, z0, lambda u: zs + math.sqrt(max(r * r - (u - c) ** 2, 0)), 0.14):
        w.window(s, 0.2, cols=1, rows=[0.53], border=0.07)
    i0, i1 = (
        arch(c - r - 0.1, z0 - 0.08, 2 * r + 0.2, zs - z0 + 0.08, n=16),
        arch(c - 1.5, z0 - 0.42, 3.0, zs - z0 + 0.42, n=16),
    )
    for i in range(len(i0)):
        j = (i + 1) % len(i0)
        b.face([F.p(*i1[i], 0.09), F.p(*i1[j], 0.09), F.p(*i0[j], 0.09), F.p(*i0[i], 0.09)], "trim")
    b.edge(F, i1, 0, 0.09, "trim")
    b.edge(F, i0, 0, 0.09, "trim", inward=True)
    for s in (-1, 1):
        a = c + s * 1.58
        b.box(F, a - 0.12, a + 0.12, 152.78, 153.12, 0, 0.12, "trim", "b")
    string(F, u0, u1, [(c - 1.5, c + 1.5)])
    w.build()
    for u in (0.4, 0.95, PE - 1.25, PE - 0.7):
        bracket(F, u0 + u)


# ---------------------------------------------------------------- the plaza front between the
# pavilions
def letters(F, text, u, z, width, d):
    cu = bpy.data.curves.new("PAR_letters", "FONT")
    cu.body, cu.align_x, cu.resolution_u = text, "CENTER", 1
    ob = bpy.data.objects.new("PAR_letters", cu)
    me = ob.to_mesh()
    x = [v.co.x for v in me.vertices]
    k = width / (max(x) - min(x))
    for p in me.polygons:
        b.face(
            [
                F.p(u + me.vertices[i].co.x * k, z + me.vertices[i].co.y * k * 1.45, d)
                for i in p.vertices
            ],
            "black",
        )
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


def lantern(F, u, z):
    b.box(F, u - 0.05, u + 0.05, z - 0.28, z + 0.18, 0, 0.05, "black", "bd")
    b.box(F, u - 0.03, u + 0.03, z - 0.2, z - 0.14, 0.05, 0.28, "black", "bt")
    b.box(F, u - 0.11, u + 0.11, z - 0.14, z + 0.22, 0.12, 0.34, "lamp", "td")
    b.box(F, u - 0.14, u + 0.14, z + 0.22, z + 0.28, 0.09, 0.37, "black", "")
    b.box(F, u - 0.12, u + 0.12, z - 0.18, z - 0.14, 0.11, 0.35, "black", "")
    for s in (-0.12, 0.1):
        b.box(F, u + s, u + s + 0.02, z - 0.14, z + 0.22, 0.33, 0.35, "black", "btd")


def plaza_middle():
    F, c, hw = east.moved(d=-RE), L / 2, 2.32
    u0, u1 = PE, L - PE
    zl = 143.7
    w = Wall(b, F, rect(u0, zl, u1 - u0, SOF - zl))
    for s in (-1, 1):
        for u in (4.55, 7.25, 9.95):
            q = rect(c + s * u - 0.4, 152.3, 0.8, 1.4)
            w.window(q, 0.2, cols=1, rows=1, border=0.07)
            outline(w, q)
        for z in (145.3, 148.4):
            q = rect(c + s * 7.25 - 0.76, z, 1.52, 1.52)
            w.window(q, 0.2, cols=2, rows=2, border=0.08)
            outline(w, q, 0.12)
            b.box(F, c + s * 7.25 - 0.95, c + s * 7.25 + 0.95, z - 0.16, z, 0, 0.12, "trim", "b")
    great = arch(c - hw, 147.75, 2 * hw, 2.0, 1.45, n=20)
    w.window(great, 0.28, cols=4, rows=[0.6], border=0.11, bar=0.08)
    b.box(F, c - hw - 0.1, c + hw + 0.1, 147.5, 147.75, 0, 0.13, "trim", "b")
    w.window(rect(c - hw, 144.95, 2 * hw, 1.5), 0.28, cols=4, rows=1, border=0.11, bar=0.08)
    for s in (-1, 1):  # the thin pilasters of the middle bay
        a = c + s * 2.78
        b.box(F, a - 0.16, a + 0.16, 144.8, 153.86, 0, 0.07, "trim", "bd")
        b.box(F, a - 0.07, a + 0.07, 144.8, 153.86, 0.07, 0.11, "trim", "bd")
    q = rect(c - 0.37, 152.38, 0.74, 0.92)
    w.window(q, 0.2, cols=2, rows=2, border=0.07)
    foil = fr.quatrefoil(c, 152.84, 1.0)
    b.poly(F, [foil, q], "trim", 0.07)
    b.edge(F, foil, 0, 0.07, "trim")
    b.edge(F, q, 0, 0.07, "trim", inward=True)
    string(F, u0, u1, [(c - 2.94, c + 2.94)])
    b.box(F, u0, u1, 153.86, SOF, 0, 0.09, "trim", "blrt")
    w.build()
    # the loggia: five arches, a shed roof over them, doors and names on the wall behind
    pitch, z1, deep = (u1 - u0) / 5.08, 143.72, 3.3
    cs = [c + (i - 2) * pitch for i in range(5)]
    A = east.moved(v=ZG, d=-0.12)
    fr.arcade(b, A, u0, u1, z1 - ZG, cs, 3.72, 1.36, thick=0.5, base=ZP - ZG, n=16)
    for i in range(6):
        lantern(east.moved(d=-0.12), min(max(c + (i - 2.5) * pitch, u0 + 0.3), u1 - 0.3), 142.85)
    fr.pent(
        b,
        F,
        u0 - 0.04,
        u1 + 0.04,
        z1 - 0.2,
        145.0,
        RE + 0.5,
        ends=(0, 0),
        fascia=0.24,
        mat="tile",
        soffit="wood",
    )
    B = east.moved(d=-deep)
    b.quad(B, u0, u1, Z0, z1, 0, "shade")
    b.face(
        [
            east.p(u0, ZG + 0.08, -deep),
            east.p(u0, ZG + 0.08, 0),
            east.p(u1, ZG + 0.08, 0),
            east.p(u1, ZG + 0.08, -deep),
        ],
        "floor",
    )
    b.face(
        [
            east.p(u0, z1 - 0.01, 0),
            east.p(u0, z1 - 0.01, -deep),
            east.p(u1, z1 - 0.01, -deep),
            east.p(u1, z1 - 0.01, 0),
        ],
        "shade",
    )
    for u, right in ((u0, True), (u1, False)):
        S = east.side(u, right)
        a = (0, deep) if right else (-deep, 0)
        b.quad(S, *a, Z0, z1, 0, "shade")
        b.quad(S, *a, Z0, ZP, 0.04, "shade_stone")
    dz, end = ZG + 0.08, 0.96
    b.box(B, u0, c - 1.72, Z0, ZP, 0, 0.05, "shade_stone", "bdl")
    b.box(B, c + 1.72, u1, Z0, ZP, 0, 0.05, "shade_stone", "bdr")
    b.box(B, u0, c - 1.72, ZP, ZP + 0.1, 0, 0.09, "shade_cap", "bl")
    b.box(B, c + 1.72, u1, ZP, ZP + 0.1, 0, 0.09, "shade_cap", "br")
    for s in (-1, 1):
        a = c - 1.68 if s < 0 else c + 0.1
        fr.doors(b, B, a, a + 1.58, dz, 2.62, 2, 0.06, panes=(1, 2), stile=0.15)
        for k in (-0.07, 0.07):
            b.box(
                B,
                a + 0.79 + k - 0.015,
                a + 0.79 + k + 0.015,
                dz + 0.5,
                dz + 2.2,
                0.1,
                0.13,
                "lamp",
                "btd",
            )
        a = cs[0] - 1.35 if s < 0 else cs[4] + 1.35 - end
        fr.doors(b, B, a, a + end, dz, 2.4, 1, 0.1, panes=(1, 2), stile=0.16)
    b.quad(B, c - 0.1, c + 0.1, dz, dz + 2.62, 0.06, "frame")
    letters(B, "SCHOOL OF NURSING", cs[1], 142.0, 1.95, 0.02)
    letters(B, "THE GRADUATE SCHOOL", cs[3], 142.0, 2.2, 0.02)
    P = east
    pipe(P, u0 - 0.22)
    pipe(P, u1 + 0.22)


# ---------------------------------------------------------------- sides with rows of windows
def top_window(w, c):
    q = rect(c - 0.4, 152.3, 0.8, 1.4)
    w.window(q, 0.2, cols=1, rows=1, border=0.07)
    outline(w, q)


def wide_window(w, F, c, z0, h=1.7, wd=1.36):
    q = rect(c - wd / 2, z0, wd, h)
    w.window(q, 0.2, cols=2, rows=1, border=0.08, bar=0.07)
    panel(F, q, 0.11, 0.02)
    b.box(F, c - wd / 2 - 0.14, c + wd / 2 + 0.14, z0 - 0.12, z0, 0, 0.11, "trim", "bd")


def short_pavilion(F, u0, u1, corner):
    """Corner piece of a short side. corner: 0 the building's corner is at u0, 1 at u1."""
    xs = [1.77, 4.1, 6.43]
    xs = [u0 + x for x in xs] if corner == 0 else [u1 - x for x in xs]
    w = Wall(b, F, rect(u0, Z0, u1 - u0, SOF - Z0))
    for c in xs:
        top_window(w, c)
        wide_window(w, F, c, 148.4)
        wide_window(w, F, c, 144.72)
        wide_window(w, F, c, 141.05, 1.9)
        panel(F, rect(c - 0.97, 144.2, 1.94, 6.7), 0.06, 0.04)
        panel(F, rect(c - 0.5, 146.95, 1.0, 1.0))
    plinth(F, u0, u1, [(c - 0.68, c + 0.68) for c in xs])
    for c in xs:
        b.box(F, c - 0.68, c + 0.68, Z0, 140.93, 0, 0.06, "stone", "bdlr")
    string(F, u0, u1)
    w.build()
    for u in (0.4, 0.95, PN - 1.15, PN - 0.6):
        bracket(F, u0 + u if corner == 0 else u1 - u)
    pipe(F, u1 - 0.14 if corner == 0 else u0 + 0.14)


def middle(F, u0, u1, xs, doorways=()):
    """Plain middle of a side: one row of small top windows over rows of wide ones."""
    w = Wall(b, F, rect(u0, Z0, u1 - u0, SOF - Z0))
    gaps = []
    for c in xs:
        top_window(w, c)
        wide_window(w, F, c, 148.4)
        wide_window(w, F, c, 144.72)
        if c in doorways:
            z = ZG + 0.05
            w.hole(rect(c - 0.95, z, 1.9, 2.75), 0.5)
            fr.doors(b, F, c - 0.95, c + 0.95, z, 2.75, 2, -0.48, panes=(1, 2), stile=0.15)
            panel(F, rect(c - 0.95, z, 1.9, 2.75), 0.16, 0.07)
            gaps.append((c - 1.1, c + 1.1))
        else:
            wide_window(w, F, c, 141.05, 1.9)
            gaps.append((c - 0.68, c + 0.68))
            b.box(F, c - 0.68, c + 0.68, Z0, 140.93, 0, 0.06, "stone", "bdlr")
    plinth(F, u0, u1, gaps)
    string(F, u0, u1)
    b.box(F, u0, u1, 153.92, SOF, 0, 0.07, "trim", "blrt")
    w.build()


def short_side(F, doorways=()):
    short_pavilion(F, 0, PN, 0)
    short_pavilion(F, W - PN, W, 1)
    xs = [9.4, 11.45, 13.5]
    middle(F.moved(d=-RN), PN, W - PN, xs + [W - x for x in xs], doorways)


def west_side():
    pavilion(west, 0, PE)
    pavilion(west, L - PE, L)
    m = L / 2
    xs = [
        m + s * x for x in (1.2, 3.6, 7.4, 9.7) for s in (-1, 1)
    ]  # doors where the two stairs arrive
    F = west.moved(d=-RW)
    middle(F, PE, L - PE, xs, (xs[4], xs[5]))
    pipe(west, PE - 0.22)
    pipe(west, L - PE + 0.22)


def returns():
    """The narrow walls where a middle stands back."""
    n = len(LOOP)
    for i in range(n):
        (e0, s0), (e1, s1) = LOOP[i], LOOP[(i + 1) % n]
        if math.hypot(e1 - e0, s1 - s0) > 2:
            continue
        b.face([pt(e0, s0, Z0), pt(e1, s1, Z0), pt(e1, s1, SOF), pt(e0, s0, SOF)], "wall")
        if e0 < -20 and abs(e1 - e0) > 1:
            o = NO * (-1 if e1 > e0 else 1) * 0.05
            b.face(
                [pt(e0, s0, Z0) + o, pt(e1, s1, Z0) + o, pt(e1, s1, ZP) + o, pt(e0, s0, ZP) + o],
                "stone",
            )


def backing():
    """One dark plane behind each wall's glass, so nobody looks through the empty building."""
    k = 0.62
    for F, u0, u1, d, z in (
        (east, 0, PE, 0, Z0),
        (east, L - PE, L, 0, Z0),
        (east, PE, L - PE, RE, 143.72),
        (west, 0, PE, 0, Z0),
        (west, L - PE, L, 0, Z0),
        (west, PE, L - PE, RW, Z0),
    ):
        b.quad(F, u0 + (k if u0 == 0 else 0), u1 - (k if u1 == L else 0), z, SOF, -d - k, "dark")
    for F in (north, south):
        for u0, u1, d in ((0, PN, 0), (PN, W - PN, RN), (W - PN, W, 0)):
            b.quad(
                F, u0 + (k if u0 == 0 else 0), u1 - (k if u1 == W else 0), Z0, SOF, -d - k, "dark"
            )


pavilion(east, 0, PE)
pavilion(east, L - PE, L)
plaza_middle()
short_side(north)
short_side(south, (9.4,))  # the footway from the south ends at this landing
west_side()
returns()
backing()
roof()
new = b.tris()
ob = b.finish(COL)

# The walk south of the plaza climbed the lawn's upright edge in white teeth (y 248.1, the lawn
# stands 0.65 m above the walk). One straight low wall covers that edge, its foot under the ground.
k = fr.Build("Plaza lawn edge wall (over the walk's torn edge; form UNVERIFIED)", M)
k.box(Frame((-36.3, 248.44, 0), (0, 1)), -12.9, 0, 137.2, 138.42, -0.46, 0, "curb", "d")
k.finish(COL)
print(
    f"FPAR1 Partridge Hall: {len(old)} old objects ({was} triangles) out, "
    f"one new object of {new} triangles, "
    f"{len(b.slots)} materials",
    flush=True,
)
