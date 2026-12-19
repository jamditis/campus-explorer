"""The Alumni Green plaza in front of the north gable of Susan A. Cole Hall, rebuilt on the
gable's door axis. Run on a copy of the main .blend, headless, and save under a new name:

    blender -b MAIN.blend --python blender/alumni_green_fixes.py -- OUT.blend [--dry-run]

The scripted build runs the same rebuild on the adopted plaza and walks through `apply` (the `fix`
of blender/scripted/green/adopt.json), so it reaches the viewer in sw_ tiles; green/footprint.json
takes the main model's plaza and walk meshes out of its tiles.

The plaza (Joe, Dec. 19, relayed by the LOJ coordinator to sbx-cecole: "the little promenade in
front of Cole Hall is not aligned properly"):
- Centred on the middle door of the gable, its paving square to the wall over the gable's full
  width, then two straight sides running on to a 9 m arc (Esri World Imagery 2025-05-11: the
  ring centre about 7.6 m out and within 2 m of the door axis, the paving's north edge 7 m short
  of the old plaza's; the old ws5 plaza stood 11.7 m out and 4.6 m west of the door).
- Red brick herringbone pavers (collegetour-1846-alumni-green-path.jpg), a 0.6 m brick edge
  course, and a light stone band about 9 m across whose outline swells in four soft, wide
  scallops (usgbc-aerial-day: lobes on the door axis and along the wall; no sharp points, as the
  coordinator ruled at 15:17 UTC on Dec. 19).
- The "ALUMNI GREEN" stone inlay in the edge course on the axis, the steel access hatch west of
  it, and an acorn lamp on the lawn just outside (Joe's photos of 2026-11-20).
- The walks that ran into the old plaza are cut where they still run straight and carried on
  along their own line to the new edge, so no paving of the old plaza is left in the lawn.
Positions of the inlay, hatch and lamp are relations read from photos: UNVERIFIED, about 1.5 m.
"""

import math
import sys

# The gable: middle of its front wall foot and the direction along it (degrees anticlockwise
# from east), from the published tiles (mesh "Cole Hall south Mission gable", 23.7 m wide).
F0 = (-105.2, -62.85)
ANG = -13.5
HALF_W = 11.84
UNDER = 0.3  # the paving runs this far under the wall, so no gap shows at its foot

D = 6.3  # ring centre out from the wall, on the door axis
R = 9.0  # arc radius of the paving
RING = 0.6  # brick edge course
SKIRT = 0.15  # brick face down from the plaza edge, so a lower lawn never shows a gap
ARC_STEP = 1.0  # degrees between points of every arc

# Band: a pale scalloped line, four lobes of radius LOBE_R at LOBE_AT from the centre on the axes of
# the gable (toward the door and along the wall), swelling into each other through soft wide notches
# on the diagonals (joe-aerial-nw: no points). 2 * (LOBE_AT + LOBE_R) = 9.0 m across.
# UNVERIFIED, 0.5 m.
LOBE_AT, LOBE_R, BAND_W = 2.0, 2.5, 0.35
SOFT_K = 4.0  # per metre: a notch stands about ln 2 / SOFT_K = 0.17 m proud of the lobes' crossing

# Inlay: four light stone tiles with black letters, about 3.6 x 0.45 m, on the door axis.
INLAY_LEN, INLAY_DEPTH = 3.6, 0.45
INLAY_TEXT, INLAY_TEXT_H = "ALUMNI GREEN", 0.24

HATCH = (1.25, 0.95)  # metres, long side along the edge
HATCH_R, HATCH_DA = 7.4, 14.0  # 14 degrees west of the inlay (photo 2)
LAMP_R, LAMP_DA = R + 0.8, 20.0  # on the lawn, 20 degrees west of the inlay (photo 2)

