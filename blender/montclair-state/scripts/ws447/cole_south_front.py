"""Susan A. Cole Hall, the main (south) front, from the photos (hlo-cefront, Dec. 20, 2026; #575).

Photos (refs, not in git): collegetour-1825-front-facade-flagpole.jpg (straight on; sizes are read from it against the
LiDAR footprint and the gable's measured top), commons-susan-cole-hall-exterior.jpg (eye level, from the south-west).
- One flat white pavilion: a curved gable with a little bell arch on top, a quatrefoil window, a round window over a pair
  of arched windows, the name, an arched door; a tower bay each side with an open belvedere under a tiled hip roof.
- Steps between white walls with globe lamps, a landing, a low flight, a low white garden wall.
- The wings and the two blocks' inner sides: dark-framed windows in rows on three floors.
- West side (commons-college-hall-west-wing.jpg, before the window units went): four tall arched windows, the door under
  "COLE HALL" with two lanterns, then rows of windows past a downpipe. The roofed arcade the model had against this wall
  goes: LiDAR has level ground there, and its arcade is the curved one that stands free in the plaza.
The blocks' street ends (south) are left as they were: no photo shows them.
Sizes +-0.3 m: UNVERIFIED. Needs fronts.py beside it. Prints one FCOLES line.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.realpath(sys._getframe().f_code.co_filename))
BLENDER = os.path.normpath(os.path.join(HERE, "..", "..", ".."))  # the shared fronts.py
if BLENDER not in sys.path:
    sys.path.insert(0, BLENDER)
import fronts as fr  # noqa: E402

TAG = "FCOLES"
rect, arch, Frame, Wall = fr.rect, fr.arch, fr.Frame, fr.Wall
if any(o.name.startswith("COLES_") for o in bpy.data.objects):
    raise SystemExit(f"{TAG} already applied")


def need(name):
    return fr.need(name, TAG)


plain, frame_ab, hood_ring = fr.plain, fr.frame_ab, fr.hood_ring
MATS = dict(
    wall="COLE_stucco_plain_bq", trim="COLE_stucco_plain_bq", sill="COLE_stucco_plain_bq", frame="COLEG_frame_dark_matte_UNVERIFIED",
    glass="COLEG_glass_bluegrey_UNVERIFIED", shadow="COLEG_window_backing_bluegrey_UNVERIFIED", tile=fr.roof_tile(),
    wood="TW_Cole_oxblood_wood_UNVERIFIED", door=plain("COLES_door_maroon_UNVERIFIED", (0.13, 0.022, 0.018), 0.6),
    step=plain("COLES_step_brownstone_UNVERIFIED", (0.40, 0.25, 0.19), 0.9), slab="UE_Cole_step_concrete_UNVERIFIED",
    lamp="WS339_Lamp_black_UNVERIFIED", globe="WS339_Lamp_globe_opal_UNVERIFIED", pipe="Eave_fascia_dark_wood",
)
DEPTH = 0.18
BASE = 130.4  # below the ground everywhere
EAVE = 142.6
STRING, BELT = (133.65, 133.95), (139.07, 139.37)


W_CORNER, E_CORNER = (-127.29, -108.19), (-106.18, -113.09)  # the pavilion's front corners (LiDAR footprint)
_f, L = frame_ab(W_CORNER, E_CORNER)
H = L / 2
F = _f.moved(u=H)  # u=0 the door, d=0 the gable's face
TOWER_D = 0.15  # the tower bays stand this far forward
RETURN = 4.0  # the pavilion's sides run back to the wings
GABLE = 5.9  # half width of the gable bay
OUT = 10.6  # the towers above the eave: outer side


# ---------------------------------------------------------------- old parts
def clip(name, gone, cuts=()):
    return fr.clip(need(name), gone, cuts, lambda c: abs(uv(c)[0]) < 22 and uv(c)[1] > -14)


def uv(c):
    q = Vector((c.x, c.y, 0)) - Vector((F.o.x, F.o.y, 0))
    return q.dot(F.r), q.dot(F.n)


# wall faces rebuilt: (left, right, kind)
FACES = {
    "west wing": ((-151.95, -98.22), (-126.35, -104.25)),
    "east wing": ((-105.28, -109.27), (-78.59, -115.49)),
    "west block inner side": ((-154.78, -110.13), (-151.95, -98.22)),
    "east block inner side": ((-78.59, -115.49), (-81.87, -129.48)),
    "west side": ((-159.23, -63.45), (-169.49, -106.67)),
}


def on_face(c, pad=0.45):
    u, d = uv(c)
    if abs(u) < H + pad and -RETURN - 0.2 < d < 1.0:
        return True  # the pavilion: front, sides and the old recess
    for a, b in FACES.values():
        f, ln = frame_ab(a, b)
        q = Vector((c.x - a[0], c.y - a[1], 0))
        if abs(q.dot(f.n)) < pad and -0.05 < q.dot(f.r) < ln + 0.05:
            return True
    return False


def in_pavilion(c, _n=None):
    u, d = uv(c)
    return (abs(u) < H + 0.02 and d > -RETURN - 0.6) or (abs(u) < H + 1.3 and d > -RETURN + 1.1)


def remove_old():
    bpy.data.objects.remove(need("Cole Hall south Mission gable"))
    bpy.data.objects.remove(need("Cole Hall west portico arcade"))
    n = clip("TW_Cole_roof_towers", lambda c, _n: uv(c)[1] > -8)
    n += clip("Susan A. Cole Hall walls", lambda c, nn: abs(nn.z) < 0.3 and on_face(c, 0.2))
    for s in ("TW_Cole_windows_SW", "TZ_Cole_windows_EN", "TZ_Cole_sill_drips_EN", "UE_Cole_east_arch_drips", "UF_Cole_east_arched_GF",
              "UE_Cole_east_belt"):
        n += clip(s, lambda c, _n: on_face(c))
    cuts = [(F.p(s * (H + 0.02), 0), F.r) for s in (-1, 1)] + [(F.p(0, 0, -RETURN - 0.6), F.n), (F.p(0, 0, -RETURN + 1.1), F.n)]
    for s in ("Susan A. Cole Hall barrel tile eave", "Susan A. Cole Hall eave soffit", "Susan A. Cole Hall hip + ridge",
              "Susan A. Cole Hall roof (LiDAR)"):
        n += clip(s, in_pavilion, cuts)
    return n


# ---------------------------------------------------------------- pieces
def window(w, shape, sill=None, **k):
    """A dark-framed sash window with a dark backing: the viewer's glass is see-through."""
    k = dict(dict(cols=1, rows=2, border=0.1, bar=0.07), **k)
    fr.backed(w, shape, DEPTH, sill=sill, **k)


