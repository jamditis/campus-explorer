"""Life Hall: the main entrance pavilion and the low wings beside it, from the photo (hlo-cefront, Dec. 20, 2026; #566).

Photo (ref, not in git): life-hall/montclarion-main-entrance-pavilion.jpg.
Where: the middle red roof on the west side, at the end of the walk (Esri World Imagery; 3DEP LiDAR NJ_NW6Co_2017: hip peak
150.8 m at (8, 67.5); the photo shows the roof steeper, so it goes 1 m higher here), its eave 148.3, the wings' flat roof 144.5). The photo's pavilion is about 8.5 m wide under a 10.6 m roof.
- White stucco, a tiled hip roof on a dark red eave, a 4 by 2 window, a string course; a deep round arch in a tan stone
  surround with four dark red doors under a glazed fan.
- Low white wings with a tan band along the top, a tan stone base and tall windows with dark red bars.
- The flat roof comes down to its measured height, 144.6 m; the model had it 3.1 m too high, so the whole building stood
  too tall. The tiled roof of the north block gets its south slope.
- The entrance the model had (one roof further north, marked UNVERIFIED) goes: no walk leads there.
UNVERIFIED: the windows of the curved south wing beyond the first, sizes +-0.3 m. Needs fronts.py beside it. Tag FLIFE.
"""
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.realpath(sys._getframe().f_code.co_filename))
BLENDER = os.path.normpath(os.path.join(HERE, "..", "..", ".."))  # the shared fronts.py
if BLENDER not in sys.path:
    sys.path.insert(0, BLENDER)
import fronts as fr  # noqa: E402

TAG = "FLIFE"
rect, arch, Frame, Wall = fr.rect, fr.arch, fr.Frame, fr.Wall
if any(o.name.startswith("LIFEF_") for o in bpy.data.objects):
    raise SystemExit(f"{TAG} already applied")

MATS = dict(
    wall=fr.plain("LIFEF_stucco_white_UNVERIFIED", (0.83, 0.82, 0.79), 0.9), trim=fr.plain("LIFEF_stucco_white_UNVERIFIED", (0.83, 0.82, 0.79)),
    stone=fr.plain("LIFEF_stone_tan_UNVERIFIED", (0.56, 0.45, 0.35), 0.85), sill="LIFEF_stone_tan_UNVERIFIED",
    frame=fr.plain("LIFEF_frame_darkred_UNVERIFIED", (0.17, 0.016, 0.018), 0.6), wood="LIFEF_frame_darkred_UNVERIFIED",
    glass=fr.plain("COLEG_glass_bluegrey_UNVERIFIED", (0.10, 0.13, 0.16), 0.15),
    shadow=fr.plain("COLEG_window_backing_bluegrey_UNVERIFIED", (0.035, 0.045, 0.06), 0.6), tile=fr.roof_tile(),
    roof=fr.plain("LIFEF_roof_membrane_grey_UNVERIFIED", (0.5, 0.49, 0.47), 0.95), slab=fr.plain("UE_Cole_step_concrete_UNVERIFIED", (0.55, 0.53, 0.48), 0.9),
)
G, BASE = 137.66, 136.4  # floor at the door; wall foot, below the ground
WING_TOP, ROOF = 144.95, 144.6
EAVE, RISE = 147.95, 3.4

f0, L0 = fr.frame_ab((4.14, 74.30), (1.63, 63.57))  # the roof's west edge (map outline), north end first
F = f0.moved(u=L0 / 2, d=-1.0)  # u=0 the door, d=0 the pavilion's front wall
HW = 4.25
MID = 7.4  # half width of the strip cleared of the old tiled roof
# the wings' west walls, north to south (map outline), as seen from outside: left to right
NORTH = ((13.74, 86.58), (10.18, 72.75))
SOUTH = [(6.74, 62.35), (5.39, 57.27), (3.36, 53.44), (1.35, 47.80), (-0.26, 39.39)]