# The old ws5 plaza (centre, radius) and the walks that ran into it: OpenStreetMap footways
# (ways 1554282788, 312932826, 312932827, 312932821, 1554282789), each as a point far out and a
# point toward the door. A walk is cut where its line crosses CUT_R from the old centre, past the
# flare where it met the old circle, and carried on to the new edge.
OLD_C, OLD_R = (-107.0, -50.5), 9.5
CUT_R = OLD_R + 2.5
WALK_HALF = 2.0  # half width of the corridor that belongs to one walk at its cut
WALKS = {
    "north_west": ((-141.4, -33.6), (-104.9, -57.8)),
    "north": ((-122.3, -23.2), (-107.9, -49.1)),
    "north_east": ((-66.1, -33.0), (-97.8, -51.6)),
    "west": ((-151.4, -48.4), (-104.2, -59.9)),
    "east": ((-46.0, -52.4), (-102.4, -57.5)),
}
REACH = 0.5  # a carried-on walk ends this far under the plaza edge


def _frame():
    a = math.radians(ANG)
    return (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))


def L(pu, pv):
    """Plaza frame (u along the wall, v out of it, origin at the wall's middle) to model x, y."""
    u, v = _frame()
    return (F0[0] + pu * u[0] + pv * v[0], F0[1] + pu * u[1] + pv * v[1])


def to_uv(x, y):
    u, v = _frame()
    dx, dy = x - F0[0], y - F0[1]
    return (dx * u[0] + dy * u[1], dx * v[0] + dy * v[1])


C = L(0.0, D)


def _arc_uv(r, a0, a1):
    """Points (u, v) on the circle r round the ring centre from angle a0 to a1 (radians)."""
    n = max(1, math.ceil(abs(a1 - a0) / math.radians(ARC_STEP)))
    return [
        (r * math.cos(a0 + (a1 - a0) * i / n), D + r * math.sin(a0 + (a1 - a0) * i / n))
        for i in range(n + 1)
    ]


def tangent_angle():
    """Angle (radians, plaza frame, round the ring centre) where the straight side from the
    east wall corner touches the arc."""
    dx, dy = HALF_W, -UNDER - D
    return math.atan2(dy, dx) + math.acos(R / math.hypot(dx, dy))


def outline_uv(inset=0.0):
    """The plaza edge moved `inset` inward, from the east wall corner round the arc to the west
    wall corner (anticlockwise; the wall closes it). Its sides stay parallel to the outer ones."""
    al = tangent_angle()
    t = (math.cos(al), math.sin(al))
    side = (HALF_W - R * t[0], -UNDER - D - R * t[1])  # from the tangent point to the corner
    k = math.hypot(*side)
    side = (side[0] / k, side[1] / k)
    r = R - inset
    p = (r * t[0], D + r * t[1])
    s = (-UNDER - p[1]) / side[1]
    corner = (p[0] + s * side[0], -UNDER)
    arc = _arc_uv(r, al, math.pi - al)
    return [corner] + arc + [(-corner[0], corner[1])]


def quatrefoil_uv(at, r, soft=SOFT_K):
    """Scalloped outline round the ring centre: four circles r at `at` on the frame axes, sampled
    every degree, joined by soft wide notches (a smooth maximum of the circles' reach, sharpness
    `soft` per metre) instead of sharp points; where one circle alone reaches, it is that circle."""
    out = []
    for deg in range(360):
        th = math.radians(deg)
        d = (math.cos(th), math.sin(th))
        reach = []
        for c in ((at, 0.0), (0.0, at), (-at, 0.0), (0.0, -at)):
            b = d[0] * c[0] + d[1] * c[1]
            disc = b * b - (at * at - r * r)
            if disc >= 0 and b + math.sqrt(disc) > 0:
                reach.append(b + math.sqrt(disc))
        top = max(reach)
        best = top + math.log(sum(math.exp(soft * (x - top)) for x in reach)) / soft
        out.append((best * d[0], D + best * d[1]))
    return out


def band_uv():
    """(outer, inner) outlines of the light stone band: the inner one BAND_W in from the outer,
    along each ray from the centre (the outline is smooth: its width to within a centimetre)."""
    outer = quatrefoil_uv(LOBE_AT, LOBE_R)
    inner = []
    for u, v in outer:
        r = math.hypot(u, v - D)
        inner.append((u * (r - BAND_W) / r, D + (v - D) * (r - BAND_W) / r))
    return outer, inner