def label(b, f, u0, u1, v=138.02):
    """The thin label moulding over a window or a group: a bar with two short drops."""
    b.box(f, u0, u1, v, v + 0.14, 0, 0.12, "trim", "b")
    for a in (u0 + 0.08, u1 - 0.2):
        b.box(f, a, a + 0.12, v - 0.26, v, 0, 0.09, "trim", "bt")


def strings(b, f, u0, u1, belt=True):
    for (a, c), o in ((STRING, 0.07), *(((BELT, 0.05),) if belt else ())):
        b.box(f, u0, u1, a, c, 0, o, "trim", "b")


def quatrefoil(v, n=6):
    """Wide four-lobed window (photo: 2.3 by 1.6 m)."""
    def half(cx, cy, rx, ry, a0):
        return [(cx + rx * math.cos(a0 + math.pi * i / n), v + cy + ry * math.sin(a0 + math.pi * i / n)) for i in range(n + 1)]
    q = math.pi / 2
    return (half(0.74, 0, 0.44, 0.42, -q) + [(0.68, v + 0.42), (0.68, v + 0.5)] + half(0, 0.5, 0.5, 0.3, 0)
            + [(-0.68, v + 0.5), (-0.68, v + 0.42)] + half(-0.74, 0, 0.44, 0.42, q) + [(-0.68, v - 0.42), (-0.68, v - 0.5)]
            + half(0, -0.5, 0.5, 0.3, 2 * q) + [(0.68, v - 0.5), (0.68, v - 0.42)])