def uvd(c):
    q = Vector((c.x - F.o.x, c.y - F.o.y, 0))
    return q.dot(F.r), q.dot(F.n)


def in_middle(c, _n=None):
    u, d = uvd(c)
    return abs(u) < MID and -13.2 < d < 2.4


def near_wing(c, out=1.5, back=0.5, slack=0.02):
    """Within a strip along the wings' west walls."""
    for a, b in [NORTH, *zip(SOUTH, SOUTH[1:])]:
        f, ln = fr.frame_ab(a, b)
        q = Vector((c.x - a[0], c.y - a[1], 0))
        if -back < q.dot(f.n) < out and 0.02 - slack < q.dot(f.r) < ln + slack:
            return True
    return False


def remove_old():
    n = 0
    for o in [o for o in bpy.data.objects if o.name.startswith("Life Hall main entrance (main, 3i UNVERIFIED)")]:
        bpy.data.objects.remove(o)
        n += 1
    if n < 20:
        raise SystemExit(f"{TAG}: the old entrance has {n} parts, expected about 40")
    faces = 0
    faces += fr.clip(fr.need("Life Hall walls", TAG), lambda c, nn: abs(nn.z) < 0.4 and (in_middle(c) or near_wing(c, 0.2, 0.2)))
    for s in ("Life Hall window reveals", "Life Hall sill course", "S07_Life_Hall_windows"):
        faces += fr.clip(fr.need(s, TAG), lambda c, _n: in_middle(c) or near_wing(c, 0.6, 0.6))
    cuts = [(F.p(s * MID, 0), F.r) for s in (-1, 1)] + [(F.p(0, 0, -13.2), F.n)]
    for s in ("Life Hall barrel tile eave", "Life Hall eave soffit", "Life Hall hip + ridge", "Life Hall roof (LiDAR)",
              "Gutters half-round", "Downspouts (3f)", "Eave drip / moss streaks on stucco", "Downspout splash blocks"):
        faces += fr.clip(fr.need(s, TAG), lambda c, _n: in_middle(c) or near_wing(c, 1.8, 1.25, 1.4), cuts, in_middle)
    return n, faces


EDGE = (13.74, 86.58)  # the north block's tiled roof ends on this line, which runs east-south-east
HIGH, LOW = 147.74, ROOF


def north_line(x):
    return EDGE[1] - 0.25 * (x - EDGE[0])


def low_part(c):
    """The flat-roofed body of Life Hall (LiDAR: 144.3 to 144.7 m)."""
    return -1.5 < c.x < 59 and c.y < north_line(min(c.x, 33.0)) - 0.01 and c.y > 4


def lower_roof():
    """Bring the flat roof, and what stands on it, down to the measured height."""
    import bmesh
    ob = fr.need("Life Hall roof (LiDAR)", TAG)
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(mw)
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(*EDGE, 0), plane_no=(0.25, 1, 0))
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if all(abs(v.co.y - north_line(v.co.x)) < 1e-3 for v in e.verts)])
    n = 0
    for v in bm.verts:
        fs = v.link_faces
        if v.co.z > 145.3 and fs and all(low_part(f.calc_center_median()) for f in fs):
            v.co.z = max(145.3, LOW) if v.co.z < 146 else LOW
            n += 1
    bm.transform(mw.inverted())
    bm.to_mesh(ob.data)
    bm.free()
    for name in ("Roof_vent", "Roof_hvac", "el roof exhaust fan hoods"):
        o = fr.need(name, TAG)
        if o.data.users > 1:
            o.data = o.data.copy()
        m, i = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            c = m @ v.co
            if low_part(c) and 147.3 < c.z < 151.5:
                c.z -= HIGH - LOW
                v.co = i @ c
    return n


