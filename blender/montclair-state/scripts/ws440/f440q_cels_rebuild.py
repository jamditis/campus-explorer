"""CELS rebuilt from the photos: bays, Mission gables, louvred attic, deep eave, hipped tile roof.

Plan, eave and roof heights: USGS 3DEP lidar 2017 (fitted axes, 66.5 degrees). Storeys, windows
and trim: read from the photos, so their sizes are UNVERIFIED. Replaces every old CELS shell part
and window.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(sys._getframe().f_code.co_filename))
import fronts  # noqa: E402  (shared parts, beside this file)

ORIGIN, ANGLE = (67.7, 166.69), math.radians(66.5)
CA, SA = math.cos(ANGLE), math.sin(ANGLE)
COLL = "CELS_rebuilt_20261219"

# ---------------------------------------------------------------- remove the old building
OLD = [
    "CELS L0 base cap @143.15 (UNVERIFIED)",
    "CELS L0_south_box+base (LiDAR 143.15 m flat; outline UNVERIFIED",
    "CELS L1 terrace rail (UNVERIFIED photo 17139916979)",
    "CELS L1_east_wing (LiDAR 147.65 m terrace; outline UNVERIFIED +",
    "CELS L2 cornice band below eave (UNVERIFIED)",
    "CELS L2 red-tile hip ring + maroon eave (eave 160.5 / ridge 163",
    "CELS L2 string course @147.65 (UNVERIFIED)",
    "CELS L2_main walls (eave 160.5; LiDAR median 162.7; outline UNV",
    "CELS L_mech_0 (LiDAR 168.77 m; type UNVERIFIED)",
    "CELS L_mech_1 (LiDAR 168.66 m; type UNVERIFIED)",
    "CELS_entry_W_pane_UNVERIFIED",
]
VENTS = ["Roof_vent", "el roof exhaust fan hoods (generic, UNVERIFIED type)"]


def remove_old():
    missing = [n for n in OLD + VENTS if n not in bpy.data.objects]
    wins = [o for o in bpy.data.objects if o.type == "EMPTY"
            and o.name.startswith(("CELS_win_", "CELS0_win_", "CELS1_win_"))]
    if missing or len(wins) != 249:
        raise SystemExit(f"f440_cels: missing {missing}; {len(wins)} window empties, expected 249")
    for o in [bpy.data.objects[n] for n in OLD] + wins:
        bpy.data.objects.remove(o, do_unlink=True)
    for n in VENTS:
        cut_vents(bpy.data.objects[n])
    return len(OLD) + len(wins)


def cut_vents(o):
    """Take the generic roof vents that stood on the old CELS roof out of a campus-wide mesh."""
    if max(abs(x) for x in o.matrix_world.translation) > 1e-6:
        raise SystemExit(f"f440_cels: {o.name} is not at the origin")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    gone = []
    for v in bm.verts:
        dx, dy = v.co.x - ORIGIN[0], v.co.y - ORIGIN[1]
        s, t = dx * CA + dy * SA, dx * SA - dy * CA
        if -3 < s < 62 and -2 < t < 48 and v.co.z > 140:
            gone.append(v)
    if not gone:
        raise SystemExit(f"f440_cels: no vents on the CELS roof in {o.name}")
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


# ---------------------------------------------------------------- University Promenade in front
AXIS, ALONG, RIGHT = (28.79, 134.37), (0.3982, 0.9173), (0.9173, -0.3982)
CURBS = ["OL_Schmitt_entrance_walk_edge_curb", "OM_Schmitt_curb_control_joints"]
UNDER = ["OL_Schmitt_walk_island_lawn_caps", "Footpaths_OSM"]  # what the new paving must cover


def promenade(coll):
    """The promenade is 5.9 m wide in the 2020 ortho. The old model drew a narrow walk with a curb
    there: take the curb off the paving and pave the strip of lawn that lies on its east part."""
    missing = [n for n in [*CURBS, *UNDER] if n not in bpy.data.objects]
    if missing:
        raise SystemExit(f"f440_cels: missing {missing}")
    for n in CURBS:
        o = bpy.data.objects[n]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        gone = []
        for f in bm.faces:
            c = o.matrix_world @ f.calc_center_median()
            x, y = c.x - AXIS[0], c.y - AXIS[1]
            if abs(x * RIGHT[0] + y * RIGHT[1]) < 3.1 and 0 < x * ALONG[0] + y * ALONG[1] < 34:
                gone.append(f)
        if not gone:
            raise SystemExit(f"f440_cels: nothing of {n} on the promenade")
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                  [p.vertices[:] for p in o.data.polygons])
             for o in (bpy.data.objects[n] for n in UNDER)]
    n, v, f = 24, [], []
    for i in range(n + 1):
        a = 11.6 + 21.4 * i / n
        for d in (0.15, 2.35, 2.95):
            x, y = (AXIS[k] + a * ALONG[k] + d * RIGHT[k] for k in (0, 1))
            hits = [t.ray_cast(Vector((x, y, 150)), Vector((0, 0, -1)))[0] for t in trees]
            hits = [h.z for h in hits if h] or [trees[0].find_nearest(Vector((x, y, 138.1)))[0].z]
            v.append((x, y, max(hits) + 0.03))
    for i in range(n):
        for k in (0, 1):
            q = i * 3 + k
            f.append((q, q + 1, q + 4, q + 3))
    me = bpy.data.meshes.new("University Promenade east strip (ortho 2020)")
    me.from_pydata(v, [], f)
    me.materials.append(plain("SW_concrete_base", (0.44, 0.43, 0.40), 0.85))
    me.materials.append(plain("SW_brick_base", (0.32, 0.11, 0.07), 0.88))
    for i, q in enumerate(me.polygons):
        q.material_index = i % 2
    coll.objects.link(bpy.data.objects.new(me.name, me))
    print("F440_PROMENADE z", round(min(q[2] for q in v), 2), round(max(q[2] for q in v), 2))


# ---------------------------------------------------------------- materials
def plain(name, rgb, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m


MATS = {
    "wall": ("COLE_stucco_plain_bq", (0.8, 0.785, 0.74)),
    "trim": ("CELS_trim_buff_plain_UNVERIFIED", (0.60, 0.54, 0.44)),
    "base": ("CELS_base_block_plain_UNVERIFIED", (0.36, 0.34, 0.31)),
    "red": ("CELS_maroon_frame_plain_UNVERIFIED", (0.16, 0.03, 0.03), 0.6),
    "louvre": ("CELS_louvre_dark_plain_UNVERIFIED", (0.035, 0.011, 0.012), 0.8),
    "glass": ("North_Feliciano_glass_dark", (0.05, 0.06, 0.07), 0.05),
    "tile": ("MSU_roof_tile_plain_red", (0.41, 0.13, 0.068), 0.8),
    "deck": ("CM_roof_membrane_plain", (0.62, 0.62, 0.6), 0.85),
    "steel": ("CELS_stack_steel_plain_UNVERIFIED", (0.5, 0.51, 0.52), 0.5),
    "gold": ("CELS_sign_gold_plain_UNVERIFIED", (0.55, 0.36, 0.1), 0.5),
    "paver": ("CELS_terrace_paver_plain_UNVERIFIED", (0.36, 0.17, 0.12), 0.9),
    "sedum": ("CELS_green_roof_sedum_grass_UNVERIFIED", (0.13, 0.17, 0.04), 0.95),
}


class Mesh(fronts.Build):
    """A fronts.py mesh that can also turn a free face to the side it must be seen from."""

    def __init__(self, name):
        mats = {k: v[0] for k, v in MATS.items()}
        super().__init__(name, dict(mats, frame=mats["red"], wood=mats["red"]))

    def to(self, pts, mat, want):
        n = Vector((0, 0, 0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n += Vector(a).cross(Vector(b))
        if n.length > 1e-7:
            self.face(pts if n.dot(Vector(want)) > 0 else pts[::-1], mat)


def W(u, v, z):
    """Plan metres (u north along the west front, v east) to the model frame."""
    return (ORIGIN[0] + u * CA + v * SA, ORIGIN[1] + u * SA - v * CA, z)


def D(du, dv, dz=0.0):
    return (du * CA + dv * SA, du * SA - dv * CA, dz)


def cut(outer):
    """Triangles of a flat plan polygon."""
    return [[outer[k] for k in t]
            for t in tessellate_polygon([[Vector((*p, 0)) for p in outer]])]


class Wall:
    """A wall plane named by plan metres: s runs along it, z is height, d is the distance out.

    It turns s into the u of a fronts.py Frame, which always runs to the right."""

    def __init__(self, mesh, at, along, out):
        self.m, self.at, self.al, self.n = mesh, at, along, out
        self.N, self.S = D(*out), D(*along)
        self.F = fronts.Frame(W(*at, 0), self.N)
        self.sg = 1 if self.F.r.dot(Vector(self.S)) > 0 else -1

    def p(self, s, z, d=0.0):
        return tuple(self.F.p(self.sg * s, z, d))

    def out(self, d):
        return Wall(self.m, (self.at[0] + self.n[0] * d, self.at[1] + self.n[1] * d),
                    self.al, self.n)

    def fr(self, ring):
        return ring if self.sg > 0 else [(-s, z) for s, z in ring[::-1]]

    def us(self, s0, s1):
        return (s0, s1) if self.sg > 0 else (-s1, -s0)

    def quad(self, s0, s1, z0, z1, d, mat):
        self.m.quad(self.F, *self.us(s0, s1), z0, z1, d, mat)

    def box(self, s0, s1, z0, z1, d0, d1, mat, sides="lrtb"):
        """A part standing out from d0 to d1: front and the named sides (l: low s, r: high s)."""
        name = dict(l="l", r="r") if self.sg > 0 else dict(l="r", r="l")
        skip = "b" + "".join(v for k, v in dict(name, t="t", b="d").items() if k not in sides)
        self.m.box(self.F, *self.us(s0, s1), z0, z1, d0, d1, mat, skip)

    def poly(self, outer, holes, mat, d=0.0):
        self.m.poly(self.F, [self.fr(r) for r in [outer] + holes], mat, d)

    def reveal(self, ring, depth, mat="wall"):
        self.m.edge(self.F, self.fr(ring), -depth, 0, mat, inward=True)

    def glaze(self, ring, depth, **k):
        fronts.glaze(self.m, self.F, self.fr(ring), depth, **k)

    def surround(self, ring, t, d, mat):
        fronts.Wall(self.m, self.F, []).surround(self.fr(ring), t, d, mat)


def arch(c, w, z0, zs, n=14):
    """Outline of a round arch: bottom z0, spring zs, width w, centre c."""
    return fronts.arch(c - w / 2, z0, w, zs - z0, n=n)


def rect(c, w, z0, z1):
    return fronts.rect(c - w / 2, z0, w, z1 - z0)


def window(w, c, wd, z0, z1, cols=2, rows=4, sill=True, trim=True, near=False):
    """A straight window: reveal, dark glass, red bars, flat stucco surround, stone sill."""
    ring = rect(c, wd, z0, z1)
    w.reveal(ring, 0.2)
    w.glaze(ring, 0.2, cols=cols, rows=rows, border=0.07, bar=0.06, solid=near)
    if trim:
        w.surround(ring, 0.2, 0.04, "wall")
    if sill:
        w.box(c - wd / 2 - 0.3, c + wd / 2 + 0.3, z0 - 0.16, z0, 0, 0.12, "trim")
    return ring


def arch_window(w, c, wd, z0, zs, cols=4, zbars=(), depth=0.3):
    """A round-headed window with a stucco band round it. zbars: heights of the cross bars."""
    ring, h = arch(c, wd, z0, zs), zs + wd / 2 - z0
    w.reveal(ring, depth)
    w.glaze(ring, depth, cols=cols, rows=[(z - z0) / h for z in zbars], border=0.12, bar=0.1,
            solid=True)
    w.surround(ring, 0.17, 0.05, "wall")
    return ring


# ---------------------------------------------------------------- heights
ZB, ZBASE = 136.2, 138.5  # wall foot (below ground), top of the block base
STRING = (143.0, 143.35)
G = (138.7, 141.2)  # ground-floor windows
FL = [(144.45, 146.95), (149.1, 151.6), (153.6, 156.1)]  # upper windows, three rows
ZC = (157.1, 157.5)  # cornice under the louvres
LV = (157.6, 159.2)  # louvred openings
ZT = 159.5  # top of wall, inside the eave
WW = 1.45  # window width
EAVE, SLOPE, OV, RUN = 159.05, 0.65, 1.4, 8.37


def base(w, s0, s1, gaps=()):
    cut = s0
    for a, b in list(gaps) + [(s1, s1)]:
        if a > cut:
            w.box(cut, a, ZB, ZBASE - 0.16, 0, 0.08, "base", "lr")
            w.box(cut, a, ZBASE - 0.16, ZBASE, 0, 0.14, "trim")
        cut = b


def course(w, s0, s1, gaps=()):
    cut = s0
    for a, b in list(gaps) + [(s1, s1)]:
        if a > cut:
            w.box(cut, a, STRING[0], STRING[0] + 0.13, 0, 0.07, "wall")
            w.box(cut, a, STRING[0] + 0.2, STRING[1] - 0.09, 0, 0.13, "wall")
            w.box(cut, a, STRING[1] - 0.09, STRING[1], 0, 0.19, "trim")
        cut = b


def cornice(w, s0, s1):
    w.box(s0, s1, ZC[0], ZC[0] + 0.2, 0, 0.1, "trim")
    w.box(s0, s1, ZC[0] + 0.2, ZC[1], 0, 0.22, "trim")


def pipe(w, s, zfoot=ZB):
    """Red-brown downpipe: strut from the eave, hopper, pipe, joint at the moulding."""
    d0, d1, h = 0.02, 0.2, 0.09
    w.box(s - h, s + h, zfoot, 156.5, d0, d1, "red", "lr")
    w.box(s - 0.17, s + 0.17, 156.5, 156.95, d0, 0.3, "red", "lrtb")
    if zfoot < STRING[0]:
        w.box(s - 0.13, s + 0.13, STRING[0] - 0.35, STRING[1] + 0.1, d0, 0.26, "red")
    a, b = (156.9, 0.32), (158.72, 1.0)
    for q, ww in ((h, 1), (-h, -1)):
        w.m.to([w.p(s + q, a[0], a[1] - 0.09), w.p(s + q, a[0], a[1] + 0.09),
                  w.p(s + q, b[0], b[1] + 0.09), w.p(s + q, b[0], b[1] - 0.09)], "red",
                 Vector(w.S) * ww)
    for q, ww in ((0.09, 1), (-0.09, -1)):
        w.m.to([w.p(s - h, a[0], a[1] + q), w.p(s + h, a[0], a[1] + q),
                  w.p(s + h, b[0], b[1] + q), w.p(s - h, b[0], b[1] + q)], "red",
                 Vector(w.N) * ww)


def louvres(w, s0, s1):
    """The row of dark louvred openings between stucco piers; returns the holes."""
    n = max(1, round((s1 - s0) / 2.35))
    pitch, holes = (s1 - s0) / n, []
    for i in range(n):
        c, wd = s0 + pitch * (i + 0.5), pitch - 0.5
        ring = rect(c, wd, *LV)
        w.reveal(ring, 0.35)
        w.quad(c - wd / 2, c + wd / 2, *LV, -0.35, "louvre")
        w.box(c - 0.05, c + 0.05, *LV, -0.35, -0.28, "red", "lr")
        holes.append(ring)
    return holes


def wall(w, s0, s1, cols, rows=FL, ground=(), z0=ZB, attic=True, extra=(), top=ZT, skip=()):
    """A stretch of plain wall with its windows. cols: window centres on the upper floors."""
    holes = list(extra)
    for c in ground:
        holes.append(window(w, c, WW, *G))
    for i, (a, b) in enumerate(rows):
        for c in cols:
            if (i, c) not in skip:
                holes.append(window(w, c, WW, a, b))
    if attic:
        holes += louvres(w, s0, s1)
        cornice(w, s0, s1)
    w.poly([(s0, z0), (s1, z0), (s1, top), (s0, top)], holes, "wall")


# ---------------------------------------------------------------- the gabled bay
def gable_bay(w, c, h, out, groups, zlow, hood=True):
    """The bay that stands forward: windows in threes or pairs, hood, niche and gable."""
    b = w.out(out)
    holes = []
    for a, z in FL:
        for s, wd, n in groups:
            holes.append(window(b, s, wd, a, z, cols=n, trim=len(groups) != 3,
                                sill=len(groups) != 3))
        if len(groups) == 3:
            s0, s1 = groups[0][0] - 0.75, groups[-1][0] + 0.75
            b.box(s0, s1, a - 0.16, a, 0, 0.12, "trim")
    nz = (158.15, 159.75)
    ring = arch(c, 0.85, nz[0], nz[1], 10)
    holes.append(ring)
    b.reveal(ring, 0.4)
    b.poly(ring, [], "louvre", -0.4)
    b.surround(ring, 0.2, 0.06, "wall")
    b.box(c - 0.8, c + 0.8, nz[0] - 0.15, nz[0], 0, 0.14, "trim")
    g = fronts.mission_gable(c - h, c + h, zlow, 160.25, 162.7)
    b.poly(g, holes, "wall")
    back = out + 0.55
    m, ring = b.m, b.fr(g)
    m.edge(b.F, ring, -back, 0, "wall")
    top = [p for p in g if p[1] >= 160.2]
    rear = fronts.Frame(b.p(0, 0, -back), -Vector(b.N))
    m.poly(rear, [[(-s, z) for s, z in b.fr([(c - h, 159.0), (c + h, 159.0)] + top)][::-1]],
           "wall")
    fronts.outline_coping(m, b.F, [(b.sg * s, z) for s, z in top], w=0.12, out=0.1, back=back + 0.1,
                          mat="trim")
    if hood:
        fronts.hood(m, b.F, b.sg * c - 2.35, b.sg * c + 2.35, 156.95, 157.8, 1.15, wood="red")
    return b


# ---------------------------------------------------------------- roof and eaves
W0, S1, S2, P1, E0 = -0.1, 2.1, -1.0, 13.0, 29.75
A1, E2, A2, E1, N2, N1, P2 = 36.9, 45.5, 49.1, 42.15, 59.8, 56.5, 13.0
WC = (S1 + N1) / 2  # middle of the west front
GW, GS = 13.15, 20.6  # west gables left and right of the middle; north and south gables
HW, HS = 3.3, 3.0


def roof(m):
    r = RUN

    def pl(edge, pts, mat="tile", z=None):
        m.to([W(u, v, EAVE + SLOPE * edge(u, v) if z is None else z) for u, v in pts], mat,
               (0, 0, 1))

    def notched(edge, pts, axis, gables, half, depth):
        """A roof plane with the eave cut out where a gable stands; pts[0], pts[1] is the eave."""
        (u0, v0), (u1, v1) = pts[:2]
        ring = [pts[0]]
        for c in gables:
            for s, d in ((c - half, 0), (c - half, depth), (c + half, depth), (c + half, 0)):
                ring.append((s, v0 + d) if axis == "u" else (u0 + (d if u0 < 20 else -d), s))
        for t in cut(ring + pts[1:]):
            pl(edge, t)

    back = OV + 0.5
    notched(lambda u, v: v - W0, [(S1, W0), (N1, W0), (N1 - r, W0 + r), (S1 + r, W0 + r)], "u",
            (WC - GW, WC + GW), HW, back)
    pl(lambda u, v: u - S1, [(S1, W0), (S1 + r, W0 + r), (S1 + r, P1 + r), (S1, P1)])
    pl(lambda u, v: v - P1, [(S2, P1), (S1, P1), (S1 + r, P1 + r), (S2 + r, P1 + r)])
    notched(lambda u, v: u - S2, [(S2, P1), (S2, E0), (S2 + r, E0 - r), (S2 + r, P1 + r)], "v",
            (GS,), HS, back)
    pl(lambda u, v: E0 - v, [(S2, E0), (S2 + r, E0 - r), (A1 + r, E0 - r), (A1, E0)])
    k = (A2 - A1) / 2
    t, r2 = (A1 + k, E1 - k), (A1 + k, E2 - k)
    pl(lambda u, v: u - A1, [(A1, E0), (A1 + r, E0 - r), (A1 + r, E1 - r), t, r2, (A1, E2)])
    pl(lambda u, v: E2 - v, [(A1, E2), r2, (A2, E2)])
    pl(lambda u, v: A2 - u, [(A2, E2), r2, t, (A2, E1)])
    pl(lambda u, v: E1 - v, [(A2, E1), t, (A1 + r, E1 - r), (N2 - r, E1 - r), (N2, E1)])
    notched(lambda u, v: N2 - u, [(N2, P2), (N2, E1), (N2 - r, E1 - r), (N2 - r, P2 + r)], "v",
            (GS,), HS, back)
    pl(lambda u, v: v - P2, [(N2, P2), (N2 - r, P2 + r), (N1 - r, P2 + r), (N1, P2)])
    pl(lambda u, v: N1 - u, [(N1, W0), (N1, P2), (N1 - r, P2 + r), (N1 - r, W0 + r)])
    ring = [(S1 + r, W0 + r), (N1 - r, W0 + r), (N1 - r, P2 + r), (N2 - r, P2 + r),
            (N2 - r, E1 - r), (A1 + r, E1 - r), (A1 + r, E0 - r), (S1 + r, E0 - r)]
    zt = EAVE + SLOPE * r
    for tri in cut(ring):
        pl(None, tri, "deck", zt - 0.6)
    cu, cv = 28.0, 14.0
    for a, b in zip(ring, ring[1:] + ring[:1]):
        mid = (cu - (a[0] + b[0]) / 2, cv - (a[1] + b[1]) / 2)
        nn = (-(b[1] - a[1]), b[0] - a[0])
        m.to([W(*a, zt), W(*b, zt), W(*b, zt - 0.6), W(*a, zt - 0.6)], "deck",
               D(*nn) if nn[0] * mid[0] + nn[1] * mid[1] > 0 else D(-nn[0], -nn[1]))
    # small tiled roofs that run back from each gable
    zr, zl = 161.9, EAVE + SLOPE * back + 0.02

    def dormer(c, half, at, eave):
        d = (zr - EAVE) / SLOPE
        f, bk = at(c, eave + back - 0.02), at(c, eave + d)
        for s in (-1, 1):
            e = at(c + s * half, eave + back - 0.02)
            m.to([W(*f, zr), W(*bk, zr), W(*e, zl)], "tile", (0, 0, 1))

    dormer(WC - GW, HW, lambda s, d: (s, d), W0)
    dormer(WC + GW, HW, lambda s, d: (s, d), W0)
    dormer(GS, HS, lambda s, d: (S2 + d, s), 0)
    dormer(GS, HS, lambda s, d: (N2 - d, s), 0)
    # plant on the flat roof: a low box and the round steel vents
    for u0, u1, v0, v1 in ((11.6, 14.8, 9.8, 17.0), (43.2, 47.0, 9.9, 18.6)):
        q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        m.to([W(*p, 165.2) for p in q], "deck", (0, 0, 1))
        for a, b in zip(q, q[1:] + q[:1]):
            m.to([W(*a, 163), W(*b, 163), W(*b, 165.2), W(*a, 165.2)], "deck",
                   D(b[1] - a[1], -(b[0] - a[0])))
    for u, v in ((13.2, 11.1), (13.2, 13.4), (13.2, 15.8), (44.9, 11.0), (44.9, 13.2),
                 (44.9, 15.4), (44.9, 17.6)):
        prof = [(0.45, 165.2), (0.45, 165.9), (0.82, 166.2), (0.8, 166.9), (0.58, 168.7)]
        n = 12
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                q = [(r0, a, z0), (r0, b, z0), (r1, b, z1), (r1, a, z1)]
                m.to([W(u + rr * math.cos(t), v + rr * math.sin(t), z) for rr, t, z in q],
                       "steel", D(math.cos((a + b) / 2), math.sin((a + b) / 2), 0.1 - (r1 - r0)))
        m.to([W(u + 0.58 * math.cos(2 * math.pi * i / n), v + 0.58 * math.sin(2 * math.pi * i / n),
                  168.7) for i in range(n)], "louvre", (0, 0, 1))


def eaves(m):
    """Deep bracketed eave: fascia, sloping soffit and brackets, open where a gable stands."""
    pts = [(S1, W0), (N1, W0), (N1, P2), (N2, P2), (N2, E1), (A2, E1), (A2, E2), (A1, E2),
           (A1, E0), (S2, E0), (S2, P1), (S1, P1)]
    n = len(pts)
    zs = EAVE - 0.42
    zw = zs + SLOPE * OV * 0.9
    dirs = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        dirs.append(((b[0] - a[0]) / ln, (b[1] - a[1]) / ln, ln))
    cuts = {0: [(WC - GW - S1, HW), (WC + GW - S1, HW)], 3: [(GS - P2, HS)], 9: [(E0 - GS, HS)]}
    for i in range(n):
        a = pts[i]
        dx, dy, ln = dirs[i]
        out = (dy, -dx)
        pv, nx = dirs[i - 1], dirs[(i + 1) % n]
        # at an outside corner the wall line is shorter than the eave, at an inside one longer
        t0 = OV if pv[0] * dy - pv[1] * dx > 0 else -OV
        t1 = OV if dx * nx[1] - dy * nx[0] > 0 else -OV

        def q(s, d, z, a=a, dx=dx, dy=dy, out=out):
            return W(a[0] + dx * s - out[0] * d, a[1] + dy * s - out[1] * d, z)

        spans, s = [], 0.0
        for c, h in sorted(cuts.get(i, [])):
            spans.append((s, c - h))
            s = c + h
        spans.append((s, ln))
        N = D(*out)
        for s0, s1 in spans:
            w0, w1 = s0 + (t0 if s0 == 0 else 0), s1 - (t1 if s1 == ln else 0)
            g0, g1 = (-0.07 * (1 if t0 > 0 else -1) if s0 == 0 else s0,
                      ln + 0.07 * (1 if t1 > 0 else -1) if s1 == ln else s1)
            m.to([q(s0, 0, zs), q(s1, 0, zs), q(s1, 0, EAVE), q(s0, 0, EAVE)], "red", N)
            # gutter along the top of the fascia
            m.to([q(g0, -0.07, EAVE - 0.16), q(g1, -0.07, EAVE - 0.16), q(g1, -0.07, EAVE + 0.03),
                    q(g0, -0.07, EAVE + 0.03)], "red", N)
            m.to([q(g0, -0.07, EAVE - 0.16), q(g1, -0.07, EAVE - 0.16), q(s1, 0, EAVE - 0.16),
                    q(s0, 0, EAVE - 0.16)], "red", (0, 0, -1))
            m.to([q(g0, -0.07, EAVE + 0.03), q(g1, -0.07, EAVE + 0.03), q(s1, 0, EAVE + 0.02),
                    q(s0, 0, EAVE + 0.02)], "red", (0, 0, 1))
            m.to([q(s0, 0, zs), q(s1, 0, zs), q(w1, OV, zw), q(w0, OV, zw)], "red", (0, 0, -1))
            for s, lim, ww in ((s0, 0, -1), (s1, ln, 1)):
                if s != lim:  # the end of an eave beside a gable
                    m.to([q(s, 0, zs), q(s, 0, EAVE), q(s, OV, EAVE + SLOPE * OV), q(s, OV, zw)],
                           "red", D(dx * ww, dy * ww))
            k = max(1, round((w1 - w0) / 1.6))
            for j in range(k + 1):
                s = w0 + 0.2 + (w1 - w0 - 0.4) * j / k
                d0, d1, hh = 0.25, OV + 0.02, 0.1
                z0 = zs + (zw - zs) * d0 / OV
                lo = [(d0, z0 - 0.16), (d1, zw - 0.3)]
                hi = [(d0, z0), (d1, zw)]
                for x, ww in ((hh, 1), (-hh, -1)):
                    m.to([q(s + x, *lo[0]), q(s + x, *lo[1]), q(s + x, *hi[1]), q(s + x, *hi[0])],
                           "red", D(dx * ww, dy * ww))
                m.to([q(s - hh, *lo[0]), q(s + hh, *lo[0]), q(s + hh, *lo[1]), q(s - hh, *lo[1])],
                       "red", (0, 0, -1))
                m.to([q(s - hh, *lo[0]), q(s + hh, *lo[0]), q(s + hh, *hi[0]), q(s - hh, *hi[0])],
                       "red", N)


# ---------------------------------------------------------------- the west front
def west(m):
    v = W0 + OV
    u0, u1 = S1 + OV, N1 - OV
    w = Wall(m, (0, v), (1, 0), (0, -1))
    half = WC - u0
    for sg in (-1, 1):
        def at(*xs, sg=sg):
            return sorted(WC + sg * x for x in xs)

        # corner part: one window, pipe, a pair
        s0, s1 = at(GW + HW, half)
        cols = at(17.9, 20.2, 23.8)
        wall(w, s0, s1, cols, ground=cols)
        pipe(w, WC + sg * 22.05)
        pipe(w, WC + sg * (half - 0.35))
        # under the bay: the arched door, red bars, shut on one plane
        g0, g1 = at(GW - HW, GW + HW)
        c = WC + sg * GW
        ring = arch_window(w, c, 3.0, ZBASE, 139.95, cols=4, zbars=(139.35, 140.2, 140.9))
        zl = 142.35
        w.poly([(g0, ZB), (g1, ZB), (g1, zl), (g0, zl)], [ring], "wall")
        tri = [(c - 1.05, 0.8, 2), (c, 0.8, 2), (c + 1.05, 0.8, 2)]
        b = gable_bay(w, c, HW, 0.9, tri, 142.75)
        # the flared underside of the bay and its ledge
        m.to([w.p(g0, zl), w.p(g1, zl), b.p(g1, 142.75), b.p(g0, 142.75)], "wall", (0, 0, -1))
        for s, ww in ((g0, -1), (g1, 1)):
            m.to([w.p(s, zl), b.p(s, 142.75), w.p(s, 142.75)], "wall", Vector(w.S) * ww)
        b.box(g0 - 0.08, g1 + 0.08, 142.75, 142.95, -0.9, 0.08, "wall")
        # between the bay and the entrance: a pair astride a pipe
        s0, s1 = at(3.6, GW - HW)
        cols = at(5.5, 8.0)
        wall(w, s0, s1, cols, ground=cols, attic=False, top=ZC[0])
        pipe(w, WC + sg * 6.75)
    # the entrance: two storeys high, stone surround, red screen and fanlight
    aw, zs, dp = 4.6, 143.4, 1.1
    ring = arch(WC, aw, 137.0, zs, 20)
    cols = [WC - 1.3, WC + 1.3]
    inner = [window(w, c, WW, *FL[i]) for i in (1, 2) for c in cols]
    w.poly([(WC - 3.6, ZB), (WC + 3.6, ZB), (WC + 3.6, ZC[0]), (WC - 3.6, ZC[0])],
           [ring] + inner, "wall")
    a0, a1 = WC - (GW - HW), WC + (GW - HW)
    att = louvres(w, a0, a1)
    cornice(w, a0, a1)
    w.poly([(a0, ZC[0]), (a1, ZC[0]), (a1, ZT), (a0, ZT)], att, "wall")
    w.reveal(ring, dp)
    w.surround(ring, 0.85, 0.2, "wall")
    back = w.out(-dp)
    back.poly(ring, [], "red", 0)
    r = aw / 2
    for i in range(4):  # fanlight, transom lights and four door leaves
        s0, s1 = WC - r + aw * i / 4 + 0.1, WC - r + aw * (i + 1) / 4 - 0.1

        def top(s):
            return zs + math.sqrt(max(0.0, (r - 0.16) ** 2 - (s - WC) ** 2))

        n = 5
        arc = [(s0 + (s1 - s0) * j / n, top(s0 + (s1 - s0) * j / n)) for j in range(n, -1, -1)]
        back.poly([(s0, 143.0), (s1, 143.0)] + arc, [], "glass", 0.02)
        for z in (143.75, 144.5):
            if z < min(top(s0), top(s1)):
                back.box(s0, s1, z - 0.025, z + 0.025, 0.02, 0.05, "red", "tb")
        mid = (s0 + s1) / 2
        back.box(mid - 0.02, mid + 0.02, 143.0, top(mid), 0.02, 0.05, "red", "lr")
        back.quad(s0, s1, 140.15, 140.85, 0.02, "glass")
        back.quad(s0 + 0.1, s1 - 0.1, 138.35, 139.8, 0.02, "glass")
        back.box(mid - 0.02, mid + 0.02, 138.35, 139.8, 0.02, 0.05, "red", "lr")
        back.box(s0 + 0.1, s1 - 0.1, 139.05, 139.1, 0.02, 0.05, "red", "tb")
        if i in (1, 2):
            h = s1 - 0.06 if i == 1 else s0 + 0.06
            back.box(h - 0.02, h + 0.02, 138.2, 139.0, 0.02, 0.1, "steel", "lrtb")
    for z, t in ((141.0, 0.1), (142.9, 0.1), (140.0, 0.08)):
        back.box(WC - r, WC + r, z - t / 2, z + t / 2, 0, 0.08, "red", "tb")
    flat = [W(WC - 2.6, -3.0, 137.42), W(WC + 2.6, -3.0, 137.42), W(WC + 2.6, v + dp, 137.42),
            W(WC - 2.6, v + dp, 137.42)]
    m.to(flat, "paver", (0, 0, 1))
    gaps = [(WC - r - 0.85, WC + r + 0.85)]
    base(w, u0 - 0.08, u1 + 0.08, gaps)
    course(w, u0 - 0.1, u1 + 0.1, sorted(
        [(WC - GW - HW, WC - GW + HW), (WC + GW - HW, WC + GW + HW)] + gaps))
    return w


def sign(coll, w):
    """The name over the doors, as on the building (photo December 1, 2026)."""
    from mathutils import Matrix
    for line, z in (("CENTER FOR ENVIRONMENTAL", 142.05), ("AND LIFE SCIENCES", 141.55)):
        cu = bpy.data.curves.new("CELS_sign_tmp", "FONT")
        cu.body, cu.size, cu.align_x, cu.resolution_u = line, 0.46, "CENTER", 3
        o = bpy.data.objects.new("CELS_sign_tmp", cu)
        coll.objects.link(o)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        bpy.data.objects.remove(o)
        bpy.data.curves.remove(cu)
        me.materials.clear()
        me.materials.append(plain(*MATS["gold"]))
        n = bpy.data.objects.new(f"CELS west sign {line.lower()}", me)
        # letters read from the west: their right is south
        x, y, zz = Vector(w.S) * -1, Vector((0, 0, 1)), Vector(w.N)
        mm = Matrix((x, y, zz)).transposed().to_4x4()
        mm.translation = Vector(w.p(WC, z, -1.1 + 0.05))
        me.transform(Matrix.Diagonal((0.62, 1, 1, 1)))
        me.transform(mm)
        coll.objects.link(n)


# ---------------------------------------------------------------- south and north ends
def end(m, sgn):
    """The south end (sgn -1) or the north end (sgn 1): set-back part, then the gabled part."""
    u1 = S1 + OV if sgn < 0 else N1 - OV
    u2 = S2 + OV if sgn < 0 else N2 - OV
    v0, vp = W0 + OV, P1 + OV
    ve = E0 - OV if sgn < 0 else E1 - OV
    w = Wall(m, (u1, 0), (0, 1), (sgn, 0))
    cols = [3.5, 5.7, 9.5, 11.7]
    wall(w, v0, vp, cols, ground=cols[:3] if sgn < 0 else cols)
    for s in (v0 + 0.35, 7.6):
        pipe(w, s)
    r = Wall(m, (0, vp), (1, 0), (0, -1))  # the return
    a, b = sorted((u1, u2))
    r.poly([(a, ZB), (b, ZB), (b, ZT), (a, ZT)], [], "wall")
    p = Wall(m, (u2, 0), (0, 1), (sgn, 0))
    c, h = GS, HS
    # first column with the small attic window
    hole = [window(p, 16.0, WW, 157.75, 158.8, rows=2)]
    wall(p, vp, c - h, [16.0], ground=[16.0], attic=False, extra=hole)
    pipe(p, vp + 0.35)
    g0, g1 = c - h, c + h
    q = p.out(0.6)
    ring = arch_window(q, c, 3.0, ZBASE, 139.95, cols=4, zbars=(139.35, 140.2, 140.9))
    q.poly([(g0, ZB), (g1, ZB), (g1, 142.75), (g0, 142.75)], [ring], "wall")
    for s, ww in ((g0, -1), (g1, 1)):
        m.to([q.p(s, ZB, 0), q.p(s, ZB, -0.6), q.p(s, 142.75, -0.6), q.p(s, 142.75, 0)], "wall",
               Vector(q.S) * ww)
    gable_bay(p, c, h, 0.6, [(c - 1.15, WW, 2), (c + 1.15, WW, 2)], 142.75, hood=False)
    if sgn < 0:
        wall(p, g1, ve, [25.1], ground=[], rows=FL)
        pipe(p, 26.6)
        pipe(p, ve - 0.3, 148.2)
    else:
        cols = [25.1, 29.0, 31.4, 35.2, 37.6]
        wall(p, g1, ve, cols, ground=cols)
        for s in (27.0, 33.3, 39.6):
            pipe(p, s)
    last = 38.0 if sgn < 0 else ve
    for ww, s0, s1 in ((w, v0 - 0.08, vp), (p, vp - 0.08, g0), (q, g0 - 0.08, g1 + 0.08),
                       (p, g1, last)):
        base(ww, s0, s1)
        course(ww, s0, s1)
    a, b = sorted((u1, u2))
    base(r, a, b)
    course(r, a, b)
    if sgn < 0:  # the porch in the corner
        po = Wall(m, (0.75, 0), (0, 1), (-1, 0))
        z1, s0, s1 = 142.0, 10.9, vp
        door = rect((s0 + s1) / 2, 1.9, ZB, 140.8)
        po.poly([(s0, ZB), (s1, ZB), (s1, z1), (s0, z1)], [door], "wall")
        po.reveal(door, 0.9)
        po.quad(door[0][0], door[1][0], ZB, 140.8, -0.9, "louvre")
        po.quad(door[0][0] + 0.15, door[1][0] - 0.15, ZB, 139.75, -0.85, "red")
        si = Wall(m, (0, s0), (1, 0), (0, -1))
        si.poly([(0.75, ZB), (u1, ZB), (u1, z1), (0.75, z1)], [], "wall")
        po.box(s0 - 0.2, s1, z1, z1 + 0.35, -(u1 - 0.75), 0.2, "trim")


# ---------------------------------------------------------------- east: upper walls, wings, terrace
def east(m):
    u0, ua, ub, un = S2 + OV, A1 + OV, A2 - OV, N2 - OV
    v0, v2, v1 = E0 - OV, E2 - OV, E1 - OV
    zr = 147.6  # floor of the green roof
    w = Wall(m, (0, v0), (1, 0), (0, 1))
    cols = [2.3, 4.7, 8.9, 11.3, 15.5, 17.9, 22.1, 24.5, 28.7, 31.1, 35.3]
    wall(w, u0, ua, cols, rows=FL[1:], z0=zr - 0.2)
    for s in (6.8, 13.4, 20.0, 26.6, 33.2):
        pipe(w, s, zr)
    a = Wall(m, (ua, 0), (0, 1), (-1, 0))
    cols = [30.4, 33.4, 39.6, 42.0]
    ring = arch_window(a, 40.9, 3.0, ZBASE, 139.95, cols=4, zbars=(139.35, 140.2, 140.9))
    wall(a, v0, v2, cols, extra=[ring], skip=[(0, 30.4), (0, 33.4)])
    pipe(a, v2 - 0.35)
    pipe(a, 36.6, 148.2)
    e = Wall(m, (0, v2), (1, 0), (0, 1))
    cols = [40.2, 43.0, 45.8]
    rings = [arch_window(e, c, 2.6, ZBASE, 140.1, cols=4, zbars=(139.3, 140.2, 140.9))
             for c in (40.9, 45.1)]
    wall(e, ua, ub, cols, extra=rings)
    pipe(e, ua + 0.35)
    pipe(e, ub - 0.35)
    j = Wall(m, (ub, 0), (0, 1), (1, 0))
    wall(j, v1, v2, [])
    f = Wall(m, (0, v1), (1, 0), (0, 1))
    cols = [49.5, 51.7, 54.6, 56.8]
    wall(f, ub, un, cols, ground=cols)
    pipe(f, 53.15)
    pipe(f, un - 0.35)
    # two-storey wing with the green roof
    vw, ud, zp = 38.0, 17.0, 148.25
    s = Wall(m, (u0, 0), (0, 1), (-1, 0))
    cols = [30.0, 31.9, 34.4, 36.3]
    blind = [arch(c, 2.2, ZBASE + 0.02, 140.4) for c in (30.3, 33.2, 36.1)]
    holes = [window(s, c, 1.1, 144.6, 146.6) for c in cols]
    for q in blind:
        s.reveal(q, 0.1)
        s.poly(q, [], "wall", -0.1)
    s.poly([(v0, ZB), (vw, ZB), (vw, zp), (v0, zp)], holes + blind, "wall")
    s.box(v0, vw + 0.12, zp - 0.4, zp, 0, 0.12, "trim")
    g = Wall(m, (0, vw), (1, 0), (0, 1))
    holes = []
    for c in (21.0, 27.7, 34.4):  # tall glass below, a great arch above
        holes.append(window(g, c, 4.4, 138.0, 141.2, cols=4, rows=3, sill=False, trim=False))
        holes.append(arch_window(g, c, 4.4, 142.9, 144.3, cols=4, zbars=(144.3, 145.4)))
    g.poly([(ud, ZB), (ua, ZB), (ua, zp), (ud, zp)], holes, "wall")
    g.poly([(u0, 143.0), (ud, 143.0), (ud, zp), (u0, zp)], [], "wall")
    g.box(u0, ua, zp - 0.4, zp, 0, 0.12, "trim", "lrtb")
    # roof of the wing: walk, planting, parapet and rail
    def flat(u00, u11, v00, v11, z, mat):
        m.to([W(u00, v00, z), W(u11, v00, z), W(u11, v11, z), W(u00, v11, z)], mat, (0, 0, 1))

    flat(u0, ua, v0, vw, zr, "deck")
    flat(1.6, 16.5, v0 + 2.2, vw - 1.6, zr + 0.12, "sedum")
    flat(19.5, ua - 1.8, v0 + 2.2, vw - 1.6, zr + 0.12, "sedum")
    for wl, q0, q1 in ((g, u0, ua), (s, v0, vw)):
        wl.box(q0, q1, zp, zp + 0.02, -0.3, 0, "wall")
        m.to([wl.p(q0, zr, -0.3), wl.p(q1, zr, -0.3), wl.p(q1, zp, -0.3), wl.p(q0, zp, -0.3)],
               "wall", -Vector(wl.N))
        wl.box(q0, q1, zp + 0.42, zp + 0.48, -0.2, -0.14, "steel", "tb")
        m.to([wl.p(q0, zp + 0.42, -0.2), wl.p(q1, zp + 0.42, -0.2), wl.p(q1, zp + 0.48, -0.2),
                wl.p(q0, zp + 0.48, -0.2)], "steel", -Vector(wl.N))
        n = round((q1 - q0) / 2.4)
        for i in range(n + 1):
            x = q0 + 0.2 + (q1 - q0 - 0.4) * i / n
            wl.box(x - 0.025, x + 0.025, zp, zp + 0.42, -0.2, -0.15, "steel", "lr")
    # one-storey hall at the south-east corner, arched windows on a stone base
    ve, zh = 45.8, 143.7
    s.poly([(vw, ZB), (ve, ZB), (ve, zh), (vw, zh)],
           [arch(c, 2.2, ZBASE + 0.02, 140.4) for c in (39.9, 43.4)], "wall")
    for c in (39.9, 43.4):
        q = arch(c, 2.2, ZBASE + 0.02, 140.4)
        s.reveal(q, 0.1)
        s.poly(q, [], "wall", -0.1)
    h = Wall(m, (0, ve), (1, 0), (0, 1))
    rings = [arch_window(h, c, 2.7, ZBASE, 140.9, cols=4, zbars=(139.5, 140.5, 141.3))
             for c in (2.7, 6.7, 10.7, 14.7)]
    h.poly([(u0, ZB), (ud, ZB), (ud, zh), (u0, zh)], rings, "wall")
    k = Wall(m, (ud, 0), (0, 1), (1, 0))
    rings = [arch_window(k, 41.9, 2.7, ZBASE, 140.9, cols=4, zbars=(139.5, 140.5, 141.3))]
    k.poly([(vw, ZB), (ve, ZB), (ve, zh), (vw, zh)], rings, "wall")
    flat(u0, ud, vw, ve, zh - 0.15, "deck")
    for wl, q0, q1 in ((s, vw, ve + 0.15), (h, u0 - 0.15, ud + 0.15), (k, vw, ve + 0.15)):
        wl.box(q0, q1, zh - 0.4, zh, 0, 0.15, "trim")
        wl.box(q0, q1, zh - 0.02, zh, -0.3, 0, "trim")
        base(wl, q0, q1)
    base(g, ud, ua, [(c - 2.2, c + 2.2) for c in (21.0, 27.7, 34.4)])
    base(a, vw, v2 + 0.08)
    course(a, vw, v2 + 0.1)
    for ww, q0, q1 in ((e, ua - 0.08, ub + 0.08), (j, v1, v2 + 0.08), (f, ub, un + 0.08)):
        base(ww, q0, q1)
        course(ww, q0, q1)


def main(replace=True):
    gone = remove_old() if replace else 0
    coll = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(coll)
    fronts.roof_tile()
    for k in MATS.values():
        plain(*k)
    parts = {}
    for name, fn in (("west front", west), ("south end", lambda m: end(m, -1)),
                     ("north end", lambda m: end(m, 1)), ("east side", east), ("roof", roof),
                     ("eaves", eaves)):
        m = Mesh(f"CELS {name} (plan LiDAR 2017; details UNVERIFIED)")
        r = fn(m)
        if name == "west front":
            sign(coll, r)
        parts[name] = sum(len(f) - 2 for f in m.f)
        m.finish(coll)
    if replace:
        promenade(coll)
    tris = sum(parts.values())
    print(f"F440_CELS removed {gone} objects, built {len(coll.objects)}, {tris} triangles {parts}")
    return coll


main(os.environ.get("CELS_ALONE") != "1")