def gable_line():
    """Right half of the gable's top, from the shoulder to the bell arch."""
    n, q = 6, math.pi / 2
    half = [(GABLE, 146.6), (5.35, 146.6)]
    half += [(3.65 + 1.7 * math.cos(q * i / n), 146.75 + 1.65 * math.sin(q * i / n)) for i in range(n + 1)]
    half += [(3.35, 148.4), (3.35, 148.62)]
    half += [(3.35 - 1.35 * math.sin(q * i / n), 148.62 + 1.28 * (1 - math.cos(q * i / n))) for i in range(1, n + 1)]
    return half + [(1.25, 149.9), (1.25, 151.0), (1.38, 151.0), (0.0, 151.6)]


# ---------------------------------------------------------------- the pavilion
def pavilion(b):
    half = gable_line()
    top = half + [(-u, v) for u, v in half[-2::-1]]
    w = Wall(b, F, [(-GABLE, BASE), (GABLE, BASE)] + top)
    # bell arch: open right through
    bell = w.hole(arch(-0.47, 149.95, 0.94, 0.65, n=8), 0.4)
    b.box(F, -0.04, 0.04, 150.7, 151.0, -0.24, -0.16, "lamp", "t")
    fr.lathe(b, F, 0, -0.2, [(0.3, 150.12), (0.24, 150.25), (0.17, 150.6), (0.0, 150.75)], "lamp", 8)
    for s in (-1, 1):
        u = s * 3.95
        window(w, rect(u - 0.62, 135.3, 1.24, 2.38), sill=0.3)
        label(b, F, u - 1.0, u + 1.0)
        window(w, arch(u - 0.62, 139.42, 1.24, 1.85, n=8), rows=[0.5])
        hood_ring(b, F, u, 141.27, 0.8, 0.14, n=8)
        window(w, arch(s * 0.92 - 0.62, 139.42, 1.24, 1.85, n=8), rows=[0.5])
    hood_ring(b, F, 0, 141.27, 1.72, 0.18, n=14)
    for a, c in ((-GABLE, -4.75), (-3.15, -1.56), (-0.28, 0.28), (1.56, 3.15), (4.75, GABLE)):
        b.box(F, a, c, 141.2, 141.3, 0, 0.05, "trim", "b")
    o = fr.disc(0, 142.42, 0.42, 12)
    window(w, o, cols=[], rows=[], border=0.07)
    q = quatrefoil(145.65)
    window(w, q, cols=[0.2, 0.8], rows=[], border=0.07)
    w.surround(q, 0.17, 0.06)
    # the door
    dr = arch(-1.15, 133.2, 2.3, 3.4, n=12)
    w.hole(dr, 0.35)
    b.poly(F, [dr], "shadow", -0.38)
    fr.glaze(b, F, dr, 0.35, cols=[0.26, 0.74], rows=[2.2 / 4.55, 3.4 / 4.55], border=0.12, bar=0.1, frame="door")
    hood = [p for p in arch(-0.62, 136.6, 1.24, 0.0, n=8)]
    for p, r in zip(hood, hood[1:]):
        b.face([F.p(p[0] * 1.1, 136.6 + (p[1] - 136.6) * 1.1, -0.3), F.p(r[0] * 1.1, 136.6 + (r[1] - 136.6) * 1.1, -0.3),
                F.p(*r, -0.3), F.p(*p, -0.3)], "door")
    fr.doors(b, F, -1.05, 1.05, 133.22, 2.18, 2, -0.3, panes=(2, 1), stile=0.2, kick=0.42, frame="door")
    hood_ring(b, F, 0, 136.6, 1.3, 0.26, n=12)
    for s in (-1, 1):
        b.box(F, *sorted((s * 1.28, s * 1.9)), 136.48, 136.62, 0, 0.09, "trim", "b")
    for a, c in ((-GABLE, -1.2), (1.2, GABLE)):
        b.box(F, a, c, *STRING, 0, 0.07, "trim", "b")
    b.box(F, -GABLE, GABLE, *BELT, 0, 0.05, "trim", "b")
    fr.letters(b, F, "COLE HALL", 0, 138.42, 0.36)
    w.build()
    # behind the gable: its back, its edge and a tiled saddle that runs into the main roof
    back = Frame(F.p(0, 0, -0.4), -F.n)
    b.poly(back, [[(-u, v) for u, v in ([(-GABLE, 142.4), (GABLE, 142.4)] + top)][::-1], [(-u, v) for u, v in bell][::-1]], "wall")
    b.edge(F, top, -0.4, 0, "wall", closed=False)
    for p, r in zip(top[1:-2], top[2:-1]):  # a thin raised moulding along the curve
        if abs(p[0]) > 1.4 or abs(r[0]) > 1.4:
            v = Vector((r[0] - p[0], r[1] - p[1])).normalized()
            m = (-v.y * 0.2, v.x * 0.2)
            b.face([F.p(*p, 0.05), F.p(*r, 0.05), F.p(r[0] + m[0], r[1] + m[1], 0.05), F.p(p[0] + m[0], p[1] + m[1], 0.05)], "trim")
            b.face([F.p(p[0] + m[0], p[1] + m[1], 0.05), F.p(r[0] + m[0], r[1] + m[1], 0.05), F.p(r[0] + m[0], r[1] + m[1], 0),
                    F.p(p[0] + m[0], p[1] + m[1], 0)], "trim")
    for s in (-1, 1):
        q = [F.p(0, 148.2, -0.4), F.p(0, 148.2, -14), F.p(s * 6.1, 144.4, -14), F.p(s * 6.1, 144.4, -0.4)]
        b.face(q if s > 0 else q[::-1], "tile")