def north_slope(b):
    """The south slope of the north block's tiled roof, down to its eave over the flat roof."""
    f, ln = fr.frame_ab((12.6, north_line(12.6)), (31.6, north_line(31.6)))
    P = f.p
    b.face([P(0, 145.45, 0.7), P(ln, 145.45, 0.7), P(ln - 5.2, 148.95, -5), P(5.2, 148.95, -5)], "tile")
    b.face([P(0, 145.2, 0.7), P(ln, 145.2, 0.7), P(ln, 145.45, 0.7), P(0, 145.45, 0.7)], "frame")
    b.face([P(0, 145.2, 0), P(ln, 145.2, 0), P(ln, 145.2, 0.7), P(0, 145.2, 0.7)], "frame")
    b.quad(f, 1.0, ln - 0.6, ROOF - 0.2, 145.2, 0, "wall")


def pavilion(b):
    w = Wall(b, F, rect(-HW, BASE, 2 * HW, EAVE - BASE))
    fr.backed(w, rect(-1.82, 145.3, 3.64, 1.75), cols=4, rows=2, border=0.1, bar=0.07)
    b.box(F, -2.0, 2.0, 147.08, 147.32, 0, 0.05, "trim", "b")
    for k, (g, half) in enumerate(((F, HW), (F.side(HW), None), (F.side(-HW, False), None))):
        a, c = (-half, half) if half else ((0, 9.0) if k == 1 else (-9.0, 0))
        b.box(g, a, c, 144.5, 144.64, 0, 0.07, "trim", "b")
        if k:
            b.quad(g, a, c, BASE, EAVE, 0, "wall")
            b.box(g, a if k == 1 else -5.6, 5.6 if k == 1 else c, BASE, G + 1.2, 0, 0.05, "stone", "b")
    b.quad(Frame(F.p(0, 0, -9.0), -F.n), -HW, HW, 143.5, EAVE, 0, "wall")
    # the arch: a tan stone surround round a deep recess
    r, sp, deep = 1.82, 3.95, 0.85
    hole = w.hole(arch(-r, G, 2 * r, sp, n=18), deep, reveal="stone")
    fr.hood_ring(b, F, 0, G + sp, r, 0.62, 0.06, 18, mat="stone")
    for s in (-1, 1):
        a, c = sorted((s * r, s * (r + 0.62)))
        b.box(F, a, c, BASE, G + sp, 0, 0.06, "stone", "bt")
        a, c = sorted((s * (r + 0.62), s * HW))
        b.box(F, a, c, BASE, G + 1.2, 0, 0.05, "stone", "b")
    b.poly(F, [hole], "shadow", -deep - 0.03)
    head = 2.62
    fan = [(-r, G + head + 0.55)] + [(r, G + head + 0.55)] + hole[2:]
    fr.glaze(b, F, fan, deep, cols=4, rows=[0.34, 0.67], border=0.12, bar=0.08, solid=True)
    b.box(F, -r, r, G + head, G + head + 0.55, -deep, -deep + 0.12, "frame", "blr")
    fr.doors(b, F, -r, r, G, head, 4, -deep + 0.03, panes=(1, 2), stile=0.13, kick=0.12)
    for u in (-1.02, -0.8, 0.8, 1.02):  # pull bars
        b.box(F, u - 0.025, u + 0.025, G + 0.95, G + 1.4, -deep + 0.05, -deep + 0.1, "lamp", "b")
    for s in (-1, 1):
        b.box(F, s * 3.05 - 0.22, s * 3.05 + 0.22, G + 2.75, G + 3.0, 0, 0.2, "metal", "b")
    w.build()
    C = F.moved(d=-4.5)
    fr.hip(b, C, -HW, HW, -4.5, 4.5, EAVE, RISE, out=1.02, fascia=0.34)


