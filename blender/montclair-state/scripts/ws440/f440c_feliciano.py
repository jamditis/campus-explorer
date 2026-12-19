# f_feliciano.py (hlo-cefel): Feliciano School of Business built again from the architect's elevations and photos.
# The main front with the two towers, the arcade and the arched entrance faces EAST, toward the round lawn (photos and
# aerial image); the model had it on the south side. South gets its own front: the pavilion with the quatrefoil, the red
# pergola and the tall arches. All older wall, roof and window objects of the building go, so nothing lies double.
# Sizes: published footprint; floor levels and bays from the elevation drawings (they fit the footprint within 0.1 m).
# The west side has no photo: it repeats the language of the north and south sides (UNVERIFIED).
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(sys._getframe().f_code.co_filename))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import fronts as fr  # noqa: E402

rect, arch, disc = fr.rect, fr.arch, fr.disc

# ---------------------------------------------------------------- what goes
GONE = [
    "CM_Feliciano_eaves_clean_UNVERIFIED", "CM_Feliciano_entrance_doors_closed_UNVERIFIED",
    "Feliciano School of Business walls", "Feliciano School of Business roof (LiDAR)",
    "Feliciano south entrance pavilion (pref_feliciano_07/08 + ortho", "Feliciano pavilion footing + door threshold",
    "PG_feliciano_bay_infill_east_cheek", "PG_feliciano_bay_infill_facade", "PI_Feliciano_east_base_course_UNVERIFIED",
    "PN_Feliciano_tier_windows_UNVERIFIED", "PO_Feliciano_gutters_downpipes_UNVERIFIED",
    "PO_Feliciano_RTUs_drains_UNVERIFIED", "PR_Feliciano_downpipe_brackets_splash_UNVERIFIED",
    "WS254_W63e_Feliciano_E_entrance_doors_UNVERIFIED", "WS254_W63e_recess_stairs_landing_to_wall_UNVERIFIED",
    "WS254_W63e_flightA_W_cheek_UNVERIFIED",
]
GONE_PREFIX = [  # (start of the name, how many the release has)
    ("ek coping caps Feliciano", 1), ("el coping strips Feliciano", 1), ("Feliciano arcade ", 2),
    ("Feliciano east arcade back walls", 1), ("Feliciano pent roof ", 2), ("Feliciano windows ", 8),
    ("PJ_Feliciano_", 6), ("PN_Feliciano_hip_roof_", 7), ("PN_Feliciano_tier_1", 6),
]
MOVE = ["Feliciano lettering \"FELICIANO\"", "Feliciano lettering \"SCHOOL OF BUSINESS\"", "Feliciano date stone \"2015\" east",
        "Feliciano date stone \"2015\" west"]


def one(start):
    hit = [o for o in bpy.data.objects if o.name == start] or [o for o in bpy.data.objects if o.name.startswith(start)]
    if len(hit) != 1:
        raise SystemExit(f"FHCEFEL expected one object named {start!r}, found {len(hit)}")
    return hit[0]


old = [one(n) for n in GONE]
for start, n in GONE_PREFIX:
    hit = [o for o in bpy.data.objects if o.name.startswith(start) and o not in old]
    if len(hit) != n:
        raise SystemExit(f"FHCEFEL expected {n} objects named {start!r}, found {[o.name for o in hit]}")
    old += hit
moved = [one(n) for n in MOVE]
COL = one("Feliciano School of Business walls").users_collection[0]
was = sum(len(p.vertices) - 2 for o in old if not o.hide_render for p in o.data.polygons)
names = {o.name for o in old}
if "_OFF" in globals():                                       # merge208.py turns modifiers back on by object name
    _OFF[:] = [x for x in _OFF if x[0] not in names]  # noqa: F821
for o in old:
    bpy.data.objects.remove(o)


def cut(name, inside):
    """Take the faces of a campus-wide object out where `inside(X, Y, z)` holds, in the building's own axes."""
    o = one(name)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    gone = [f for f in bm.faces if inside(*local(o.matrix_world @ f.calc_center_median()))]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    print("FHCEFEL cut", len(gone), "faces from", o.name)


# ---------------------------------------------------------------- materials (plain colours)
def plain(name, rgb, rough=0.6):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (*rgb, 1)
        p.inputs["Roughness"].default_value = rough
        m.diffuse_color = (*rgb, 1)
    return name


MAROON = plain("Feliciano_maroon_paint", (0.27, 0.06, 0.052), 0.5)
ROOF = plain("Feliciano_roof_white_membrane", (0.58, 0.58, 0.56), 0.9)  # bright white in the aerial image
GLASS = plain("Feliciano_window_dark", (0.07, 0.084, 0.098), 0.12)
TRIM = plain("Feliciano_trim_light", (0.80, 0.775, 0.72), 0.8)
CONC = "North_Feliciano_paving_concrete"
b = fr.Build("Feliciano School of Business", dict(frame=MAROON, wood=MAROON, roof=ROOF, floor=CONC, glass=GLASS, trim=TRIM, tile=fr.roof_tile()))

# ---------------------------------------------------------------- the building's own axes
E, N = Vector((0.9982, -0.0599, 0)).normalized(), Vector((0.0599, 0.9982, 0)).normalized()
Z0 = 139.05                                                  # first floor
O = Vector((-195.0, 172.1, Z0))                              # main corner of the published footprint
LOW = -5.6                                                   # under the lower plaza (134.1)


def xy(X, Y):
    p = O + E * X + N * Y
    return p.x, p.y


def Ea(X): return fr.Frame(O + E * X, E)                     # faces east,  u = Y
def So(Y): return fr.Frame(O + N * Y, -N)                    # faces south, u = X
def We(X): return fr.Frame(O + E * X, -E)                    # faces west,  u = -Y
def No(Y): return fr.Frame(O + N * Y, N)                     # faces north, u = -X


def medallion(F, u, v, r):
    """The round plaster medallion: a raised ring with a cross."""
    o, i = disc(u, v, r, 20), disc(u, v, r - .1, 20)
    for k in range(20):
        j = (k + 1) % 20
        b.face([F.p(*o[k], .06), F.p(*o[j], .06), F.p(*i[j], .06), F.p(*i[k], .06)], "trim")
    b.edge(F, o, 0, .06, "trim")
    b.edge(F, i, 0, .06, "trim", inward=True)
    b.quad(F, u - .04, u + .04, v - r + .1, v + r - .1, .045, "trim")
    b.quad(F, u - r + .1, u + r - .1, v - .04, v + .04, .05, "trim")


