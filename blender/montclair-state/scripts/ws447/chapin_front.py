"""Chapin Hall: the east front on the round lawn, from the photos (hlo-cefront, Dec. 20, 2026; #562).

Photos (refs, not in git): chapin-hall/msu-front-facade-with-central-gable.jpg (sizes read from it),
flickr-central-gable-detail.jpg, flickr-front-during-2009-renovation.jpg (the rhythm of the windows on both sides).
Heights and places: 3DEP LiDAR NJ_NW6Co_2017 in the wall's own frame (gable 18.8 to 29.3 m along the front, top 141.8 m).
- The middle bay: a curved gable with a four-lobed window, a pair of arched windows under a carved round hood with an
  iron balcony and CHAPIN HALL below it, an arched door in a carved frame between turned columns, two grilled windows.
- Both sides: dark sash windows on three floors, blind arches over the first floor, basement windows, two dormers; seven
  dormers on the back.
- The model ran the main roof down over the low terrace by the lawn to 131 m, a red slope no photo shows. LiDAR has a
  flat terrace there at 128.1 m.
- The tiles take the campus's shared clay red.
UNVERIFIED: sizes +-0.2 m, the window places on the long sides +-0.5 m. Needs fronts.py beside it. Tag FCHAP.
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

TAG = "FCHAP"
rect, arch, Frame, Wall = fr.rect, fr.arch, fr.Frame, fr.Wall
if any(o.name.startswith("CHAPF_") for o in bpy.data.objects):
    raise SystemExit(f"{TAG} already applied")

OLD_TILE = "bx2_rhd_tile_roof_darker"
MATS = dict(
    wall="COLE_stucco_plain_bq", trim="COLE_stucco_plain_bq", sill="COLE_stucco_plain_bq",
    frame="WS108_Chapin_window_frame_dark_bronze", wood="WS108_Chapin_eave_soffit_fascia_dark_brown_wood",
    glass=fr.plain("COLEG_glass_bluegrey_UNVERIFIED", (0.10, 0.13, 0.16), 0.15),
    shadow=fr.plain("COLEG_window_backing_bluegrey_UNVERIFIED", (0.035, 0.045, 0.06), 0.6), tile=fr.roof_tile(),
    lamp=fr.plain("WS339_Lamp_black_UNVERIFIED", (0.02, 0.02, 0.02), 0.4), dorm="WS108_Chapin_eave_soffit_fascia_dark_brown_wood",
    carve=fr.plain("RUSSF_carving_cream_UNVERIFIED", (0.60, 0.55, 0.46), 0.9),
    slab=fr.plain("UE_Cole_step_concrete_UNVERIFIED", (0.55, 0.53, 0.48), 0.9),
)
F0, L = fr.frame_ab((-180.87, -205.93), (-169.65, -160.6))  # the whole front, south end first
UC, HW, OUT = 24.05, 5.25, 0.6
F = F0.moved(u=UC, d=OUT)  # u=0 the door, d=0 the gable's face
G, BASE, EAVE = 127.65, 120.3, 137.35
STRING = 131.95
LEFT = (1.2, 3.1, 6.6, 10.0, 11.9, 15.1, 17.0)  # window centres along the front
RIGHT = (30.9, 32.8, 35.9, 37.8, 41.0, 44.0, 45.6)


def ud(c):
    q = Vector((c.x - F0.o.x, c.y - F0.o.y, 0))
    return q.dot(F0.r), q.dot(F0.n)


def in_bay(c, back=-0.3):
    u, d = ud(c)
    return abs(u - UC) < HW + 0.01 and d > back


def remove_old():
    def low_block(c):  # the false roof over the terrace
        u, d = ud(c)
        return 33 < u < 46 and d > 1.0
    n = 0
    plane = [(F0.p(0, 0, 0.02), F0.n)]
    main = fr.need("WS107_Chapin_03_main_hip", TAG)
    n += fr.clip(main, lambda c, nn: (0.03 if abs(nn.z) > 0.2 else -0.2) < ud(c)[1] and -0.5 < ud(c)[0] < L + 0.6 or abs(nn.z) < 0.2 and 33 < ud(c)[0] < 46
                 and ud(c)[1] > -0.2, plane, lambda c: c.z > 128)
    sides = [(F0.p(UC + s * HW, 0), F0.r) for s in (-1, 1)]
    near = lambda c: abs(ud(c)[0] - UC) < 25 and ud(c)[1] > -0.8  # noqa: E731
    n += fr.clip(fr.need("WS108_Chapin_eave", TAG), lambda c, _n: in_bay(c, -0.8) or low_block(c) or -0.6 < ud(c)[0] < L + 0.5 and ud(c)[1] > -0.2, sides, near)
    n += fr.clip(fr.need("WS108_Chapin_tile_ridge", TAG), lambda c, _n: in_bay(c) or low_block(c))
    n += fr.clip(fr.need("WS122_Chapin_windows", TAG), lambda c, _n: -0.3 < ud(c)[0] < L + 0.1 and ud(c)[1] > -0.5 and ud(c)[0] > -0.3)
    return n


def sash(w, u, v, h, wd=1.1, sill=True, **k):
    fr.backed(w, rect(u - wd / 2, v, wd, h), 0.16, cols=1, rows=[0.45], border=0.12, bar=0.08, **k)
    if sill:
        w.sill(u - wd / 2 - 0.1, u + wd / 2 + 0.1, v, h=0.1, out=0.08)


def sides(b):
    """The long plain walls on each side of the gable."""
    w = None
    for lo, hi, us in ((0, UC - HW, LEFT), (UC + HW, L, RIGHT)):
        w = Wall(b, F0, rect(lo, BASE, hi - lo, EAVE - BASE))
        for u in us:
            sash(w, u, 134.95, 1.6)
            sash(w, u, 132.2, 1.6, sill=False)
            sash(w, u, 129.1, 1.65)
            fr.hood_ring(b, F0, u, 130.78, 0.62, 0.07, 0.04, 8)
            if u < 34:
                sash(w, u, 126.5, 0.95, sill=False)
        w.build()
        b.box(F0, lo, hi, STRING, STRING + 0.16, 0, 0.1, "trim", "b")
        b.box(F0, lo, hi, 127.75, 127.87, 0, 0.05, "trim", "b")
    for u in (UC - HW - 0.25, UC + HW + 0.25, 0.4, L - 0.3):
        fr.downpipe(b, F0, u, 126.3, EAVE - 0.3)
    P = F0.p  # one clean eave along each side
    for lo, hi in ((-0.7, UC - HW), (UC + HW, L + 0.6)):
        b.face([P(lo, 136.9, 0.74), P(hi, 136.9, 0.74), P(hi, 137.36, -0.06), P(lo, 137.36, -0.06)], "tile")
        b.quad(F0, lo, hi, 136.66, 136.9, 0.74, "wood")
        b.face([P(hi, 136.66, 0.74), P(lo, 136.66, 0.74), P(lo, 137.0, 0), P(hi, 137.0, 0)], "wood")


def gable_line():
    q, n = math.pi / 2, 6
    half = [(HW, 139.05), (4.75, 139.05)]
    half += [(3.6 + 1.1 * math.cos(q * i / n), 139.15 + 1.05 * math.sin(q * i / n)) for i in range(n + 1)]
    half += [(3.2, 140.2)]
    half += [(3.2 - 0.95 * math.sin(q * i / n), 140.2 + 0.6 * (1 - math.cos(q * i / n))) for i in range(1, n + 1)]
    half += [(2.15, 140.8), (2.15, 140.92)]
    half += [(2.1 * math.cos(q * i / 8), 140.92 + 0.88 * math.sin(q * i / 8)) for i in range(1, 9)]
    return half


def quatrefoil(v, r, n=5):
    return fr.quatrefoil(0, v, r, n)


def bay(b):
    half = gable_line()
    top = half + [(-u, v) for u, v in half[-2::-1]]
    w = Wall(b, F, [(-HW, BASE), (HW, BASE)] + top)
    q = quatrefoil(139.45, 0.62)
    fr.backed(w, q, 0.2, cols=[], rows=[0.35], border=0.06, bar=0.05)
    w.surround(q, 0.2, 0.07)
    # the top floor: a pair under the carved hood, one arched window each side
    for u in (-0.72, 0.72, -3.4, 3.4):
        fr.backed(w, arch(u - 0.52, 134.65 if abs(u) < 1 else 135.2, 1.04, 1.75 if abs(u) < 1 else 1.15, n=8), 0.18, cols=1, rows=[0.5], border=0.11, bar=0.08)
        if abs(u) > 1:
            fr.hood_ring(b, F, u, 136.35, 0.72, 0.1, 0.05, 8)
            w.sill(u - 0.68, u + 0.68, 135.2)
            for s in (-1, 1):
                b.box(F, *sorted((u + s * 0.72, u + s * 0.82)), 135.1, 136.35, 0, 0.05, "trim", "bd")
            # the cast panel between the floors
            b.box(F, u - 0.58, u + 0.58, 133.98, 134.62, 0, 0.05, "carve", "b")
            for k in (-0.34, 0, 0.34):
                b.poly(F, [fr.disc(u + k, 134.3, 0.15, 8)], "trim", 0.09)
                b.edge(F, fr.disc(u + k, 134.3, 0.15, 8), 0.05, 0.09, "trim")
    r = 1.48
    fr.hood_ring(b, F, 0, 136.45, r, 0.13, 0.1, 14)
    for s in (-1, 1):
        b.box(F, *sorted((s * r, s * (r + 0.13))), 134.6, 136.45, 0, 0.1, "trim", "bd")
    b.poly(F, [arch(-r, 136.95, 2 * r, 0.0, rise=0.98, n=12)], "carve", 0.03)
    for u, v, k in ((0, 137.45, 0.24), (-0.45, 137.3, 0.15), (0.45, 137.3, 0.15), (-0.83, 137.22, 0.11), (0.83, 137.22, 0.11)):  # the carving in the hood
        b.poly(F, [fr.disc(u, v, k, 8)], "trim", 0.07)
        b.edge(F, fr.disc(u, v, k, 8), 0, 0.07, "trim")
    for u in (-0.72, 0.72, -3.4, 3.4):
        sash(w, u, 132.25, 1.65)
    fr.letters(b, F, "CHAPIN HALL", 0, 134.03, 0.29)
    # iron balcony
    z = 134.5
    b.box(F, -1.5, 1.5, z - 0.12, z, 0, 0.62, "lamp", "b")
    b.box(F, -1.5, 1.5, z + 0.84, z + 0.89, 0.56, 0.61, "lamp", "")
    for i in range(17):
        x = -1.48 + 2.96 * i / 16
        b.box(F, x - 0.014, x + 0.014, z, z + 0.84, 0.57, 0.6, "lamp", "tdb")
    for s in (-1, 1):
        x = s * 1.48
        b.box(F, x - 0.02, x + 0.02, z + 0.84, z + 0.89, 0, 0.58, "lamp", "bf")
        for d in (0.15, 0.36):
            b.box(F, x - 0.014, x + 0.014, z, z + 0.84, d - 0.014, d + 0.014, "lamp", "td")
    # the grilled windows beside the door
    for s in (-1, 1):
        u = s * 3.4
        fr.backed(w, rect(u - 0.36, 129.05, 0.72, 1.4), 0.16, cols=1, rows=1, border=0.08)
        for i in range(5):
            x = u - 0.32 + 0.16 * i
            b.box(F, x - 0.012, x + 0.012, 129.0, 130.55, 0.07, 0.1, "lamp", "tdb")
        for v in (129.2, 129.65, 130.1, 130.5):
            b.box(F, u - 0.38, u + 0.38, v - 0.015, v + 0.015, 0.07, 0.11, "lamp", "b")
        b.box(F, *sorted((s * 2.45, s * HW)), STRING, STRING + 0.18, 0, 0.12, "trim", "b")
    door(b, w)
    w.build()
    # back, edge and coping of the gable, and the tiled saddle behind it
    b.poly(Frame(F.p(0, 0, -0.45), -F.n), [[(-u, v) for u, v in [(-HW, 136.5), (HW, 136.5)] + top][::-1]], "wall")
    b.edge(F, top, -0.45, 0, "wall", closed=False)
    fr.outline_coping(b, F, top, w=0.14, out=0.12, back=0.55, mat="trim")
    for s in (-1, 1):
        q = [F.p(0, 141.0, -0.45), F.p(0, 141.1, -OUT - 5.9), F.p(s * 5.1, 138.0, -0.45)]
        b.face(q if s > 0 else q[::-1], "tile")
        S = F.side(s * HW, s > 0)
        b.quad(S, *((0, OUT + 0.45) if s > 0 else (-OUT - 0.45, 0)), BASE, 139.05, 0, "wall")


def door(b, w):
    r, sp = 1.02, 130.1
    dr = w.hole(arch(-r, G - 0.02, 2 * r, sp - G + 0.02, n=14), 0.45)
    b.poly(F, [dr], "shadow", -0.5)
    for i in range(1, 10):  # rays of the fanlight
        a = math.pi * i / 10
        c, s = math.cos(a), math.sin(a)
        b.face([F.p(*p, -0.38) for p in ((0.3 * c + 0.025 * s, sp + 0.3 * s - 0.025 * c), (r * c + 0.04 * s, sp + r * s - 0.04 * c),
                                         (r * c - 0.04 * s, sp + r * s + 0.04 * c), (0.3 * c - 0.025 * s, sp + 0.3 * s + 0.025 * c))], "frame")
    b.poly(F, [arch(-0.32, sp, 0.64, 0.0, n=8)], "frame", -0.37)
    b.box(F, -r, r, sp - 0.12, sp, -0.45, -0.32, "frame", "b")
    fr.doors(b, F, -r, r, G, sp - 0.12 - G, 2, -0.42, panes=(2, 1), stile=0.2, kick=0.42)
    for x in (-0.07, 0.07):
        b.box(F, x - 0.02, x + 0.02, G + 0.9, G + 1.25, -0.38, -0.33, "lamp", "b")
    # carved frame: a raised field with rings and bosses, columns, a cornice and two finials
    d, top = 0.1, 131.55
    field = [(-1.72, BASE), (-r, BASE), *arch(-r, G, 2 * r, sp - G, n=14)[2:][::-1], (r, BASE), (1.72, BASE), (1.72, top), (-1.72, top)]
    b.poly(F, [field], "carve", d)
    for k, wd in ((r, 0.08), (1.36, 0.08)):
        fr.hood_ring(b, F, 0, sp, k, wd, d + 0.06, 14)
        for s in (-1, 1):
            b.box(F, *sorted((s * k, s * (k + wd))), G, sp, d - 0.02, d + 0.06, "trim", "bd")
    for s in (-1, 1):
        for i in range(8):
            v = G + 0.25 + 0.42 * i
            for x in (s * 1.58,) if v > sp - 0.2 else (s * 1.23, s * 1.58):
                o = fr.disc(x, v, 0.09, 6)
                b.poly(F, [o], "trim", d + 0.05)
        x = s * 2.08
        b.box(F, x - 0.27, x + 0.27, BASE, G + 0.75, 0, 0.42, "trim", "bd")
        fr.lathe(b, F, x, 0.21, [(0.2, G + 0.75), (0.17, G + 0.95), (0.21, G + 1.25), (0.14, G + 1.4), (0.18, G + 1.9), (0.13, G + 2.05),
                                 (0.13, 131.1), (0.24, 131.45)], "carve", 8)
        b.box(F, x - 0.29, x + 0.29, 131.45, STRING, 0, 0.44, "trim", "bd")
        fr.lathe(b, F, x, 0.2, [(0.2, STRING + 0.2), (0.12, STRING + 0.4), (0.19, STRING + 0.7), (0.13, STRING + 0.95), (0.17, STRING + 1.15),
                                (0.0, STRING + 1.6)], "carve", 8)
    b.box(F, -1.8, 1.8, top, STRING, 0, 0.2, "trim", "b")
    b.box(F, -2.45, 2.45, STRING, STRING + 0.2, 0, 0.55, "trim", "b")
    b.box(F, -0.13, 0.13, 130.95, 131.45, 0.25, 0.5, "lamp")  # the hanging lantern
    b.box(F, -0.02, 0.02, 131.45, 131.95, 0.35, 0.39, "lamp", "td")


def terrace(b):
    """The low terrace by the lawn that stood under the false roof."""
    z = 128.2
    u0, u1, d0, d1 = 34.9, 44.2, 3.2, 11.0
    b.face([F0.p(u0, z, d1), F0.p(u1, z, d1), F0.p(u1, z, d0), F0.p(u0, z, d0)], "slab")
    for f, a, c in ((F0.moved(d=d1), u0, u1), (Frame(F0.p(0, 0, d0), -F0.n), -u1, -u0), (F0.side(u1), -d1, -d0), (F0.side(u0, False), d0, d1)):
        b.box(f, a, c, 125.5, z + 0.45, -0.3, 0, "wall", "d")


def roofs(b):
    for s in ("00_tower", "01_flat", "02_S_wing", "03_main_hip", "10_W_low_wing"):
        ob = fr.need("WS107_Chapin_" + s, TAG)
        if any(m and m.name == OLD_TILE for m in ob.data.materials):
            fr.retile(b, ob, OLD_TILE)
    for s in ("eave_overhang", "tile_ridge_hip_caps"):
        fr.retile(b, fr.need("WS108_Chapin_" + s, TAG), OLD_TILE)
    for u in (11.2, 35.2):  # LiDAR: ridges at 139.8, faces about 0.3 m behind the wall
        fr.dormer(b, F0, u, -0.6, 138.1)
    back = Frame(F0.p(0, 0, -11.8), -F0.n)
    for u in (11.8, 16.0, 19.6, 23.6, 27.0, 30.6, 34.6):
        fr.dormer(b, back, -u, -0.6, 138.1)


def main():
    coll = fr.need("WS107_Chapin_03_main_hip", TAG).users_collection[0]
    gone, tris = remove_old(), 0
    for name, fn in (("gable_bay", bay), ("sides", sides), ("terrace", terrace), ("roofs_dormers", roofs)):
        b = fr.Build(f"CHAPF_{name}_UNVERIFIED", MATS)
        fn(b)
        b.finish(coll)["evidence"] = "university photo 2026, flickr 2005 and 2009; 3DEP LiDAR 2017"
        tris += b.tris()
    print(f"{TAG} front: -{gone} old faces, +{tris} triangles", flush=True)


main()