def wing(b, a, c, windows, ends=(0, 0)):
    """One low wing wall from a to c (as seen from outside, left to right). ends: how far it runs on to the pavilion."""
    f, ln = fr.frame_ab(a, c)
    u0, u1 = -ends[0], ln + ends[1]
    w = Wall(b, f, rect(u0, BASE, u1 - u0, WING_TOP - BASE))
    for u, wd in windows:
        fr.backed(w, rect(u - wd / 2, G + 0.95, wd, 3.9), cols=4, rows=5, border=0.1, bar=0.065)
        b.box(f, u - wd / 2 - 0.2, u + wd / 2 + 0.2, G + 4.87, G + 5.1, 0, 0.05, "trim", "b")
    cut = sorted((u - wd / 2, u + wd / 2) for u, wd in windows)
    xs = [u0] + [x for q in cut for x in q] + [u1]
    for p, q in zip(xs[::2], xs[1::2]):
        b.box(f, p, q, BASE, G + 1.15, 0, 0.06, "stone", "b")
    for p, q in cut:
        b.box(f, p, q, BASE, G + 0.93, 0, 0.06, "stone", "b")
    b.box(f, u0, u1, WING_TOP - 0.62, WING_TOP - 0.12, 0, 0.08, "stone", "b")
    b.box(f, u0, u1, WING_TOP - 0.12, WING_TOP + 0.04, -0.4, 0.16, "stone", "d")
    b.quad(Frame(f.p(0, 0, -0.35), -f.n), -u1, -u0, ROOF - 0.3, WING_TOP, 0, "wall")
    z = ROOF + 0.025  # over the old roof, so the two do not flicker
    b.face([f.p(u0, z, -0.35), f.p(u1, z, -0.35), f.p(u1, z, -1.9), f.p(u0, z, -1.9)], "roof")
    w.build()


def wings(b):
    ln = (Vector(NORTH[1]) - Vector(NORTH[0])).length
    wing(b, *NORTH, [(ln + 1.2 - x, 2.9) for x in (2.75, 7.75, 12.75)], (0, 1.3))
    for i, (a, c) in enumerate(zip(SOUTH, SOUTH[1:])):
        ln = (Vector(c) - Vector(a)).length
        wing(b, a, c, {0: [(1.6, 2.9)], 1: [(ln / 2, 2.6)], 2: [(ln / 2, 2.9)], 3: [(2.4, 2.6), (6.2, 2.6)]}[i], (1.4 if i == 0 else 0, 0))
    # the flat roof round the pavilion, where the old tiled one was
    P = F.p
    corners = [P(-MID - 0.05, 0, -5.8), P(-MID - 0.05, 0, -13.3), P(MID + 0.05, 0, -13.3), P(MID + 0.05, 0, -5.0)]
    fr.flat_roof(b, [(p.x, p.y) for p in corners], ROOF + 0.03, "roof")


def walk(b):
    """The walk from the long path to the doors (Esri World Imagery), laid just over the ground."""
    top, P = G + 0.04, F.p
    rows = [(0.06, top, top), (9.0, 137.75, top), (17.65, 137.79, 137.715)]  # distance out, height at the left and right edge
    for (d0, l0, r0), (d1, l1, r1) in zip(rows, rows[1:]):
        b.face([P(-2.6, l0, d0), P(-2.6, l1, d1), P(2.6, r1, d1), P(2.6, r0, d0)], "slab")
        b.face([P(-2.6, l0 - 0.35, d0), P(-2.6, l1 - 0.35, d1), P(-2.6, l1, d1), P(-2.6, l0, d0)], "slab")
        b.face([P(2.6, r1 - 0.35, d1), P(2.6, r0 - 0.35, d0), P(2.6, r0, d0), P(2.6, r1, d1)], "slab")
    b.face([P(-1.82, top - 0.01, -0.85), P(-1.82, top - 0.01, 0.06), P(1.82, top - 0.01, 0.06), P(1.82, top - 0.01, -0.85)], "slab")


def bed_spots():
    """Places of the shrubs in the two beds beside the door (photo: low evergreens): (u, d, size, turn)."""
    for s in (-1, 1):
        for i in range(6):
            yield s * (3.35 + 0.95 * i), (0.95, 1.9)[i % 2], 0.95 + 0.22 * ((i * 5) % 3), 1.7 * i + s