def cope(F, top, w, out, back):
    """Copings of a stepped gable: one on each shoulder, one along the ledge and the crown. `top` runs right to left."""
    n = len(top)
    (r0, v0), (r1, _) = top[0], top[1]
    (l1, _), (l0, _) = top[n - 2], top[n - 1]
    fr.outline_coping(b, F, [(l0 - .12, v0), (l1 + .02, v0)], w=w, out=out, back=back)
    fr.outline_coping(b, F, [(r1 - .02, v0), (r0 + .12, v0)], w=w, out=out, back=back)
    mid = top[2:n - 2]
    mid = [(mid[0][0] + .12, mid[0][1])] + mid[1:-1] + [(mid[-1][0] - .12, mid[-1][1])]
    fr.outline_coping(b, F, mid, w=w, out=out, back=back)


def local(p):
    d = p - O
    return d.dot(E), d.dot(N), p.z


for name in ("el roof exhaust fan hoods", "Roof_hvac (DSM boxes", "Roof_vent"):      # stood on the older roof
    cut(name, lambda X, Y, z: -66 < X < 2 and -6 < Y < 50 and z > 140)
for name in ("WS255_W63f_Feliciano_E_wall_foot_paving", "WS257_W63k_Feliciano_E_walk_sawcut"):  # under the arcade floor and apron
    cut(name, lambda X, Y, z: (X < 1.0 and Y > 1) or (X < 6.8 and Y > 18.4))


ROWS = {2: 6.42, 3: 10.6, 4: 14.8}                           # window sills of floors 2 to 4
WH = 2.15
CORN = [(0, 0), (0, .07), (.22, .07), (.22, .13), (.5, .16), (.5, .24), (.78, .28), (.95, .40), (1.15, .40), (1.15, 0)]
LOWC = [(0, 0), (0, .07), (.2, .07), (.2, .13), (.45, .16), (.45, .24), (.62, .30), (.8, .30), (.8, 0)]
BELT = [(0, 0), (0, .07), (.16, .07), (.16, 0)]
CV = 17.95                                                   # foot of the main cornice
BAND_V, BAND_H = 19.2, 1.6                                   # top floor window band


def win(w, u, v, width=1.15, h=WH, sill=None):
    """The building's casement: a heavy cross and thin bars."""
    w.window(rect(u, v, width, h), depth=.2, cols=2, rows=[.25, .5], heavy=(0,), border=.11, bar=.05, sill=sill)
    us = (u + .09, u + width - .09)
    b.quad(w.F, *us, v + h * .74 - .065, v + h * .74 + .065, -.2 + .045, "frame")


def wins(w, uc, v, n, pitch, width=1.15, h=WH):
    for i in range(n):
        win(w, uc + (i - (n - 1) / 2) * pitch - width / 2, v, width, h)
    half = (n - 1) / 2 * pitch + width / 2 + .3
    w.sill(uc - half, uc + half, v, h=.13, out=.12, mat="trim")


def ribbon(w, u0, u1, v=BAND_V, h=BAND_H):
    n = max(2, round((u1 - u0) / 1.3))
    w.window(rect(u0, v, u1 - u0, h), depth=.2, cols=n, rows=[.62], heavy=tuple(range(n)), border=.07, bar=.09)


def tower_window(w, uc):
    w.window(rect(uc - 2.6, 19.3, 5.2, 3.35), depth=.2, cols=[1 / 6, 1 / 3, .5, 2 / 3, 5 / 6], rows=[.2, .4, .6, .8], heavy=(1, 3),
             border=.12, bar=.05)


def big_arch(w, uc, v, width, spring, solid=False):
    w.window(arch(uc - width / 2, v, width, spring), depth=.28, cols=6, rows=[.2, .4, .58, .76], heavy=(1, 3), border=.12, bar=.06,
             solid=solid)


def squares(w, uc, levels, s=.95):
    for v in levels:
        w.window(rect(uc - s / 2, v, s, s), depth=.2, cols=2, rows=2, border=.07, bar=.04)


# ================================================================ EAST
T, M, W = -2.3, -2.9, -2.6                                   # tower, middle and south wing planes
TW, TE = -11.7, T                                            # tower depth
S0, S1, N0, N1 = 2.0, 12.45, 34.6, 45.1                      # the towers along the front
TOP = 24.55
F = Ea(T)
for a, c in ((S0, S1), (N0, N1)):
    w = fr.Wall(b, F, rect(a, 4.3, c - a, TOP - 4.3))
    mid = (a + c) / 2
    for r in ROWS.values():
        wins(w, mid, r, 3, 2.1)
    tower_window(w, mid)
    w.build()
    fr.band(b, F, a, c, CV, CORN, mitre=(1, 1))
    fr.brackets(b, F, a + .5, c - .5, TOP, 4, out=1.2, h=.75, w=.2)
F = Ea(M)
w = fr.Wall(b, F, rect(S1, 4.3, N0 - S1, 21.9 - 4.3))
for r in ROWS.values():
    wins(w, 15.75, r, 2, 2.45, 1.1)
    wins(w, 31.3, r, 2, 2.45, 1.1)
    wins(w, 23.55, r, 3, 2.1)
for a, c in ((13.35, 18.4), (19.65, 27.45), (28.65, 33.7)):
    ribbon(w, a, c)
w.build()
fr.band(b, F, S1, N0, CV, CORN, ends=False)
MID = 21.45
fr.eave(b, F, S1 - .0, N0 + .0, MID, out=1.6, run=3.0, rise=2.45)
fr.brackets(b, F, 13.0, 34.05, MID, 4, out=1.15, h=.7, w=.2)
for u in (12.85, 34.2):
    fr.downpipe(b, F, u, 5.9, MID)

# arcade: floor, loggia, front wall, roof
b.box(Ea(0), 1.2, 46.0, LOW, 0, -3.6, .12, "stone", "bt")
b.box(Ea(0), 1.2, 18.6, LOW, 0, .12, 1.0, "stone", "bt")
for X0, X1, Y0, Y1 in ((-3.6, .12, 1.2, 46.0), (.12, 1.0, 1.2, 18.6), (.12, 1.6, 18.6, 28.5)):
    p = [Vector((*xy(x, y), Z0)) for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))]
    b.face(p, "floor")