def tower(b, s):
    """One tower bay (s=-1 west, 1 east): front, outer side, and the open belvedere."""
    T = F.moved(d=TOWER_D)
    lo, hi = sorted((s * GABLE, s * H))
    o0, o1 = sorted((s * GABLE, s * OUT))
    deck = 145.75
    outline = [(lo, BASE), (hi, BASE), (hi, EAVE), (o1, EAVE), (o1, deck), (o0, deck), (o0, EAVE), (lo, EAVE)]
    w = Wall(b, T, [p for i, p in enumerate(outline) if p != outline[i - 1]])
    u = s * 8.45
    window(w, rect(u - 0.8, 131.65, 1.6, 1.9))
    window(w, rect(u - 0.8, 135.3, 1.6, 2.38), sill=0.3)
    label(b, T, u - 1.2, u + 1.2)
    window(w, rect(u - 0.8, 139.42, 1.6, 2.35))
    # the little shelf and blind arch over the top window
    b.box(T, u - 1.25, u + 1.25, 142.35, 142.55, 0, 0.3, "trim", "b")
    for c in (u - 1.1, u + 0.9):
        b.box(T, c, c + 0.2, 141.95, 142.35, 0, 0.18, "trim", "bt")
    w.blind(arch(u - 0.75, 142.6, 1.5, 0.25, n=8), 0.2)
    hood_ring(b, T, u, 142.85, 0.75, 0.16, n=8)
    strings(b, T, lo, hi)
    w.build()
    b.quad(Frame(T.p(s * GABLE, 0), F.r * -s), *((-TOWER_D, 0) if s < 0 else (0, TOWER_D)), BASE, deck, 0, "wall")
    # outer side, with one window a floor
    S = Frame(T.p(s * H, 0), F.r * s)  # right: u from 0 back to +RETURN; left: from -RETURN to 0
    a, c = (0, RETURN + TOWER_D) if s > 0 else (-RETURN - TOWER_D, 0)
    sw = Wall(b, S, rect(a, BASE, c - a, EAVE - BASE))
    m = (a + c) / 2 - s * 0.2
    for v, h in ((131.85, 1.65), (135.3, 2.38), (139.42, 2.2)):
        window(sw, rect(m - 0.55, v, 1.1, h), sill=0.2 if v == 135.3 else None)
    sw.build()
    strings(b, S, a, c)
    fr.downpipe(b, S, (c - 0.15) if s > 0 else (a + 0.15), BASE + 1, EAVE, mat="pipe")
    # the belvedere: deck, piers, posts, balusters, beam and roof
    side = OUT - GABLE
    uc = s * (OUT + GABLE) / 2
    C = Frame(F.p(uc, 0, TOWER_D - side / 2), F.n)
    b.face([C.p(x, deck, y) for x, y in ((-side / 2, side / 2), (side / 2, side / 2), (side / 2, -side / 2), (-side / 2, -side / 2))], "slab")
    cap = [T.p(s * H, EAVE, 0), T.p(s * H, EAVE, -side), T.p(s * OUT, EAVE, -side), T.p(s * OUT, EAVE, 0)]
    b.face(cap if s > 0 else cap[::-1], "trim")
    h = side / 2
    for k, n in enumerate((F.n, F.r, -F.n, -F.r)):
        G = Frame(C.p(0, 0) + Vector(n) * h, n)
        if k:
            b.quad(G, -h, h, 141.0, deck, 0, "wall")
        b.box(G, -h, h, deck - 0.1, deck + 0.02, 0, 0.06, "trim", "b")
        b.box(G, -h, -h + 0.85, deck, 146.6, -0.4, 0, "wall", "d")
        b.box(G, h - 0.85, h - 0.4, deck, 146.6, -0.4, 0, "wall", "dr")
        b.box(G, -0.32, 0.32, deck, 146.6, -0.4, 0, "wall", "d")
        for p in (-h + 0.3, 0.0):
            b.box(G, p - 0.17, p + 0.17, 146.6, 148.45, -0.37, -0.03, "wood", "td")
        for a0, a1 in ((-h + 0.85, -0.32), (0.32, h - 0.85)):
            b.box(G, a0, a1, 146.42, 146.54, -0.26, -0.14, "wood", "lr")
            for i in range(4):
                x = a0 + (a1 - a0) * (i + 0.5) / 4
                b.box(G, x - 0.06, x + 0.06, deck, 146.42, -0.25, -0.15, "wood", "td")
        b.box(G, -h, h, 148.4, 148.75, -0.34, 0.0, "wood", "lr")
        fr.brackets(b, G, -h + 0.3, h - 0.3, 148.78, 4, out=0.55, h=0.3, w=0.14)
    fr.hip(b, C, -h, h, -h, h, 148.75, 1.45, out=0.72, fascia=0.16)
    fr.lathe(b, C, 0, 0, [(0.16, 150.2), (0.2, 150.5), (0.1, 150.62), (0.21, 150.85), (0.0, 151.1)], "tile", 8)