def beds(b):
    """A planting bed each side of the door, on the ground, and the two lamp posts of the photo."""
    t = fr.need("Terrain_LiDAR_DTM_1m", TAG)
    near = [c for c in (t.matrix_world @ v.co for v in t.data.vertices) if abs(uvd(c)[0]) < 12 and -3 < uvd(c)[1] < 6]
    if len(near) < 60:
        raise SystemExit(f"{TAG}: only {len(near)} ground points at the beds")

    def at(u, d, up):
        q = F.p(u, 0, d)
        z = max(c.z for c in sorted(near, key=lambda c: (c.x - q.x) ** 2 + (c.y - q.y) ** 2)[:4])
        return Vector((q.x, q.y, z + up))
    for s in (-1, 1):
        us, ds = [2.75, 4.2, 5.7, 7.2, 8.9], [0.05, 1.4, 2.75]
        for i in range(4):
            for j in range(2):
                q = [at(s * us[i], ds[j], 0.06), at(s * us[i], ds[j + 1], 0.06), at(s * us[i + 1], ds[j + 1], 0.06), at(s * us[i + 1], ds[j], 0.06)]
                b.face(q if s > 0 else q[::-1], "soil")
        rim = [at(s * 2.75, d, 0.06) for d in ds] + [at(s * u, 2.75, 0.06) for u in us[1:]] + [at(s * 8.9, d, 0.06) for d in (1.4, 0.05)]
        for p, q in zip(rim, rim[1:]):
            w = [p, p - Vector((0, 0, 0.25)), q - Vector((0, 0, 0.25)), q]
            b.face(w if s > 0 else w[::-1], "soil")
        z = at(s * 3.2, 2.3, 0.0).z
        fr.lathe(b, F, s * 3.2, 2.3, [(0.2, z - 0.1), (0.2, z + 0.25), (0.08, z + 0.6), (0.06, z + 3.1), (0.12, z + 3.2)], "lamp", 6)
        fr.lathe(b, F, s * 3.2, 2.3, [(0.12, z + 3.2), (0.23, z + 3.4), (0.2, z + 3.65), (0.0, z + 3.95)], "globe", 8)
    src = fr.need("shrub_000", TAG)
    for i, (u, d, k, turn) in enumerate(bed_spots()):
        o = bpy.data.objects.new(f"LIFEF_bed_shrub_{i:02d}_UNVERIFIED", src.data)
        o.matrix_world = Matrix.LocRotScale(at(u, d, 0.08), Euler((0, 0, turn)), Vector((k * 1.2, k * 1.2, k)))
        b.extra = getattr(b, "extra", []) + [o]


def main():
    MATS.update(soil="OB_planter_bark_mulch_UNVERIFIED", globe="WS339_Lamp_globe_opal_UNVERIFIED")
    MATS.update(lamp=fr.plain("WS339_Lamp_black_UNVERIFIED", (0.02, 0.02, 0.02), 0.4), metal=fr.plain("LIFEF_light_grey_UNVERIFIED", (0.35, 0.35, 0.34)))
    coll = fr.need("Life Hall walls", TAG).users_collection[0]
    lower_roof()
    parts, gone = remove_old()
    tris = 0
    for name, fn in (("LIFEF_pavilion_UNVERIFIED", pavilion), ("LIFEF_wings_UNVERIFIED", wings), ("LIFEF_north_slope_UNVERIFIED", north_slope), ("LIFEF_walk_concrete_UNVERIFIED", walk),
                     ("LIFEF_beds_UNVERIFIED", beds)):
        b = fr.Build(name, MATS)
        fn(b)
        b.finish(coll)["evidence"] = "montclarion-main-entrance-pavilion photo; Esri World Imagery; 3DEP LiDAR 2017"
        for o in getattr(b, "extra", ()):
            coll.objects.link(o)
        tris += b.tris()
    print(f"{TAG} entrance: -{parts} old parts, -{gone} faces, +{tris} triangles", flush=True)


main()