b.box(Ea(0), 18.6, 28.5, LOW, 0, .12, 1.6, "stone", "bt")
b.face([Vector((*xy(x, y), Z0 + v)) for x, y, v in ((1.6, 18.6, 0), (6.8, 19.4, -.14), (6.8, 27.6, -.2), (1.6, 28.5, 0))], "floor")
G = Ea(M)
for (a, c), bays in (((1.2, 19.3), (4.62, 9.75, 14.95)), ((27.85, 46.0), (32.1, 37.3, 42.5))):
    w = fr.Wall(b, G, rect(a, 0, c - a, 4.45))
    for k, u in enumerate(bays):
        if u in (14.95, 32.1):                                   # the two bays next to the entrance have a medallion
            medallion(G, u, 2.75, .6)
            continue
        for s in (-1, 1):
            if u == 42.5 and s == 1:
                w.hole(rect(u + .25, 0.02, 1.2, 2.4), .12)
                fr.doors(b, G, u + .25, u + 1.45, .02, 2.4, 1, -.12, panes=(1, 1), kick=.5)
            else:
                w.window(rect(u + s * .95 - .78, .75, 1.56, 2.6), depth=.2, cols=3, rows=4, border=.07, bar=.04, solid=True)
    w.build()
    b.box(G, a, c, 0, .62, 0, .08, "stone", "bd")
    fr.arcade(b, Ea(0), a, c, 4.45, bays, 3.86, 2.0)
    for u in [bays[0] - 2.56] + [(p + q) / 2 for p, q in zip(bays, bays[1:])] + [bays[-1] + 2.56]:
        b.box(Ea(0), u - .07, u + .07, 2.8, 3.7, 0, .12, "North_lantern_black_metal", "b")
w = fr.Wall(b, So(1.2), rect(-3.6, 0, 3.6, 4.45)).build()
w = fr.Wall(b, No(46.0), rect(0, 0, 3.6, 4.45)).build()
fr.pent(b, G, .35, 19.3, 4.35, 6.1, 3.85, ends=(1, 0))
fr.pent(b, G, 27.85, 46.85, 4.35, 6.1, 3.85, ends=(0, 1))
fr.railing(b, Ea(0), 1.35, 12.2, 0, d=.85)
fr.railing(b, So(1.2), .1, .85, 0, d=-.1)

# entrance bay
X, a, c, uc = 1.2, 19.2, 27.95, 23.575
F = Ea(X)
SH, LD, CR = 9.35, 10.1, 11.35                                # shoulder, ledge and crown heights
half = [(4.375, SH), (3.15, SH), (3.15, LD), (2.35, LD), (2.05, LD + .1), (1.85, LD + .35)]
half += [(1.85 * fr.math.cos(fr.math.pi / 2 * i / 7), LD + .35 + (CR - LD - .35) * fr.math.sin(fr.math.pi / 2 * i / 7)) for i in range(1, 8)]
top = [(uc + u, v) for u, v in half] + [(uc - u, v) for u, v in half[-2::-1]]
w = fr.Wall(b, F, [(a, -.2), (c, -.2)] + top)
door = arch(uc - 2.55, -.12, 5.1, 5.69, n=20)
w.hole(door, .95)
ring = fr.inset(door, -.45)
for i in range(1, len(door)):                             # the raised band round the arch, not under the door
    j = (i + 1) % len(door)
    b.face([F.p(*ring[i], .09), F.p(*ring[j], .09), F.p(*door[j], .09), F.p(*door[i], .09)], "trim")
    b.face([F.p(*ring[i], .09), F.p(*ring[i], 0), F.p(*ring[j], 0), F.p(*ring[j], .09)], "trim")
    b.face([F.p(*door[i], 0), F.p(*door[i], .09), F.p(*door[j], .09), F.p(*door[j], 0)], "trim")
w.build()
medallion(F, uc, 9.75, .6)
for s in (So(a), No(c)):                                      # the two side walls
    sg = 1 if s.n.dot(N) < 0 else -1
    u = sorted((sg * -2.9, sg * X))
    fr.Wall(b, s, rect(u[0], -.2, u[1] - u[0], SH + .2)).build()
    b.box(s, *((u[0], u[1] - .1) if sg > 0 else (u[0] + .1, u[1])), SH, SH + .16, -1.2, .12, "sill", "")
# top of the bay, and the coping
b.face([Vector((*xy(x, y), Z0 + SH)) for x, y in ((-2.9, a), (X - .3, a), (X - .3, c), (-2.9, c))], "roof")
cope(F, top, .17, .13, .5)
B = fr.Frame(F.p(0, 0, -.5), -F.n)
b.poly(B, [[(-u, v) for u, v in [(a, SH), (c, SH)] + top[1:-1]][::-1]], "wall")
for u0, u1 in ((a - .06, uc - 2.5), (uc + 2.5, c + .06)):     # stone base of the two piers
    b.box(F, u0, u1, -.2, 2.0, -1.0, .14, "stone", "bd")
    b.box(F, u0 - .05, u1 + .05, 2.0, 2.14, -1.0, .2, "sill", "b")
for s, u in ((So(a), 1), (No(c), -1)):
    q = sorted((u * -2.9, u * X))
    b.box(s, q[0], q[1], -.2, 2.0, 0, .06, "stone", "bd")
b.face([F.p(u, .03, d) for u, d in ((uc - 2.55, 0.02), (uc + 2.55, 0.02), (uc + 2.55, -.95), (uc - 2.55, -.95))], "floor")
D = F.moved(d=-.95)
fr.glaze(b, D, door, 0, cols=[.262, .738], rows=[], heavy=(0, 1), border=.13, bar=.2)
b.quad(D, uc - 2.5, uc + 2.5, 3.6, 5.1, .06, "frame")        # the name panel
for v in (6.0, 6.75, 7.4):
    s = fr.span_u(fr.inset(door, .13), v)
    b.quad(D, s[0], s[1], v - .025, v + .025, .03, "frame")
for u in (uc - .62, uc, uc + .62, uc - 1.85, uc + 1.85):
    s = fr.span_v(fr.inset(door, .13), u)
    b.quad(D, u - .025, u + .025, 5.1, s[1], .035, "frame")
    b.quad(D, u - .025, u + .025, 2.65, 3.6, .035, "frame")