# ---------------------------------------------------------------- wings
def rows_of(b, name, columns, door=None):
    """One wing wall. columns: groups of window centres as fractions of the wall."""
    f, ln = frame_ab(*FACES[name])
    w = Wall(b, f, rect(0, BASE, ln, EAVE + 0.2 - BASE))
    for g in columns:
        cs = [c * ln for c in g]
        hw = 0.55
        for c in cs:
            window(w, arch(c - hw, 139.45, 2 * hw, 1.85, rise=0.2, n=4))
            window(w, rect(c - hw, 135.3, 2 * hw, 2.2))
            if g is not door:
                window(w, rect(c - hw, 131.9, 2 * hw, 1.6))
        a, e = cs[0] - hw - 0.3, cs[-1] + hw + 0.3
        w.sill(a, e, 135.3)
        w.sill(a, e, 139.45, h=0.12, out=0.08)
        label(b, f, a, e)
    if door:
        c = door[0] * ln
        d = w.hole(rect(c - 0.6, 131.45, 1.2, 2.1), DEPTH)
        b.poly(f, [d], "frame", -DEPTH)
        b.quad(f, c - 0.42, c + 0.42, 131.75, 133.4, -DEPTH + 0.02, "glass")
    w.build()
    strings(b, f, 0, ln, belt=False)
    return f, ln


# photo, west wing from its inside corner to the pavilion: 1, 4, 1 (door below), 4, 1
WING = [[0.04], [0.165, 0.222, 0.279, 0.336], [0.49], [0.645, 0.702, 0.759, 0.816], [0.94]]
INNER = [[0.14, 0.25, 0.36], [0.62, 0.73, 0.84]]


def wings(b):
    f, ln = rows_of(b, "west wing", WING, WING[2])
    fr.downpipe(b, f, 0.095 * ln, BASE + 1, EAVE, mat="pipe")
    g = [[1 - c for c in q[::-1]] for q in WING[::-1]]
    f, ln = rows_of(b, "east wing", g, g[2])
    fr.downpipe(b, f, 0.905 * ln, BASE + 1, EAVE, mat="pipe")