def inside_uv(poly, p):
    """Point in polygon (even-odd), polygon closed implicitly."""
    x, y = p
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1], strict=True):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def ray_exit(poly, p, d):
    """Smallest t >= 0 where p + t d crosses the polygon's edge, or None."""
    best = None
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1], strict=True):
        ex, ey = x1 - x0, y1 - y0
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        wx, wy = x0 - p[0], y0 - p[1]
        t = (wx * ey - wy * ex) / den
        s = (wx * d[1] - wy * d[0]) / den
        if t >= 0 and 0 <= s <= 1 and (best is None or t < best):
            best = t
    return best


def walk_cut(name, radius=CUT_R):
    """(cut point x, y; unit direction toward the door) of one walk, where its line crosses
    `radius` from the old centre."""
    (ax, ay), (bx, by) = WALKS[name]
    k = math.hypot(bx - ax, by - ay)
    d = ((bx - ax) / k, (by - ay) / k)
    fx, fy = ax - OLD_C[0], ay - OLD_C[1]
    b = fx * d[0] + fy * d[1]
    c = fx * fx + fy * fy - radius * radius
    t = -b - math.sqrt(b * b - c)  # the first crossing coming in from the far end
    return (ax + t * d[0], ay + t * d[1]), d


def reach(p, d):
    """Distance from model point p along model direction d to REACH under the plaza edge, or
    None when the line misses the plaza."""
    poly = outline_uv()
    u, v = _frame()
    puv = to_uv(*p)
    duv = (d[0] * u[0] + d[1] * u[1], d[0] * v[0] + d[1] * v[1])
    if inside_uv(poly, puv):
        return 0.0
    t = ray_exit(poly, puv, duv)
    return None if t is None else t + REACH


def bend(x, y, r0, th0):
    """Text plane (x along the reading direction, y toward the top of the letters) onto the
    circle r0 round C: x = 0 sits at angle th0 (radians); the reader stands on the plaza facing
    the lawn, so reading runs clockwise, the letters' bottoms toward the door and their tops away
    from C (photo joe-aerial-nw.jpg)."""
    th = th0 - x / r0
    r = r0 + y
    return (C[0] + r * math.cos(th), C[1] + r * math.sin(th))


INLAY_R = R - RING / 2


def arc_strip(r0, depth, th0, length, step):
    """Inner then outer row of points of a strip `depth` wide, centred on circle r0 at angle
    th0 (radians), `length` long along the arc, cut every `step` metres or less."""
    n = max(1, math.ceil(length / step))
    rows = []
    for r in (r0 - depth / 2, r0 + depth / 2):
        for i in range(n + 1):
            th = th0 + length / (2 * r0) - (length / r0) * i / n
            rows.append((C[0] + r * math.cos(th), C[1] + r * math.sin(th)))
    return rows


def polar(r, deg):
    """Point at radius r from C, at model angle deg (anticlockwise from east)."""
    a = math.radians(deg)
    return (C[0] + r * math.cos(a), C[1] + r * math.sin(a))


def places():
    """name -> (x, y, heading in degrees): inlay centre, hatch centre, lamp foot."""
    ax = ANG + 90  # the door axis, out of the wall
    ix, iy = polar(INLAY_R, ax)
    hx, hy = polar(HATCH_R, ax + HATCH_DA)
    lx, ly = polar(LAMP_R, ax + LAMP_DA)
    return {
        "inlay": (ix, iy, ax - 90),
        "hatch": (hx, hy, ax + HATCH_DA - 90),
        "lamp": (lx, ly, 0.0),
    }


def fit_plane(samples):
    """Least-squares plane z = a + b x + c y through (x, y, z) samples: (a, b, c)."""
    n = len(samples)
    mx = sum(s[0] for s in samples) / n
    my = sum(s[1] for s in samples) / n
    mz = sum(s[2] for s in samples) / n
    sxx = sum((s[0] - mx) ** 2 for s in samples)
    syy = sum((s[1] - my) ** 2 for s in samples)
    sxy = sum((s[0] - mx) * (s[1] - my) for s in samples)
    sxz = sum((s[0] - mx) * (s[2] - mz) for s in samples)
    syz = sum((s[1] - my) * (s[2] - mz) for s in samples)
    det = sxx * syy - sxy * sxy
    b = (sxz * syy - syz * sxy) / det
    c = (syz * sxx - sxz * sxy) / det
    return (mz - b * mx - c * my, b, c)