b.quad(D, uc - 2.5, uc + 2.5, 2.5, 2.68, .062, "frame")
fr.doors(b, D, uc - 1.2, uc + 1.2, 0.02, 2.5, 2, .06, panes=(2, 3))
fr.doors(b, D, uc - 2.5, uc - 1.2, 0.02, 2.5, 1, .06, panes=(2, 3), stile=.2)
fr.doors(b, D, uc + 1.2, uc + 2.5, 0.02, 2.5, 1, .06, panes=(2, 3), stile=.2)
for u in (uc - 3.55, uc + 3.55):                              # the two black lanterns
    b.box(F, u - .05, u + .05, 3.6, 3.75, 0, .4, "North_lantern_black_metal", "b")
    b.box(F, u - .17, u + .17, 3.75, 4.35, .2, .54, "North_lantern_black_metal", "")
    b.box(F, u - .08, u + .08, 4.35, 4.6, .29, .45, "North_lantern_black_metal", "d")

# south wing, its east face
F = Ea(W)
WT = 14.75
w = fr.Wall(b, F, rect(-5.6, LOW, 7.7, WT - LOW))
for r in (ROWS[2], ROWS[3]):
    for u in (-3.25, .3):
        win(w, u - .575, r)
        w.sill(u - .87, u + .87, r, h=.13, out=.12, mat="trim")
big_arch(w, -1.75, .3, 4.1, 1.15, solid=True)
w.build()
fr.band(b, F, -5.6, S0, WT - .8, LOWC, mitre=(1, 0), ends=False)
fr.band(b, F, -5.6, S0, 5.0, BELT, mitre=(1, 0), ends=False)
fr.band(b, F, -5.6, S0, 6.0, BELT, mitre=(1, 0), ends=False)
b.box(F, -5.66, 1.2, LOW, .2, 0, .06, "stone", "bd")
b.box(F, -5.7, 1.2, .2, .3, 0, .12, "sill", "b")
b.box(F, -5.6, -3.85, .3, .85, 0, .06, "stone", "bd")
b.box(F, .35, 1.2, .3, .85, 0, .06, "stone", "bd")
# stone planter at the foot of the wing, where an older stair climbed to a door that is not there
b.box(Ea(0), -5.0, 1.2, LOW, -2.75, -2.6, -.1, "stone", "bt")
b.box(Ea(0), -5.05, 1.2, -2.75, -2.6, -.5, 0, "sill", "")
b.face([Vector((*xy(x, y), Z0 - 2.8)) for x, y in ((-2.6, -5.0), (-.1, -5.0), (-.1, 1.2), (-2.6, 1.2))], "floor")

# towers: other sides, roofs
for F, hole in ((So(S0), 1), (No(S1), 0), (So(N0), 0), (No(N1), 0)):
    sg = 1 if F.n.dot(N) < 0 else -1
    u = sorted((sg * TW, sg * TE))
    w = fr.Wall(b, F, rect(u[0], 5.5, u[1] - u[0], TOP - 5.5))
    if hole:
        wins(w, -7.0, ROWS[4] + .25, 3, 2.1, h=1.9)
        tower_window(w, -7.0)
    w.build()
    fr.band(b, F, u[0], u[1], CV, CORN, mitre=(1, 1))
    fr.brackets(b, F, u[0] + .5, u[1] - .5, TOP, 4, out=1.2, h=.75, w=.2)
F = We(TW)
for a, c in ((S0, S1), (N0, N1)):
    fr.Wall(b, F, rect(-c, 14.0, c - a, TOP - 14.0)).build()
    fr.hip(b, Ea(T), a, c, TW - T, 0, TOP, 2.6, out=1.65, fascia=.36)

# stair tower behind the north tower
X, Y0, Y1 = -3.5, N1, 49.8
SV = 20.9
w = fr.Wall(b, Ea(X), rect(Y0, LOW, Y1 - Y0, SV - LOW))
squares(w, 47.5, (3.2, 7.4, 11.6, 15.8, 19.45))
w.build()
fr.Wall(b, No(Y1), rect(3.5, LOW, 8.1, SV - LOW)).build()
fr.Wall(b, We(-11.6), rect(-Y1, LOW, Y1 - Y0 + .1, SV - LOW)).build()
for F, u0, u1, m in ((Ea(X), Y0, Y1, (0, 1)), (No(Y1), 3.5, 11.6, (1, 1)), (We(-11.6), -Y1, -Y0, (1, 0))):
    fr.band(b, F, u0, u1, CV, CORN, mitre=m, ends=False)
    fr.band(b, F, u0, u1, 5.4, BELT, mitre=m, ends=False)
fr.brackets(b, No(Y1), 4.0, 11.1, SV, 4, out=1.2, h=.75, w=.2)
fr.hip(b, Ea(X), Y0 + 1.42, Y1, -8.1, 0, SV, 1.5, out=1.5, fascia=.34)

# ================================================================ SOUTH
MAINV, EAVE = 21.2, 21.2
XW, XS = -60.6, -49.9                                        # west end of the low wing and of the tall block


def tall_arch(w, uc, lo=-4.0, top=3.35, width=3.95):
    """Two-storey arch niche: a wide window below, a plain panel, the round window above."""
    F = w.F
    sh = arch(uc - width / 2, lo, width, top - lo - width / 2, n=16)
    w.hole(sh, .45)
    G = F.moved(d=-.45)
    lo_w, up = rect(uc - width / 2, lo, width, 2.45), arch(uc - width / 2, 0, width, top - width / 2, n=16)
    b.quad(G, uc - width / 2, uc + width / 2, lo + 2.45, 0, 0, "wall")
    fr.glaze(b, G, lo_w, 0, cols=6, rows=3, heavy=(1, 3), border=.1, bar=.05)
    fr.glaze(b, G, up, 0, cols=6, rows=[.22, .45, .7], heavy=(1, 3), border=.1, bar=.05)


F = So(1.0)
BAYS = (-40.35, -34.8, -29.2, -23.65)
w = fr.Wall(b, F, rect(-43.1, LOW, 22.6, MAINV - LOW))
for u in BAYS:
    for r in ROWS.values():
        wins(w, u, r, 2, 2.35, 1.1)
    tall_arch(w, u)
for u in BAYS:
    ribbon(w, u - 2.5, u + (2.5 if u != BAYS[-1] else 2.2))