def west_side(b):
    f, ln = frame_ab(*FACES["west side"])
    w = Wall(b, f, rect(0, BASE - 0.7, ln, EAVE + 0.2 - BASE + 0.7))
    j = 28.0  # the downpipe: the tall hall ends, the rows of rooms begin (LiDAR: the ridge drops here)
    for k in range(4):
        c = j - 6.2 - 5.7 * k
        window(w, arch(c - 1.15, 135.5, 2.3, 4.15, n=12), cols=[0.27, 0.73], rows=[0.16, 0.32, 0.47, 0.63, 0.79], bar=0.06)
        hood_ring(b, f, c, 139.65, 1.3, 0.18, n=10)
        w.sill(c - 1.4, c + 1.4, 135.5)
        window(w, rect(c - 0.3, 132.9, 0.6, 0.6), rows=1)
    c = j - 1.35
    window(w, rect(c - 0.55, 137.4, 1.1, 2.5), sill=0.2)
    d = w.hole(rect(c - 0.85, 130.25, 1.7, 2.35), 0.25)
    b.poly(f, [d], "door", -0.25)
    fr.doors(b, f, c - 0.8, c + 0.8, 130.28, 2.25, 2, -0.23, panes=(1, 1), stile=0.22, kick=0.45, frame="door")
    label(b, f, c - 1.15, c + 1.15, 132.95)
    fr.letters(b, f, "COLE HALL", c, 134.2, 0.26)
    for x in (c - 1.35, c + 1.0):
        b.box(f, x, x + 0.3, 132.3, 132.9, 0.1, 0.4, "lamp")
        b.box(f, x + 0.12, x + 0.18, 132.9, 133.0, 0, 0.28, "lamp", "b")
    rows = [[1.0, 2.4, 3.8, 5.25, 6.65], [9.5], [12.7, 14.1]]
    for g in rows:
        for c in g:
            window(w, arch(j + c - 0.55, 139.45, 1.1, 1.85, rise=0.2, n=4))
            window(w, rect(j + c - 0.55, 135.3, 1.1, 2.2))
        a, e = j + g[0] - 0.85, j + g[-1] + 0.85
        w.sill(a, e, 135.3)
        w.sill(a, e, 139.45, h=0.12, out=0.08)
        label(b, f, a, e)
    for c in (1.0, 3.85, 6.75, 9.55, 12.7):
        window(w, rect(j + c - 0.5, 131.75, 1.0, 1.7))
    w.build()
    b.box(f, 0, ln, *STRING, 0, 0.07, "trim", "b")
    fr.downpipe(b, f, j, 130.2, EAVE, mat="pipe")


# ---------------------------------------------------------------- steps
LAND, SILL = 131.8, 133.2