# ---------------------------------------------------------------- Blender part

PLAZA = "WS5_Cole_plaza_circle_quatrefoil_20261109"
WALKS_OB = "WS3_Cole_plaza_paving_20261109"
LAMP_SRC = "Lamp_acorn_017"
COLL = "GRN_alumni_green_20261120"
PAVERS = "GRN_Plaza_pavers_herringbone_red_JOEphoto_20261120"
LIFT = 0.02  # inlay and hatch stand this much proud of the plaza top
EVIDENCE = (
    "Joe's photos 1000102881..83 (2026-11-20); Esri World Imagery 2025-05-11; "
    "usgbc-aerial-day; the gable wall in the published tiles"
)


def _material(bpy, name, rgb, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m


def _sampler(obs):
    """z of the highest of `obs` under (x, y), or None: vertical rays on their meshes."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    trees = []
    for ob in obs:
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        trees.append(BVHTree.FromPolygons(vs, [list(p.vertices) for p in ob.data.polygons]))

    def z(x, y):
        hits = [t.ray_cast(Vector((x, y, 400.0)), Vector((0, 0, -1)))[0] for t in trees]
        hits = [h.z for h in hits if h is not None]
        return max(hits) if hits else None

    return z


CLEAR = 0.03  # the plaza top stands at least this far over any soft ground under it
SOFT = ("terrain", "lawn", "ground")


def plaza_plane(plaza, walks):
    """The plaza top: a plane fitted to the old plaza and walks under the new outline, lifted so
    it stands CLEAR over every soft ground mesh of the file under it. Returns z(x, y)."""
    import bpy

    old = _sampler([plaza] + ([walks] if walks is not None else []))
    soft = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o not in (plaza, walks) and not o.hide_render
        and any(k in o.name.lower() for k in SOFT)
    ]
    under = _sampler(soft) if soft else None
    poly = outline_uv()
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    samples = []
    for i in range(41):
        for j in range(41):
            pu = min(us) + (max(us) - min(us)) * i / 40
            pv = min(vs) + (max(vs) - min(vs)) * j / 40
            if inside_uv(poly, (pu, pv)):
                x, y = L(pu, pv)
                z = old(x, y)
                if z is not None:
                    samples.append((x, y, z))
    a, b, c = fit_plane(samples)
    lift = 0.0
    if under is not None:
        for x, y, _ in samples:
            g = under(x, y)
            if g is not None:
                lift = max(lift, g + CLEAR - (a + b * x + c * y))
    print(f"plaza plane from {len(samples)} samples, slope {b:.4f} {c:.4f}, "
          f"lifted {lift:.3f} m over {len(soft)} soft ground meshes")
    return lambda x, y: a + b * x + c * y + lift


def build_plaza(bm, z):
    """Fill bmesh `bm` with the plaza: pavers (0), brick edge course and skirt (1), band (2)."""
    from mathutils.geometry import tessellate_polygon

    def fill(rings, mat):
        rings = [[L(*p) for p in r] for r in rings]
        flat = [[(x, y, 0.0) for x, y in r] for r in rings]
        pts = [p for r in flat for p in r]
        vs = [bm.verts.new((x, y, z(x, y))) for x, y, _ in pts]
        for tri in tessellate_polygon(flat):
            try:
                bm.faces.new([vs[i] for i in tri]).material_index = mat
            except ValueError:
                continue

    outer, inner = outline_uv(), outline_uv(RING)
    b_out, b_in = band_uv()
    fill([outer + inner[::-1]], 1)
    fill([inner, b_out], 0)
    fill([b_out, b_in], 2)
    fill([b_in], 0)
    # skirt under the edge (not along the wall)
    top = [bm.verts.new((x, y, z(x, y))) for x, y in (L(*p) for p in outer)]
    low = [bm.verts.new((v.co.x, v.co.y, v.co.z - SKIRT)) for v in top]
    for i in range(len(top) - 1):
        bm.faces.new([top[i + 1], top[i], low[i], low[i + 1]]).material_index = 1


def rebuild_plaza(bpy, plaza, z):
    """Replace the plaza's geometry with the new one; slots stay (pavers, brick, band)."""
    import bmesh

    plaza.material_slots[0].material = _material(bpy, PAVERS, (0.38, 0.10, 0.06))  # red brick
    bm = bmesh.new()
    build_plaza(bm, z)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    inv = plaza.matrix_world.inverted()
    for v in bm.verts:
        v.co = inv @ v.co
    bm.to_mesh(plaza.data)
    bm.free()
    plaza.data.update()
    print(f"plaza: {len(plaza.data.polygons)} faces, centre {C[0]:.2f} {C[1]:.2f}, R {R}")


def carry_walks(walks, z):
    """Cut each walk of WALKS where it still runs straight, drop what lay between there and the old
    plaza, and carry the cut edge on along the walk's line to just under the new edge. Walk
    vertices left under the plaza go just below its top. Returns the number of faces added."""
    import bmesh
    from mathutils import Vector

    mw = walks.matrix_world
    inv = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(walks.data)
    bm.transform(mw)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-3)
    poly = outline_uv()
    new = set()
    for name in WALKS:
        ends = []
        for extra in (0.0, 1.0, 2.0, 3.0):  # cut further out when the walk ends before the cut
            (cx, cy), d = walk_cut(name, CUT_R + extra)
            side = (-d[1], d[0])
            span = (reach((cx, cy), d) or 0.0) + 1.0  # the corridor ends under the plaza

            def coords(p, cx=cx, cy=cy, d=d, side=side):
                dx, dy = p[0] - cx, p[1] - cy
                return (dx * d[0] + dy * d[1], dx * side[0] + dy * side[1])

            def mine(p, coords=coords, span=span, pad=1.5):
                s, t = coords(p)
                return abs(t) < WALK_HALF + pad and -3.0 < s < span

            near = [f for f in bm.faces if f not in new and mine(f.calc_center_median())]
            if not near:
                continue
            geom = near + list({e for f in near for e in f.edges})
            geom += list({v for f in near for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(cx, cy, 0), plane_no=(d[0], d[1], 0))
            drop = [
                f for f in bm.faces
                if f not in new and mine(c := f.calc_center_median(), pad=1.0) and coords(c)[0] > 0
            ]
            bmesh.ops.delete(bm, geom=drop, context="FACES")
            ends = [
                e for e in bm.edges
                if e.is_boundary and all(
                    abs(coords(v.co)[0]) < 2e-3 and abs(coords(v.co)[1]) < WALK_HALF + 1.0
                    for v in e.verts
                )
            ]
            if ends:
                break
        if not ends:
            print(f"walk {name}: no cut edge (it does not reach the old plaza)")
            continue
        far = {}
        cut_verts = {v for e in ends for v in e.verts}
        rise = grade = 0.0
        top = {}  # the walk's top at each point of the cut, so its slab keeps its thickness
        for v in cut_verts:
            k = (round(v.co.x, 3), round(v.co.y, 3))
            top[k] = max(top.get(k, v.co.z), v.co.z)
        for v in cut_verts:
            t = reach((v.co.x, v.co.y), d)
            if t is None:
                raise ValueError(f"walk {name}: its line misses the new plaza")
            x, y = v.co.x + t * d[0], v.co.y + t * d[1]
            k = (round(v.co.x, 3), round(v.co.y, 3))
            zf = far_z(top[k], v.co.z, z(x, y))
            far[v] = bm.verts.new(Vector((x, y, zf))) if t > 0 else v
            if t > 0:
                rise = max(rise, abs(zf - v.co.z))
                grade = max(grade, abs(zf - v.co.z) / t)
        for e in ends:
            a, b = e.verts
            quad = [a, b, far[b], far[a]]
            quad = [q for i, q in enumerate(quad) if q not in quad[:i]]
            if len(quad) >= 3:
                f = bm.faces.new(quad)
                f.material_index = e.link_faces[0].material_index if e.link_faces else 0
                new.add(f)
        print(f"walk {name}: cut {extra:.0f} m past the cut circle, {len(ends)} edges carried on, "
              f"graded {rise:.2f} m to the plaza (steepest {grade * 100:.0f} %)")
    # what is left of the old plaza's walks: under the new plaza or in the old plaza's lawn
    gone = []
    for f in bm.faces:
        if f in new:
            continue
        p = f.calc_center_median()
        if inside_uv(poly, to_uv(p.x, p.y)) or math.hypot(p.x - OLD_C[0], p.y - OLD_C[1]) < CUT_R:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for v in bm.verts:
        if inside_uv(poly, to_uv(v.co.x, v.co.y)):
            v.co.z = min(v.co.z, z(v.co.x, v.co.y) - 0.02)
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    bm.transform(inv)
    bm.to_mesh(walks.data)
    bm.free()
    walks.data.update()
    print(f"walks: {len(gone)} leftover faces dropped, {len(new)} faces added")
    return len(new)


WALK_UNDER = 0.02  # a carried-on walk ends this far under the plaza's top, at its edge


def far_z(top_at_cut, z_at_cut, plaza_z):
    """Height at the plaza edge of a walk point carried on from the cut: the walk's top meets the
    plaza WALK_UNDER under its top (graded up or down to it, whatever the old walk's height), and
    a point under the top keeps its depth under it, so the slab keeps its thickness."""
    return plaza_z - WALK_UNDER - (top_at_cut - z_at_cut)


def _mesh_object(bpy, coll, name, verts, faces, mats):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob["evidence"] = EVIDENCE
    coll.objects.link(ob)
    return ob


def add_inlay(bpy, coll, z):
    """The stone tiles and the bent letters. Returns the two new objects."""
    th0 = math.radians(ANG + 90)
    pts = arc_strip(INLAY_R, INLAY_DEPTH, th0, INLAY_LEN, 0.1)
    n = len(pts) // 2
    verts = [(x, y, z(x, y) + LIFT) for x, y in pts]
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    stone = _material(bpy, "GRN_inlay_limestone_light", (0.78, 0.76, 0.70), 0.7)
    tiles = _mesh_object(
        bpy, coll, "GRN_AlumniGreen_inlay_tiles_UNVERIFIED", verts, faces, [stone]
    )
    cu = bpy.data.curves.new("GRN_inlay_text", "FONT")
    cu.body = INLAY_TEXT
    cu.size = INLAY_TEXT_H / 0.72  # cap height of Bfont is about 0.72 of its size
    cu.space_character = 1.6
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    tob = bpy.data.objects.new("GRN_inlay_text_tmp", cu)
    coll.objects.link(tob)
    dg = bpy.context.evaluated_depsgraph_get()
    tm = bpy.data.meshes.new_from_object(tob.evaluated_get(dg))
    bpy.data.objects.remove(tob)
    bpy.data.curves.remove(cu)
    xs = [v.co.x for v in tm.vertices]
    scale = min(1.0, (INLAY_LEN - 0.3) / (max(xs) - min(xs)))
    for v in tm.vertices:
        x, y = bend(v.co.x * scale, v.co.y, INLAY_R, th0)
        v.co = (x, y, z(x, y) + LIFT + 0.004)
    # no UNVERIFIED in this name: the LOJ coordinator ruled it dropped (Dec. 19, 14:38 UTC); the
    # panel's position stays UNVERIFIED (docstring)
    tm.name = "GRN_AlumniGreen_inlay_letters"
    tm.materials.append(_material(bpy, "GRN_inlay_letters_black", (0.03, 0.03, 0.03), 0.6))
    ob = bpy.data.objects.new(tm.name, tm)
    ob["evidence"] = EVIDENCE
    coll.objects.link(ob)
    return [tiles, ob]


def add_hatch(bpy, coll, z):
    """The steel access hatch: a frame and a darker plate. Returns the new object."""
    x, y, hd = places()["hatch"]
    a = math.radians(hd)
    ca, sa = math.cos(a), math.sin(a)
    verts, faces = [], []
    sizes = ((HATCH[0], HATCH[1], LIFT), (HATCH[0] - 0.08, HATCH[1] - 0.08, LIFT + 0.004))
    for k, (w, d, dz) in enumerate(sizes):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = sx * w / 2, sy * d / 2
            wx, wy = x + px * ca - py * sa, y + px * sa + py * ca
            verts.append((wx, wy, z(wx, wy) + dz))
        faces.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
    frame = _material(bpy, "GRN_hatch_frame_steel", (0.42, 0.42, 0.40), 0.5, 0.8)
    plate = _material(bpy, "GRN_hatch_plate_steel_dark", (0.10, 0.10, 0.10), 0.55, 0.8)
    ob = _mesh_object(bpy, coll, "GRN_access_hatch_UNVERIFIED", verts, faces, [frame, plate])
    ob.data.polygons[1].material_index = 1
    return ob


def place_lamp(lamp, z):
    """Stand `lamp` (an acorn lamp object) on the lawn just outside the plaza's north edge."""
    x, y, _ = places()["lamp"]
    lamp.location = (x, y, z(x, y) - 0.02)
    lamp["evidence"] = EVIDENCE


def fix(bpy, plaza, walks, lamp, coll):
    """Every change, on the plaza, the walks and an acorn lamp: both ways of running this file
    come here. Returns the new objects (linked into `coll`)."""
    for ob in (plaza, walks):
        if ob is not None and ob.data.users > 1:
            ob.data = ob.data.copy()
    z = plaza_plane(plaza, walks)
    if walks is not None:
        carry_walks(walks, z)
    rebuild_plaza(bpy, plaza, z)
    new = add_inlay(bpy, coll, z)
    new.append(add_hatch(bpy, coll, z))
    if lamp is not None:
        place_lamp(lamp, z)
    return new


def apply(objects, collection):
    """Hook for the scripted build (blender/scripted/green/adopt.json, group `fix`): `objects`
    maps source names to the adopted objects, changed in place; the adopted copy of the acorn
    lamp is moved to the plaza's north edge (the main tiles keep their own)."""
    import bpy

    missing = [n for n in (PLAZA, WALKS_OB, LAMP_SRC) if n not in objects]
    if missing:
        raise ValueError(f"alumni_green_fixes: not adopted: {missing}")
    lamp = objects[LAMP_SRC]
    lamp.name = "SW_adopt_GRN_Lamp_acorn_fluted_N_UNVERIFIED"
    return fix(bpy, objects[PLAZA], objects[WALKS_OB], lamp, collection)


def main():
    """Box script on a copy of the main .blend: the lamp is a new copy of Lamp_acorn_017."""
    import bpy

    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    dry = "--dry-run" in args
    plaza = bpy.data.objects.get(PLAZA)
    if plaza is None:
        sys.exit(f"{PLAZA} not in this file")
    for k, v in places().items():
        print(f"{k}: x {v[0]:.2f} y {v[1]:.2f} heading {v[2]:.1f}")
    for name in WALKS:
        (x, y), d = walk_cut(name)
        print(f"walk {name}: cut at {x:.2f} {y:.2f}, carried {reach((x, y), d)} m")
    if dry:
        print("dry run: nothing changed")
        return
    coll = bpy.data.collections.get(COLL) or bpy.data.collections.new(COLL)
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    src = bpy.data.objects.get(LAMP_SRC)
    lamp = None
    if src is None:
        print("missing", LAMP_SRC, ": no lamp added")
    else:
        lamp = src.copy()  # shares the mesh, like the other acorn lamps
        lamp.name = "GRN_Lamp_acorn_fluted_N_UNVERIFIED"
        coll.objects.link(lamp)
    fix(bpy, plaza, bpy.data.objects.get(WALKS_OB), lamp, coll)
    out = [a for a in args if not a.startswith("--")]
    if out:
        bpy.ops.wm.save_as_mainfile(filepath=out[0], compress=True)
        print("saved", out[0])


if __name__ == "__main__":
    main()