w.build()
fr.band(b, F, -43.1, -20.5, CV, CORN, mitre=(0, 1), ends=False)
fr.brackets(b, F, -43.0, -20.7, EAVE, 5, out=1.15, h=.7, w=.2)
fr.downpipe(b, F, -20.9, 5.6, EAVE)
b.box(F, -43.1, -21.3, LOW, -4.05, 0, .07, "stone", "bd")
fr.pent(b, F, -44.6, -21.3, 4.1, 5.6, 1.25, ends=(1, 0))
for u in range(8):
    b.box(F, -43.5 + u * 3.05, -43.3 + u * 3.05, 3.85, 4.1, 0, .8, "wood", "bt")
# stair bay, a little back, and the block over the low wing
w = fr.Wall(b, So(1.25), rect(XS, LOW, XS * -1 - 43.1, MAINV - LOW))
squares(w, -45.2, (.75, 6.7, 11.0, 15.25, 19.5))
w.hole(rect(-46.0, -5.3, 1.05, 2.65), .12)
fr.doors(b, So(1.25), -46.0, -44.95, -5.3, 2.65, 1, -.12, panes=(1, 1), kick=.5)
w.build()
fr.band(b, So(1.25), XS, -43.1, CV, CORN, mitre=(1, 0), ends=False)
fr.Wall(b, We(-43.1), rect(-1.25, LOW, .25, MAINV - LOW)).build()
fr.Wall(b, We(-43.1), rect(-45.2, LOW, .25, MAINV - LOW)).build()
# west wing
F = So(1.0)
w = fr.Wall(b, F, rect(XW, LOW, 13.6, WT - LOW))
for u in (-57.0, -50.85):
    for r in (ROWS[2], ROWS[3]):
        wins(w, u, r, 2, 2.35, 1.1)
    tall_arch(w, u)
w.build()
b.box(F, XW, -47.0, LOW, -4.05, 0, .07, "stone", "bd")
fr.band(b, F, XW, -47.0, WT - .8, LOWC, mitre=(1, 0))
fr.pent(b, F, XW - .6, -46.5, 4.1, 5.6, 1.25, ends=(1, 1))
for u in range(5):
    b.box(F, XW + .3 + u * 3.1, XW + .5 + u * 3.1, 3.85, 4.1, 0, .8, "wood", "bt")
fr.Wall(b, Ea(-47.0), rect(1.0, LOW, .3, WT - LOW)).build()

# link between the tall block and the wing, and the two set-back top floors over it
w = fr.Wall(b, F, rect(-20.5, LOW, 5.9, WT - LOW))
for r in (ROWS[2] + .2, ROWS[3]):
    w.window(rect(-19.0, r, 2.2, 1.65), depth=.2, cols=4, rows=[.6], heavy=(1,), border=.07, bar=.04)
    w.sill(-19.3, -16.5, r, h=.13, out=.12, mat="trim")
w.build()
fr.band(b, F, -20.5, -14.7, WT - .8, LOWC, ends=False)
LK = 20.35
w = fr.Wall(b, So(3.5), rect(-20.5, 14.0, 8.9, LK - 14))
for u in (-19.0, -16.05, -13.1):
    win(w, u - .55, ROWS[4], 1.1)
    ribbon(w, u - 1.25, u + 1.25, 18.75, 1.4)
w.build()
fr.band(b, So(3.5), -20.5, TW, CV - .5, BELT, ends=False)
fr.eave(b, So(3.5), -20.5, TW, LK, out=1.5, run=3.0, rise=2.0, ends=(0, 0))
fr.brackets(b, So(3.5), -20.2, -12.0, LK, 4, out=1.1, h=.6, w=.18)

# south wing
F = So(-5.6)
w = fr.Wall(b, F, rect(-14.7, LOW, 12.1, WT - LOW))
for u in (-11.75, -6.2):
    wins(w, u, ROWS[2], 3, 1.5, 1.15)
    wins(w, u, ROWS[3], 2, 2.35)
    w.window(arch(u - 2.0, -.05, 4.0, 1.4, n=16), depth=.28, cols=6, rows=[.22, .45, .7], heavy=(1, 3), border=.1, bar=.05)
    w.window(rect(u - 2.0, -4.0, 4.0, 2.45), depth=.28, cols=6, rows=3, heavy=(1, 3), border=.1, bar=.05, sill=.1)
w.build()
fr.band(b, F, -14.7, W, WT - .8, LOWC, mitre=(1, 1), ends=False)
fr.band(b, F, -14.7, W, 5.0, BELT, mitre=(1, 1), ends=False)
fr.band(b, F, -14.7, W, 6.0, BELT, mitre=(1, 1), ends=False)
xs = (-14.7, -13.75, -9.75, -8.2, -4.2, W + .06)
for u0, u1 in zip(xs[::2], xs[1::2]):                         # stone piers between the openings
    b.box(F, u0, u1, LOW, .85, 0, .06, "stone", "bd")
    b.box(F, u0, u1, .85, .97, 0, .12, "sill", "bd")
w = fr.Wall(b, We(-14.7), rect(-1.0, LOW, 6.6, WT - LOW))
for r in (ROWS[2], ROWS[3]):
    wins(w, 2.4, r, 1, 2)
w.build()
fr.band(b, We(-14.7), -1.0, 5.6, WT - .8, LOWC, mitre=(0, 1), ends=False)

for u in (-11.75, -6.2):
    b.box(F, u - 2.0, u + 2.0, LOW, -4.14, 0, .06, "stone", "b")

# the pavilion with the two medallions
PV, a, c, uc = -6.1, -21.3, -14.9, -18.1
F = So(PV)
SH, LD, CR = 6.0, 6.55, 7.6
half = [(3.2, SH), (2.45, SH), (2.45, LD), (1.75, LD), (1.5, LD + .08), (1.35, LD + .28)]
half += [(1.35 * fr.math.cos(fr.math.pi / 2 * i / 6), LD + .28 + (CR - LD - .28) * fr.math.sin(fr.math.pi / 2 * i / 6)) for i in range(1, 7)]
top = [(uc + u, v) for u, v in half] + [(uc - u, v) for u, v in half[-2::-1]]
w = fr.Wall(b, F, [(a, LOW), (c, LOW)] + top)
w.window(fr.quatrefoil(uc, 3.15, 1.3), depth=.22, cols=4, rows=4, border=.08, bar=.045)
w.window(disc(uc, 6.05, .55), depth=.2, cols=2, rows=2, border=.07, bar=.05)
ent = rect(uc - 1.95, -5.2, 3.9, 3.65)
w.hole(ent, .35)
w.build()
G = F.moved(d=-.35)
fr.glaze(b, G, ent, 0, cols=4, rows=[.76], heavy=(1,), border=.08, bar=.07)
fr.doors(b, G, uc - 1.87, uc + 1.87, -5.2, 2.75, 4, .05, panes=(2, 3), stile=.14)
for u0, u1 in ((a - .06, uc - 1.95), (uc + 1.95, c + .06)):
    b.box(F, u0, u1, LOW, .85, 0, .07, "stone", "bd")