def steps(b):
    def flight(u0, u1, d, z, n, rise, run, mat):
        """n steps going down and out from the edge d at height z; returns where they end."""
        for i in range(n):
            b.quad(F, u0, u1, z - (i + 1) * rise, z - i * rise, d + i * run, mat)
            if i < n - 1:
                q = z - (i + 1) * rise
                b.face([F.p(u0, q, d + i * run), F.p(u0, q, d + (i + 1) * run), F.p(u1, q, d + (i + 1) * run), F.p(u1, q, d + i * run)], mat)
        return d + (n - 1) * run
    top, n, run = 1.35, 9, 0.32
    b.face([F.p(-1.8, SILL, -0.35), F.p(-1.8, SILL, top), F.p(1.8, SILL, top), F.p(1.8, SILL, -0.35)], "step")
    foot = flight(-1.8, 1.8, top, SILL, n, (SILL - LAND) / n, run, "step")
    edge = 7.3
    b.face([F.p(-2.6, LAND, foot), F.p(-2.6, LAND, edge), F.p(2.6, LAND, edge), F.p(2.6, LAND, foot)], "slab")
    end = flight(-2.6, 2.6, edge, LAND, 5, 0.14, 0.34, "slab")
    for s in (-1, 1):
        a, c = sorted((s * 1.8, s * 2.25))
        # the sloping white wall with a pier at its foot
        prof = [(0, BASE), (foot + 0.1, BASE), (foot + 0.1, LAND + 0.55), (top + 0.1, SILL + 0.6), (0, SILL + 0.6)]  # (d, v)
        b.poly(Frame(F.p(c, 0), F.r), [[(-d, v) for d, v in prof][::-1]], "wall")
        b.poly(Frame(F.p(a, 0), -F.r), [prof], "wall")
        for (d0, v0), (d1, v1) in zip(prof[2:4], prof[3:5]):
            b.face([F.p(a, v0, d0), F.p(c, v0, d0), F.p(c, v1, d1), F.p(a, v1, d1)], "trim")
        m = (a + c) / 2
        b.box(F, m - 0.36, m + 0.36, BASE, LAND + 0.75, foot + 0.1, foot + 0.82, "wall", "d")
        b.box(F, m - 0.42, m + 0.42, LAND + 0.75, LAND + 0.87, foot + 0.04, foot + 0.88, "trim", "")
        z = LAND + 0.87  # globe lamp
        fr.lathe(b, F, m, foot + 0.46, [(0.17, z), (0.17, z + 0.12), (0.06, z + 0.3), (0.045, z + 1.9), (0.1, z + 1.95)], "lamp", 6)
        fr.lathe(b, F, m, foot + 0.46, [(0.08, z + 1.95), (0.19, z + 2.08), (0.19, z + 2.22), (0.0, z + 2.36)], "globe", 8)
        z = SILL + 0.6  # flower urn (its planting is left out)
        fr.lathe(b, F, m, top - 0.45, [(0.16, z), (0.1, z + 0.12), (0.3, z + 0.45), (0.0, z + 0.4)], "trim", 8)
        # black handrail inside the wall
        x = s * 1.7
        P = [(x, SILL + 0.95, top), (x, LAND + 0.95, foot)]
        for k in (0.0, 0.05):
            q = [F.p(x + dx, v, d) for (x, v, d), dx in ((P[0], -0.03), (P[1], -0.03), (P[1], 0.03), (P[0], 0.03))]
            b.face(q if k else q[::-1], "lamp")
        for x, v, d in P:
            b.box(F, x - 0.025, x + 0.025, v - 1.1, v, d - 0.025, d + 0.025, "lamp", "d")
        # garden wall along the terrace edge, with a pier at the steps
        a, c = sorted((s * 2.6, s * 3.35))
        b.box(F, a, c, BASE - 0.3, LAND + 0.95, edge - 0.3, end + 0.2, "wall", "d")
        b.box(F, a - 0.06, c + 0.06, LAND + 0.95, LAND + 1.09, edge - 0.36, end + 0.26, "trim", "")
        a, c = sorted((s * 3.35, s * 12.4))
        b.box(F, a, c, BASE - 0.3, LAND + 0.35, edge, edge + 0.4, "wall", "d")
        b.box(F, a, c, LAND + 0.35, LAND + 0.47, edge - 0.06, edge + 0.46, "trim", "")
    return end


# the tall thin evergreens each side of the steps (both photos) stood as wide oaks and hid the front: name, height (LiDAR)
TREES = {"T_PinOak_L1_0203": 21.0, "T_PinOak_L1_0205": 17.5, "T_PinOak_L1_0212": 18.8, "T_PinOak_L1_0194": 17.5, "T_RedMaple_L1_0199": 17.0}
PINE = "Tree_WhitePine_LOD1.001"  # the model's white pine (a mesh)
SLIM = 0.65  # crown width against the pine's own shape (LiDAR: 6 to 7 m)


