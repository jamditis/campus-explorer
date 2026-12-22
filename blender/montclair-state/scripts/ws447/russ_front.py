"""Russ Hall: the north front on the court, from the photos (hlo-cefront, Dec. 20, 2026; #562).

Photos (refs, not in git): russ-hall/flickr-front-entrance-bay.jpg and flickr-entrance-arch-with-name.jpg (straight on),
montclarion-facade-from-the-lawn.jpg, msu-front-facade-elevated-view.jpg.
- The entrance bay: a curved parapet above the eave, triple windows on the two upper floors, a balcony on a cornice, the
  name EDWARD RUSS HALL, a round arch with a rosette ring and a sunburst fanlight, double doors, two lanterns.
- Four windows a floor each side in dark frames; the wings' fronts have pair, single, pair over three round arches.
- Two belfries with a tiled pyramid roof (LiDAR NJ_NW6Co_2017: 4 m square, eaves 140.6, tops 142.1 m); the model had
  two flat white boxes, one of them 5 by 7 m.
- The tiles take the campus's shared clay red; window frames on the other sides turn dark, as in every photo.
- The low white wall along the court.
UNVERIFIED: sizes +-0.2 m, the windows of the wings' inner sides. Needs fronts.py beside it. Tag FRUSS.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.realpath(sys._getframe().f_code.co_filename))
BLENDER = os.path.normpath(os.path.join(HERE, "..", "..", ".."))  # the shared fronts.py
if BLENDER not in sys.path:
    sys.path.insert(0, BLENDER)
import fronts as fr  # noqa: E402

TAG = "FRUSS"
rect, arch, Frame, Wall = fr.rect, fr.arch, fr.Frame, fr.Wall
if any(o.name.startswith("RUSSF_") for o in bpy.data.objects):
    raise SystemExit(f"{TAG} already applied")

MATS = dict(
    wall="COLE_stucco_plain_bq", trim="COLE_stucco_plain_bq", sill="COLE_stucco_plain_bq",
    frame="WS108_Chapin_window_frame_dark_bronze", wood="WS108_Chapin_eave_soffit_fascia_dark_brown_wood",
    glass=fr.plain("COLEG_glass_bluegrey_UNVERIFIED", (0.10, 0.13, 0.16), 0.15),
    shadow=fr.plain("COLEG_window_backing_bluegrey_UNVERIFIED", (0.035, 0.045, 0.06), 0.6), tile=fr.roof_tile(),
    dorm="WS108_Chapin_eave_soffit_fascia_dark_brown_wood",
    carve=fr.plain("RUSSF_carving_cream_UNVERIFIED", (0.60, 0.55, 0.46), 0.9), slab=fr.plain("UE_Cole_step_concrete_UNVERIFIED", (0.55, 0.53, 0.48), 0.9),
    lamp=fr.plain("WS339_Lamp_black_UNVERIFIED", (0.02, 0.02, 0.02), 0.4),
)
G, BASE, EAVE = 126.15, 122.6, 136.05
ROWS = ((127.05, 2.0), (131.1, 1.75), (134.1, 1.75))  # sill and height of each floor's windows
BELT = 130.75

# walls as seen from outside, left end first (the model's LiDAR footprint)
CENTRE = ((-136.15, -238.45), (-159.06, -232.97))
EAST, WEST = ((-123.2, -237.0), (-135.1, -234.1)), ((-158.0, -228.6), (-169.9, -225.7))
EAST_IN, WEST_IN = ((-135.1, -234.1), (-136.15, -238.45)), ((-159.06, -232.97), (-158.0, -228.6))
_f, LC = fr.frame_ab(*CENTRE)
DOOR = 11.52  # along the court wall
F = _f.moved(u=DOOR)  # u=0 the door


def on_front(c, pad=0.45):
    for a, b in (CENTRE, EAST, WEST, EAST_IN, WEST_IN):
        f, ln = fr.frame_ab(a, b)
        q = Vector((c.x - a[0], c.y - a[1], 0))
        if abs(q.dot(f.n)) < pad and -0.1 < q.dot(f.r) < ln + 0.1:
            return True
    return False


def old_dormer(c):
    """The plain dormers on the slopes over the court."""
    for a, b in (CENTRE, EAST, WEST):
        f, ln = fr.frame_ab(a, b)
        q = Vector((c.x - a[0], c.y - a[1], 0))
        if -4.6 < q.dot(f.n) < 0.5 and 0.5 < q.dot(f.r) < ln - 0.5:
            return True
    return False


def remove_old():
    P = "WS132_Russ_Hall_"
    for s in ("N_entrance_doors", "N_entrance_surround", "N_entrance_landing", "roof_penthouses"):
        bpy.data.objects.remove(fr.need(P + s, TAG))
    n = 0
    corners = [(fr.frame_ab(*w)[0].p(u, 0), fr.frame_ab(*w)[0].r) for w in (EAST_IN, WEST_IN) for u in (0, fr.frame_ab(*w)[1])]
    n += fr.clip(fr.need(P + "walls_white", TAG), lambda c, nn: abs(nn.z) < 0.3 and on_front(c, 0.25), corners,
                 lambda c: abs(c.y + 238) < 14)
    for s in ("window_glass", "window_trim", "water_table"):
        n += fr.clip(fr.need(P + s, TAG), lambda c, _n: on_front(c))
    for s in ("dormer_hip_caps", "dormer_windows", "hipped_dormers"):
        n += fr.clip(fr.need(P + s, TAG), lambda c, _n: old_dormer(c))
    ob = fr.need(P + "hipped_dormers", TAG)
    for i in range(len(ob.data.materials)):
        ob.data.materials[i] = bpy.data.materials[MATS["dorm"]]
    # the old parapet box stands in the chimney object
    n += fr.clip(fr.need(P + "chimneys", TAG), lambda c, _n: -150 < c.x < -145 and c.y > -238.5 or -142.5 < c.x < -137 and c.y < -247)
    trim = fr.need(P + "window_trim", TAG)
    for i, m in enumerate(trim.data.materials):
        if m and m.name.startswith("COLE_win_trim_white"):
            trim.data.materials[i] = bpy.data.materials[MATS["frame"]]
    return n


def sash(w, u, v, h, wd=1.1, lights=1):
    """A dark sash window: one or three lights, a rail a third of the way up."""
    x = u - wd / 2
    cols = 1 if lights == 1 else [0.27, 0.73]
    fr.backed(w, rect(x, v, wd, h), 0.16, cols=cols, rows=[0.38], border=0.13, bar=0.12 if lights > 1 else 0.08)
    w.sill(x - 0.08, x + wd + 0.08, v, h=0.1, out=0.08)


def belts(b, f, u0, u1):
    b.box(f, u0, u1, BELT, BELT + 0.14, 0, 0.07, "trim", "b")
    b.box(f, u0, u1, 133.82, 133.92, 0, 0.05, "trim", "b")


def centre(b):
    lo, hi = -DOOR, LC - DOOR
    w = Wall(b, F, rect(lo, BASE, LC, EAVE + 0.1 - BASE))
    for s in (-1, 1):
        for x in (2.95, 5.3, 7.6, 9.85):
            for v, h in ROWS:
                sash(w, s * x, v, h)
        fr.downpipe(b, F, s * 4.15, G, EAVE)
        b.box(F, s * 2.55 - 0.11, s * 2.55 + 0.11, 128.75, 129.4, 0.12, 0.34, "lamp")
        b.box(F, s * 2.55 - 0.03, s * 2.55 + 0.03, 129.4, 129.5, 0, 0.25, "lamp", "b")
    for v, h in ROWS[1:]:
        sash(w, 0, v, h, 2.65, 3)
    for a, c in ((lo, -2.4), (2.4, hi)):
        b.box(F, a, c, BELT, BELT + 0.14, 0, 0.07, "trim", "b")
    b.box(F, lo, hi, 133.82, 133.92, 0, 0.05, "trim", "b")
    portal(b, w)
    w.build()


def portal(b, w):
    """The carved door frame, flattened: pilasters, a ring of rosettes, the name and the balcony on its cornice."""
    r, sp = 0.95, 128.72
    dr = w.hole(arch(-r, G - 0.02, 2 * r, sp - G + 0.02, n=14), 0.42)
    b.poly(F, [dr], "shadow", -0.46)
    # the fanlight: white rays over the dark glass
    for i in range(1, 12):
        a = math.pi * i / 12
        c, s = math.cos(a), math.sin(a)
        q = [(0.26 * c - 0.02 * s, sp + 0.26 * s + 0.02 * c), (0.26 * c + 0.02 * s, sp + 0.26 * s - 0.02 * c),
             (r * c + 0.028 * s, sp + r * s - 0.028 * c), (r * c - 0.028 * s, sp + r * s + 0.028 * c)]
        b.face([F.p(*p, -0.36) for p in q], "trim")
    b.poly(F, [arch(-0.28, sp, 0.56, 0.0, n=8)], "trim", -0.35)
    fr.hood_ring(b, F, 0, sp, 0.74, 0.07, -0.35, 14)
    b.box(F, -r, r, sp - 0.12, sp, -0.42, -0.3, "trim", "b")
    fr.doors(b, F, -r, r, G, sp - 0.12 - G, 2, -0.4, panes=(1, 1), stile=0.13, kick=0.1)
    for x in (-0.07, 0.07):
        b.box(F, x - 0.02, x + 0.02, G + 0.9, G + 1.35, -0.36, -0.31, "lamp", "b")
    # raised field, rings and rosettes
    top = 130.35
    d = 0.1
    field = [(-1.62, BASE), (-r, BASE), *[p for p in arch(-r, G, 2 * r, sp - G, n=14)[2:][::-1]], (r, BASE), (1.62, BASE), (1.62, top), (-1.62, top)]
    b.poly(F, [field], "carve", d)
    fr.hood_ring(b, F, 0, sp, r, 0.1, d + 0.07, 14)
    fr.hood_ring(b, F, 0, sp, 1.38, 0.1, d + 0.07, 14)
    for i in range(7):
        a = math.pi * (i + 0.5) / 7
        fr_disc(b, 1.215 * math.cos(a), sp + 1.215 * math.sin(a), 0.14, d + 0.05)
    for s in (-1, 1):
        for k in range(3):
            fr_disc(b, s * 1.215, sp - 0.45 - 0.75 * k, 0.12, d + 0.05)
        fr_disc(b, s * 1.36, 130.06, 0.2, d + 0.05)
        fr.letters(b, F.moved(d=d + 0.05), "19" if s < 0 else "15", s * 1.36, 129.97, 0.17)
        # pilaster with a turned shaft, base and capital
        x = s * 1.9
        b.box(F, x - 0.28, x + 0.28, BASE, G + 0.75, 0, 0.36, "trim", "bd")
        fr.lathe(b, F, x, 0.18, [(0.2, G + 0.75), (0.15, G + 0.9), (0.15, G + 1.7), (0.19, G + 1.8), (0.14, G + 1.9), (0.13, 129.85), (0.23, 130.2)], "carve", 8)
        b.box(F, x - 0.28, x + 0.28, 130.2, 131.05, 0, 0.36, "trim", "bd")
    b.box(F, -2.2, 2.2, top, 131.05, 0, 0.16, "trim", "b")
    fr.letters(b, F.moved(d=0.16), "EDWARD \u00b7 RUSS \u00b7 HALL", 0, 130.6, 0.185)
    # cornice, carrying the balcony with its turned rail and two shell-topped piers
    for v, o in ((131.05, 0.34), (131.15, 0.5), (131.25, 0.66)):
        b.box(F, -2.1 - o * 0.6, 2.1 + o * 0.6, v, v + 0.1, 0, o, "trim", "b")
    z = 131.35
    for s in (-1, 1):
        x = s * 1.85
        b.box(F, x - 0.24, x + 0.24, z, z + 0.85, 0.05, 0.5, "trim", "d")
        b.poly(F, [arch(x - 0.3, z + 0.85, 0.6, 0.08, n=8)], "trim", 0.5)
        b.edge(F, arch(x - 0.3, z + 0.85, 0.6, 0.08, n=8), 0.1, 0.5, "trim")
    b.box(F, -1.61, 1.61, z + 0.74, z + 0.82, 0.48, 0.58, "trim", "lr")
    for i in range(21):
        x = -1.55 + 3.1 * i / 20
        b.box(F, x - 0.022, x + 0.022, z, z + 0.74, 0.51, 0.55, "trim", "td")


def fr_disc(b, u, v, r, d, mat="trim"):
    b.poly(F, [fr.disc(u, v, r, 8)], mat, d)
    b.edge(F, fr.disc(u, v, r, 8), d - 0.05, d, mat)


def parapet(b):
    """The curved parapet over the door bay, standing above the eave."""
    hw, v0, v1, v2 = 2.9, 135.6, 138.0, 138.25
    half = [(hw, v1)]
    half += [(1.75, v1)] + [(1.25 + 0.5 * math.cos(t), v1 + 0.5 * math.sin(t)) for t in (0.8, 1.2)] + [(1.2, v1 + 0.7)]
    half += [(1.12 * math.cos(math.pi * i / 16), v1 + 0.75 + 0.85 * math.sin(math.pi * i / 16)) for i in range(9)]
    line = half + [(-u, v) for u, v in half[-2::-1]]
    out = [(-hw, v0), (hw, v0)] + line
    b.poly(F, [out], "wall", 0.06)
    b.poly(Frame(F.p(0, 0, -0.45), -F.n), [[(-u, v) for u, v in out][::-1]], "wall")
    b.edge(F, out, -0.45, 0.06, "wall")
    for s in (-1, 1):
        a, c = sorted((s * 1.2, s * (hw + 0.12)))
        b.box(F, a, c, v1 - 0.12, v1 + 0.04, -0.55, 0.22, "trim")
        for k in range(4):
            x = s * (1.5 + 0.38 * k)
            b.box(F, x - 0.11, x + 0.11, v1 - 0.62, v1 - 0.22, 0.06, 0.1, "trim", "b")
    b.box(F, -hw - 0.1, hw + 0.1, v1 - 0.85, v1 - 0.7, -0.5, 0.2, "trim")
    fr.hood_ring(b, F, 0, v1 + 0.75, 0.98, 0.16, 0.16, 12)
    fr.hood_ring(b, F, 0, v1 + 0.62, 0.45, 0.12, 0.13, 10)
    b.box(F, -1.14, 1.14, v1 + 0.04, v1 + 0.14, 0.06, 0.18, "trim", "b")
    del v2


def wing(b, wall, inner, s):
    f, ln = fr.frame_ab(*wall)
    w = Wall(b, f, rect(0, BASE, ln, EAVE + 0.1 - BASE))
    m = ln / 2
    for v, h in ROWS[1:]:
        for x in (-4.0, 4.0):
            sash(w, m + x, v, h, 2.3, 3)
        sash(w, m, v, h, 1.2)
    for x in (-3.7, 0, 3.7):
        fr.backed(w, arch(m + x - 1.15, 126.75, 2.3, 1.7, n=12), 0.24, cols=[0.27, 0.73], rows=[0.3, 0.6], border=0.13, bar=0.09)
        w.sill(m + x - 1.3, m + x + 1.3, 126.75)
    w.build()
    belts(b, f, 0, ln)
    f, ln = fr.frame_ab(*inner)
    w = Wall(b, f, rect(0, BASE, ln, EAVE + 0.1 - BASE))
    m = ln / 2
    for v, h in ROWS[1:]:
        for x in (-0.9, 0.9):
            sash(w, m + x, v, h, 0.85)
    fr.backed(w, arch(m - 0.7, 126.75, 1.4, 1.9, n=10), 0.24, cols=2, rows=[0.3, 0.6], border=0.12, bar=0.08)
    w.build()
    belts(b, f, 0, ln)


def court(b):
    """The low white wall between the wings, open before the door."""
    f, ln = fr.frame_ab(EAST[1], WEST[0])
    for a, c in ((0.3, ln / 2 - 3.4), (ln / 2 + 3.4, ln - 0.3)):
        b.box(f, a, c, 124.9, 126.75, -0.45, -0.05, "wall", "d")
        b.box(f, a - 0.06, c + 0.06, 126.75, 126.87, -0.52, 0.02, "trim")
    for c in (ln / 2 - 3.4, ln / 2 + 3.4):
        b.box(f, c - 0.35, c + 0.35, 124.9, 127.0, -0.6, 0.1, "wall", "d")
        b.box(f, c - 0.42, c + 0.42, 127.0, 127.14, -0.67, 0.17, "trim")


def paving(b):
    """The paved court and the way in from the forecourt (elevated photo): level concrete, just over the lawn."""
    z = G + 0.08
    areas = ((-DOOR + 0.9, LC - DOOR - 0.9, 0.0, 4.5), (-3.0, 3.0, 4.5, 10.2))
    for u0, u1, d0, d1 in areas:
        b.box(F, u0, u1, z - 0.4, z, d0, d1, "slab", "bd")
    # the grass swells 13 cm above the door sill here: press it down under the paving
    o = fr.need("WS113_terrain_fan_fill_DTM1m_UNVERIFIEDgrade", TAG)
    back, n = o.matrix_world.inverted(), 0
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        q = Vector((w.x - F.o.x, w.y - F.o.y, 0))
        u, d = q.dot(F.r), q.dot(F.n)
        if w.z > G - 0.05 and any(u0 - 0.1 < u < u1 + 0.1 and d0 - 1 < d < d1 for u0, u1, d0, d1 in areas):
            v.co = back @ Vector((w.x, w.y, G - 0.05))
            n += 1
    if n < 5:
        raise SystemExit(f"{TAG}: only {n} grass points under the court")


def roofs(b):
    P = "WS132_Russ_Hall_"
    fr.retile(b, fr.need(P + "hip_roofs", TAG), "bx2_rhd_tile_roof_darker")
    fr.retile(b, fr.need(P + "dormer_hip_caps", TAG), "bx2_rhd_tile_roof_darker")
    for f, u in ((F, -7.4), (F, 7.4), *((fr.frame_ab(*w)[0], fr.frame_ab(*w)[1] / 2) for w in (EAST, WEST))):
        fr.dormer(b, f, u, -0.9, 136.75)
    for wall, gaps in ((CENTRE, (DOOR - 2.9, DOOR + 2.9)), (EAST, ()), (WEST, ()), (EAST_IN, ()), (WEST_IN, ())):  # dark eaves
        f, ln = fr.frame_ab(*wall)
        e = [0, *gaps, ln]
        for a, c in zip(e[::2], e[1::2]):
            b.box(f, a, c, 135.5, 135.77, 0, 0.62, "wood", "bt")
    for u in (-10.4, 10.6):  # LiDAR: both 10.9 m behind the front
        fr.belfry(b, F, u, -10.9, 1.95, 136.8, 140.5, rise=1.45, out=0.8)


def main():
    coll = fr.need("WS132_Russ_Hall_walls_white", TAG).users_collection[0]
    gone, tris = remove_old(), 0
    parts = (("centre", centre), ("parapet", parapet), ("east_wing", lambda b: wing(b, EAST, EAST_IN, 1)),
             ("west_wing", lambda b: wing(b, WEST, WEST_IN, -1)), ("court_wall", court), ("court_paving_concrete", paving), ("roofs_belfries", roofs))
    for name, fn in parts:
        b = fr.Build(f"RUSSF_{name}_UNVERIFIED", MATS)
        fn(b)
        b.finish(coll)["evidence"] = "flickr 2009, Montclarion and university photos; 3DEP LiDAR 2017"
        tris += b.tris()
    print(f"{TAG} front: -{gone} old faces, +{tris} triangles", flush=True)


main()