b.box(F, uc - 1.95, uc + 1.95, -1.55, .85, 0, .07, "stone", "b")
b.box(F, a - .1, c + .1, .85, .97, 0, .14, "sill", "bd")
for s in (We(a), Ea(c)):
    sg = 1 if s.n.dot(E) > 0 else -1
    u = sorted((sg * PV, sg * 1.0))
    fr.Wall(b, s, rect(u[0], LOW, u[1] - u[0], SH - LOW)).build()
    b.box(s, u[0], u[1], LOW, .85, 0, .06, "stone", "bd")
    b.box(s, u[0], u[1], SH, SH + .14, -.5, .12, "sill", "")
b.face([Vector((*xy(x, y), Z0 + SH)) for x, y in ((a, PV), (c, PV), (c, 1.0), (a, 1.0))], "roof")
cope(F, top, .15, .12, .45)
B = fr.Frame(F.p(0, 0, -.45), -F.n)
b.poly(B, [[(-u, v) for u, v in [(a, SH), (c, SH)] + top[1:-1]][::-1]], "wall")

# the red pergola over the lower entrance
F, P0, P1, OUT = So(PV), -21.9, -1.9, 3.5
for u in (-20.9, -15.3, -9.0, -3.2):
    b.box(F, u - .42, u + .42, LOW, -3.55, OUT - 1.1, OUT - .26, "stone", "d")
    b.box(F, u - .47, u + .47, -3.55, -3.43, OUT - 1.15, OUT - .21, "sill", "")
    b.box(F, u - .3, u + .3, -3.43, -.75, OUT - .98, OUT - .38, "wall", "dt")
    b.box(F, u - .08, u + .08, -2.6, -1.7, OUT - .38, OUT - .28, "North_lantern_black_metal", "b")
for d in (.35, OUT - .75):
    b.box(F, P0, P1, -.75, -.45, d, d + .16, "wood", "")
n = 26
for i in range(n):
    u = P0 + .15 + (P1 - P0 - .45) * i / (n - 1)
    b.box(F, u, u + .13, -.45, -.2, .1, OUT, "wood", "b")

# ================================================================ NORTH
F = No(45.2)                                                 # u = -X
XL = -25.5                                                   # where the tall block starts
w = fr.Wall(b, F, rect(11.6, LOW, -XL - 11.6, WT - LOW))
for u in (15.2, 21.9):
    for r in (ROWS[2], ROWS[3]):
        wins(w, u, r, 2, 2.6, 1.1)
for u in (14.9, 20.6):
    w.window(arch(u - 1.95, .2, 3.9, 1.35, n=16), depth=.45, cols=6, rows=[.22, .45, .7], heavy=(1, 3), border=.1, bar=.05, sill=.1)
w.build()
fr.band(b, F, 11.6, -XL, WT - .8, LOWC, ends=False)
w = fr.Wall(b, F, rect(-XL, LOW, 43.1 + XL, MAINV - LOW))
NB = (28.6, 34.5, 40.1)
for u in NB:
    for r in ROWS.values():
        wins(w, u, r, 2, 2.35, 1.1)
    ribbon(w, u - 2.45, u + 2.45)
for u in (33.8, 39.6):
    w.window(arch(u - 1.95, .2, 3.9, 1.35, n=16), depth=.45, cols=6, rows=[.22, .45, .7], heavy=(1, 3), border=.1, bar=.05, sill=.1)
for u in (36.7,):
    w.hole(rect(u - 1.0, -5.3, 2.0, 2.8), .15)
    fr.doors(b, F, u - 1.0, u + 1.0, -5.3, 2.8, 2, -.15, panes=(1, 1), kick=.5)
w.build()
fr.band(b, F, -XL, 43.1, CV, CORN, mitre=(1, 0), ends=False)
fr.brackets(b, F, -XL + .2, 43.0, EAVE, 4, out=1.15, h=.7, w=.2)
w = fr.Wall(b, No(44.95), rect(43.1, LOW, -XS - 43.1, MAINV - LOW))
squares(w, 45.0, (.75, 6.7, 11.0, 15.25, 19.5))
w.hole(rect(44.5, -5.3, 1.05, 2.6), .12)
fr.doors(b, No(44.95), 44.5, 45.55, -5.3, 2.6, 1, -.12, panes=(1, 1), kick=.5)
w.build()
fr.band(b, No(44.95), 43.1, -XS, CV, CORN, mitre=(0, 1), ends=False)
fr.downpipe(b, F, 43.3, 5.6, EAVE)
w = fr.Wall(b, F, rect(47.0, LOW, 13.6, WT - LOW))
for u in (51.0, 56.9):
    for r in (ROWS[2], ROWS[3]):
        wins(w, u, r, 2, 2.35, 1.1)
    w.window(arch(u - 1.95, .2, 3.9, 1.35, n=16), depth=.45, cols=6, rows=[.22, .45, .7], heavy=(1, 3), border=.1, bar=.05, sill=.1)
    w.hole(rect(u - 2.2, -5.4, 4.4, 3.7), .5)                    # dock doors
    b.quad(F, u - 2.2, u + 2.2, -5.4, -1.7, -.5, "frame")
    for k in range(1, 5):
        b.quad(F, u - 2.2, u + 2.2, -4.9 + k * .64 - .02, -4.9 + k * .64 + .02, -.48, "glass")