def light_pine(src, budget=2500):
    """A copy of the pine for phones: of its wood only the largest pieces, up to `budget` triangles (the full tree has
    32,000 in twigs), and every needle card as a solid tuft of three slim triangles. The cards are a thin cut-out
    picture that fades to nothing from 45 m, so the trees stood bare there; a tuft holds at every distance."""
    import bmesh
    me = src.copy()
    me.name = "COLES_white_pine_light_UNVERIFIED"
    bark = {i for i, m in enumerate(me.materials) if m and m.name.startswith("Bark_")}
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, parts = set(), []
    for f0 in bm.faces:
        if f0.material_index not in bark or f0 in seen:
            continue
        part, todo = [], [f0]
        seen.add(f0)
        while todo:
            f = todo.pop()
            part.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        parts.append((sum(f.calc_area() for f in part), len(parts), part))
    gone, n = [], 0
    for _area, _i, part in sorted(parts, reverse=True):
        t = sum(len(f.verts) - 2 for f in part)
        if n and n + t > budget:
            gone += part
        else:
            n += t
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    leaf = next(i for i, m in enumerate(me.materials) if m and m.name.startswith("Leaf_"))
    me.materials[leaf] = bpy.data.materials[plain("Leaf_COLES_pine_tuft_UNVERIFIED", (0.078, 0.102, 0.033), 0.9)]
    cards = [f for f in bm.faces if f.material_index == leaf]
    for i, f in enumerate(cards):
        if i % 3 == 2:  # the photo's pines are thin: the sky and the wall show through them
            continue
        # the long side runs from the stem (the end nearer the trunk) outwards
        a, c, d, e = (v.co.copy() for v in f.verts)
        if (a - c).length < (c - d).length:
            a, c, d, e = c, d, e, a
        foot, tip = (a + e) / 2, (c + d) / 2
        if foot.xy.length > tip.xy.length:
            foot, tip = tip, foot
        side, up = (e - a) / 2, f.normal * 0.12
        for k, reach, lift in ((-1.0, 0.8, -1), (0.0, 1.0, 1), (1.0, 0.8, -1)):
            end = foot + (tip - foot) * reach + side * k + up * lift
            w = (tip - foot).cross(f.normal).normalized() * 0.15
            g = bm.faces.new([bm.verts.new(p) for p in (foot.lerp(end, 0.25) - w, end, foot.lerp(end, 0.25) + w)])
            g.material_index = leaf
    bmesh.ops.delete(bm, geom=cards, context="FACES")
    # the campus's pine has no stem below 4.4 m, so its crown hung in the air: a tapering one, bare to the crown
    ring = [[bm.verts.new((r * math.cos(a * math.pi / 4), r * math.sin(a * math.pi / 4), z)) for a in range(8)]
            for r, z in ((0.5, -0.4), (0.38, 0.5), (0.3, 6.0), (0.18, 12.0), (0.05, 18.0))]
    for p, q in zip(ring, ring[1:]):
        for a in range(8):
            g = bm.faces.new((p[a], p[(a + 1) % 8], q[(a + 1) % 8], q[a]))
            g.material_index = min(bark)
            g.smooth = True
    bm.to_mesh(me)
    bm.free()
    if len(me.polygons) < 2000:
        raise SystemExit(f"{TAG}: the light pine has only {len(me.polygons)} faces")
    return me


def evergreens():
    if PINE not in bpy.data.meshes:
        raise SystemExit(f"{TAG}: no mesh {PINE}")
    me = light_pine(bpy.data.meshes[PINE])
    zs = [v.co.z for v in me.vertices]
    for i, (name, high) in enumerate(TREES.items()):
        found = [o for o in bpy.data.objects if o.name == name or o.name.startswith(name + "_moved_")]  # ws444 moved two
        if len(found) != 1:
            raise SystemExit(f"{TAG}: {len(found)} trees named {name}")
        ob = found[0]
        k = high / (max(zs) - min(zs))
        at = ob.matrix_world.translation.copy()
        ob.data = me
        ob.rotation_mode = "XYZ"
        ob.matrix_world = Matrix.LocRotScale(at, Euler((0, 0, i * 1.3)), Vector((k * SLIM, k * SLIM, k)))


def main():
    coll = need("TW_Cole_roof_towers").users_collection[0]
    gone = remove_old()
    evergreens()
    tris = 0
    for name, parts in (("COLES_pavilion_UNVERIFIED", (pavilion,)), ("COLES_towers_UNVERIFIED", (lambda b: tower(b, -1), lambda b: tower(b, 1))),
                        # the west side goes with the wings: on its own its centre lies in the next viewer tile (x < -160)
                        ("COLES_wings_UNVERIFIED", (wings, west_side)),
                        ("COLES_inner_sides_UNVERIFIED", (lambda b: rows_of(b, "west block inner side", INNER),
                                                          lambda b: rows_of(b, "east block inner side", INNER))),
                        ("COLES_steps_UNVERIFIED", (steps,))):
        b = fr.Build(name, MATS)
        for p in parts:
            p(b)
        ob = b.finish(coll)
        ob["evidence"] = "collegetour-1825 and commons-susan-cole-hall-exterior photos; LiDAR footprint and gable top"
        tris += b.tris()
        print(TAG, name, b.tris(), flush=True)
    print(f"{TAG} south front: -{gone} old faces, +{tris} triangles", flush=True)


main()