w.build()
fr.band(b, F, 47.0, -XW, WT - .8, LOWC, mitre=(0, 1))
fr.Wall(b, Ea(-47.0), rect(44.9, LOW, .3, WT - LOW)).build()
fr.pent(b, F, 11.6, 23.6, 4.1, 5.6, 1.25, ends=(0, 0))
fr.pent(b, F, 30.4, 44.6, 4.1, 5.6, 1.25, ends=(0, 1))
fr.pent(b, F, 46.5, -XW + .6, 4.1, 5.6, 1.25, ends=(1, 1))
# the small gabled bay on the north side
a, c, uc, PV = 23.6, 30.4, 27.0, 46.3
G = No(PV)
SH, LD, CR = 5.9, 6.45, 7.4
half = [(3.4, SH), (2.5, SH), (2.5, LD), (1.8, LD), (1.55, LD + .08), (1.4, LD + .28)]
half += [(1.4 * fr.math.cos(fr.math.pi / 2 * i / 6), LD + .28 + (CR - LD - .28) * fr.math.sin(fr.math.pi / 2 * i / 6)) for i in range(1, 7)]
top = [(uc + u, v) for u, v in half] + [(uc - u, v) for u, v in half[-2::-1]]
w = fr.Wall(b, G, [(a, LOW), (c, LOW)] + top)
w.window(arch(uc - 1.95, -1.2, 3.9, 2.75, n=16), depth=.6, cols=6, rows=[.17, .34, .5, .68, .84], heavy=(1, 3), border=.1, bar=.05)
w.hole(rect(uc - 1.5, -5.3, 3.0, 2.9), .3)
fr.doors(b, G, uc - 1.5, uc + 1.5, -5.3, 2.9, 2, -.3, panes=(2, 3))
w.build()
medallion(G, uc, 5.6, .5)
for u0, u1 in ((a - .06, uc - 1.95), (uc + 1.95, c + .06)):
    b.box(G, u0, u1, LOW, .85, 0, .07, "stone", "bd")
    b.box(G, u0, u1, .85, .97, 0, .12, "sill", "bd")
for s in (Ea(-a), We(-c)):
    sg = 1 if s.n.dot(E) > 0 else -1
    u = sorted((sg * 45.2, sg * PV))
    fr.Wall(b, s, rect(u[0], LOW, u[1] - u[0], SH - LOW)).build()
b.face([Vector((*xy(x, y), Z0 + SH)) for x, y in ((-c, 45.2), (-a, 45.2), (-a, PV), (-c, PV))], "roof")
cope(G, top, .15, .12, .45)
B = fr.Frame(G.p(0, 0, -.45), -G.n)
b.poly(B, [[(-u, v) for u, v in [(a, SH), (c, SH)] + top[1:-1]][::-1]], "wall")
# set-back top floor of the low part
w = fr.Wall(b, No(42.7), rect(-TW, 14.0, -XL + TW, LK - 14))
for u in (15.2, 21.9):
    ribbon(w, u - 2.8, u + 2.8, 18.5, 1.5)
    wins(w, u, ROWS[4], 2, 2.6, 1.1)
w.build()
fr.eave(b, No(42.7), -TW, -XL, LK, out=1.5, run=3.0, rise=2.0)
fr.brackets(b, No(42.7), 12.3, 25.0, LK, 3, out=1.1, h=.6, w=.18)
for s, Y0, Y1 in ((Ea(-20.5), 1.0, 3.6), (Ea(XL), 42.6, 45.2)):  # the tall block's own side walls over the lower roofs
    fr.Wall(b, s, rect(Y0, 14.0, Y1 - Y0, MAINV - 14)).build()
    fr.band(b, s, Y0, Y1, CV, CORN, ends=False, mitre=(1, 0) if Y0 < 20 else (0, 1))

# ================================================================ WEST
F = We(XW)                                                   # u = -Y
w = fr.Wall(b, F, rect(-45.2, LOW, 44.2, WT - LOW))
for u in (-41.0, -35.6, -30.2, -24.8, -19.4, -14.0, -8.6, -3.9):
    for r in (ROWS[2], ROWS[3]):
        wins(w, u, r, 2, 2.35, 1.1)
for u in (-41.0, -5.0):
    tall_arch(w, u)
w.build()
fr.band(b, F, -45.2, -1.0, WT - .8, LOWC, mitre=(1, 1), ends=False)
fr.pent(b, F, -45.8, -35.2, 4.1, 5.6, 1.25, ends=(1, 0))
fr.pent(b, F, -10.3, -.4, 4.1, 5.6, 1.25, ends=(0, 1))
G = We(-64.6)
w = fr.Wall(b, G, rect(-35.2, LOW, 24.9, 4.35 - LOW))
for u in (-31.6, -27.15, -22.75, -18.35, -13.9):
    w.window(arch(u - 1.5, -.1, 3.0, 1.4, n=14), depth=.3, cols=4, rows=[.3, .6], heavy=(1,), border=.1, bar=.05, sill=.1)
w.build()
b.box(G, -35.2, -10.3, LOW, -3.6, 0, .07, "stone", "bd")
for s, g in ((So(10.3), 1), (No(35.2), -1)):
    u = sorted((g * -64.6, g * XW))
    fr.Wall(b, s, rect(u[0], LOW, 4.0, 4.35 - LOW)).build()
fr.pent(b, F, -36.2, -9.3, 4.35, 6.1, 4.9, ends=(1, 1))
F = We(XS)
w = fr.Wall(b, F, rect(-44.95, 13.9, 43.7, MAINV - 13.9))
for i in range(8):
    u = -42.0 + i * 5.4
    ribbon(w, u - 2.2, u + 2.2)
    win(w, u - .55, ROWS[4], 1.1)
w.build()
fr.band(b, F, -44.95, -1.25, CV, CORN, mitre=(1, 1), ends=False)
fr.brackets(b, F, -44.6, -1.6, EAVE, 8, out=1.15, h=.7, w=.2)

# ================================================================ ROOFS
RUN, RISE = 3.6, 2.75
fr.eave(b, So(1.0), XS, -20.5, EAVE, out=1.6, run=RUN, rise=RISE, ends=(1, 1))
fr.eave(b, No(45.2), -XL, -XS, EAVE, out=1.6, run=RUN, rise=RISE, ends=(1, 1))
fr.eave(b, We(XS), -45.2, -1.0, EAVE, out=1.6, run=RUN, rise=RISE, ends=(1, 1))
RT = EAVE + .3 + RISE                                         # 24.25: the flat roof inside the tile slopes
fr.eave(b, Ea(-20.5), 1.0, 9.0, EAVE, out=1.6, run=RUN, rise=RISE, ends=(1, 0))
fr.eave(b, Ea(XL), 38.0, 45.2, EAVE, out=1.6, run=RUN, rise=RISE, ends=(0, 1))
flat = [(XS + RUN, 1 + RUN), (-20.5 - RUN, 1 + RUN), (-20.5 - RUN, 6.5), (TW, 6.5), (TW, S1), (M - 3, S1), (M - 3, N0), (TW, N0),
        (TW, 39.7), (XL - RUN, 39.7), (XL - RUN, 45.2 - RUN), (XS + RUN, 45.2 - RUN)]
WELL = [(-23.0, 17.0), (-11.5, 17.0), (-11.5, 29.5), (-23.0, 29.5)]
from mathutils.geometry import tessellate_polygon  # noqa: E402
pts = [Vector((*xy(*p), Z0 + RT)) for p in flat + WELL]
for t in tessellate_polygon([[p.xy.to_3d() for p in pts[:len(flat)]], [p.xy.to_3d() for p in pts[len(flat):]]]):
    q = [pts[k] for k in t]
    ar = (q[1] - q[0]).cross(q[2] - q[0]).z
    if abs(ar) > 1e-6:
        b.face(q if ar > 0 else q[::-1], "roof")
# low walls between the flat roof and the lower tile slopes
fr.Wall(b, So(6.5), rect(-24.1, 22.0, 12.4, RT - 22.0)).build()
fr.Wall(b, No(39.7), rect(-TW, 22.0, 17.4, RT - 22.0)).build()
fr.Wall(b, Ea(M - 3), rect(S1, 24.15, N0 - S1, RT - 24.15 + .15)).build()
# light well with a skylight at its foot
for s, u0, u1 in ((No(17.0), 11.5, 23.0), (So(29.5), -23.0, -11.5), (Ea(-23.0), 17.0, 29.5), (We(-11.5), -29.5, -17.0)):
    b.quad(s, u0, u1, 14.0, RT, 0, "wall")
    b.box(s, u0, u1, RT, RT + .5, -.3, 0, "wall", "d")
b.face([Vector((*xy(x, y), Z0 + 14.0)) for x, y in WELL], "glass")
# plant room screen, as in the aerial photo
b.box(Ea(-36.5), 16.0, 30.0, RT, RT + 2.3, 0, 11.5, "wood", "d")
for u0, u1 in ((17.5, 21.0), (22.5, 26.0)):
    b.box(Ea(-36.5), u0, u1, RT + 2.3, RT + 2.9, 2, 9, "roof", "d")
# the little stair tower on the north-west roof
for s, u0, u1 in ((No(43.2), 42.6, 46.8), (Ea(-42.6), 39.0, 43.2), (So(39.0), -46.8, -42.6), (We(-46.8), -43.2, -39.0)):
    w = fr.Wall(b, s, rect(u0, 22.0, u1 - u0, 3.2))
    if s.n.dot(N) > .5:
        squares(w, (u0 + u1) / 2, (23.75,), .9)
    w.build()
    fr.brackets(b, s, u0 + .5, u1 - .5, 25.2, 2, out=.8, h=.5, w=.16)
fr.hip(b, Ea(-42.6), 39.0, 43.2, -4.2, 0, 25.2, 1.3, out=1.1, fascia=.28)
# low flat roofs behind their parapets
for X0, X1, Y0, Y1 in ((XW, XS, 1.0, 45.2), (-14.7, W, -5.6, S0), (-20.5, TW, 1.0, 3.5), (XL, -11.6, 42.7, 45.2)):
    b.face([Vector((*xy(x, y), Z0 + 14.0)) for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))], "roof")
for s, u0, u1 in ((So(1.0), XW, -47.0), (No(45.2), 47.0, -XW), (We(XW), -45.2, -1.0), (So(1.0), -20.5, -14.7), (No(45.2), 11.6, -XL),
                  (So(-5.6), -14.7, W), (Ea(W), -5.6, S0), (We(-14.7), -1.0, 5.6)):
    fr.parapet(b, s, u0, u1, 14.0, WT)
# white pergolas on the two ends of the west terrace
for Y0, Y1 in ((36.6, 44.2), (2.0, 9.6)):
    for X in (-59.6, -55.2, -50.8):
        for Y in (Y0 + .4, Y1 - .4):
            b.box(Ea(X), Y - .3, Y + .3, 14.0, 16.5, -.3, .3, "wall", "d")
    for X in (-59.6, -55.2, -50.8):
        b.box(Ea(X), Y0 - .4, Y1 + .4, 16.5, 16.75, -.08, .08, "wall", "")
    for i in range(12):
        y = Y0 + (Y1 - Y0) * i / 11
        b.box(So(y), -60.2, -50.0, 16.75, 16.95, -.04, .04, "wall", "")

ob = b.finish(COL)

# ---------------------------------------------------------------- the gold name and the date stones go to the real entrance
old_c, r_old, n_old = Vector((-215.8, 167.2, 0)), E, -N
new = Ea(1.2 - .95)
for o in moved:
    mw = o.matrix_world
    stone = "date stone" in o.name
    V = [mw @ v.co for v in o.data.vertices]
    mid_u = sum((p - old_c).dot(r_old) for p in V) / len(V)
    d0 = min((p - old_c).dot(n_old) for p in V)
    zc = (min(p.z for p in V) + max(p.z for p in V)) / 2
    if stone:
        u_to, v_to, d_to = (3.45 if "east" in o.name else -3.45), 1.35, .95 + .15
    else:
        u_to, v_to, d_to = 0, 4.65 if "FELICIANO" in o.name else 4.05, .065
    for v, p in zip(o.data.vertices, V):
        q = p - old_c
        v.co = new.p(23.575 + q.dot(r_old) - mid_u + u_to, p.z - zc + v_to, q.dot(n_old) - d0 + d_to)
    o.matrix_world = Matrix.Identity(4)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(E) < -.5], context="FACES")  # backs nobody can see
    bm.to_mesh(o.data)
    bm.free()
print(f"FHCEFEL Feliciano: {len(old)} old objects ({was} triangles) out, one new object of {b.tris()} triangles, "
      f"{len(b.slots)} materials, {len(moved)} signs moved to the east entrance", flush=True)
