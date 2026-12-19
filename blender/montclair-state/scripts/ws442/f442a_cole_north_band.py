"""Susan A. Cole Hall, east block: the walls closed up to the eave (sbx-cecole, Dec. 19, 2026).

Run after cole_gable_front.py: blender -b <release>.blend --python cole_north_band.py

North face: on the east block's north face the walls mesh "Susan A. Cole Hall walls" stops at
about z 140. In the release the top row of old windows (TZ_Cole_windows_EN_UNVERIFIED, off-white
frames) filled the band above it; cole_gable_front.py deletes those windows and draws new ones
on the wall face, so the band was open and the lawn behind the building showed through under the
eave (ws441 shots cole_joe and cole_nside_e). Every other north face of Cole Hall reaches the
eave (z 142.93); this one is extruded to it.

East side: on the block's east side (x -58..-67, y -88..-129) the walls stop 0.1 to 2.3 m under
the roof in the release already, with nothing in the wall's plane over them. Those open top
edges are extruded up to the roof or eave found right over each end.

All in the walls' own mesh and material, UVs carried on from the wall face under each edge. No
new object, no new material. The west block's west side (x -152..-155, y -100..-109, wall top z
135.4, roof about 3 m over it) is left: it may be an open porch, to be checked against a photo.
"""

import math

import bmesh
import bpy
import numpy as np  # Blender ships numpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "FCOLEN"
WALLS = "Susan A. Cole Hall walls"
EAST_BLOCK = ((-57.59, -87.38), (-84.42, -81.14))  # the face's ends, as in cole_gable_front.NORTH
EAVE = 142.93  # the walls' top on the other north faces (20261219b)
LOW_TOP = (139.3, 140.6)  # the open top edge on the east block lies in this band
EAST_BOX = (
    -68.5,
    -56.0,
    -131.5,
    -85.5,
)  # x0, x1, y0, y1: the block's east side, its north-east corner included
EAST_LOW = 139.0  # open top edges on that side above this, under the roof
ROOF_REACH = 4.0  # a roof or eave this far over an edge, or the edge is left
GAP_MIN = 0.05  # gaps lower than this are left


def fit_uv(f0, f, uv):
    """UVs of the new face `f` carried on from the wall face `f0` under it: the affine map from
    (horizontal position along the face, z) to UV that fits f0's corners, applied to f's corners."""
    n = f0.normal
    h = (-n.y, n.x) if abs(n.z) < 0.99 else (1.0, 0.0)
    rows = [
        ((lp.vert.co.x * h[0] + lp.vert.co.y * h[1]), lp.vert.co.z, lp[uv].uv.copy())
        for lp in f0.loops
    ]
    # least squares for u = a*s + b*z + c (and the same for v)
    A = np.array([[s, z, 1.0] for s, z, _ in rows])
    U = np.array([[q.x, q.y] for _s, _z, q in rows])
    coef, *_ = np.linalg.lstsq(A, U, rcond=None)
    for lp in f.loops:
        s = lp.vert.co.x * h[0] + lp.vert.co.y * h[1]
        u, v = np.array([s, lp.vert.co.z, 1.0]) @ coef
        lp[uv].uv = (float(u), float(v))


def roof_bvh(skip):
    """All visible meshes near Cole Hall's east block but `skip`, in world space,
    for the rays up to the roof."""
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in bpy.data.objects:
        if o.type != "MESH" or o == skip or not o.visible_get():
            continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(c.x for c in bb) < EAST_BOX[0] or min(c.x for c in bb) > EAST_BOX[1]:
            continue
        if (
            max(c.y for c in bb) < EAST_BOX[2]
            or min(c.y for c in bb) > EAST_BOX[3]
            or max(c.z for c in bb) < 139
        ):
            continue
        m = o.evaluated_get(dg).to_mesh()
        m.transform(o.matrix_world)
        bm.from_mesh(m)
        o.evaluated_get(dg).to_mesh_clear()
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def roof_over(tree, co, n):
    """The z of the roof's underside right over a wall-top point: a ray up in the wall's plane,
    or, if that one slips through a seam, the higher of two rays 0.1 m either side of it
    (outside, the eave slopes lower).
    None when nothing is within ROOF_REACH."""
    up = Vector((0, 0, 1))
    lift = Vector((0, 0, 0.02))
    loc, _n, _i, _d = tree.ray_cast(co + lift, up, ROOF_REACH)
    if loc is not None:
        return loc.z
    h = Vector((n.x, n.y, 0.0))
    if h.length < 1e-6:
        return None
    h = h.normalized() * 0.1
    zs = [
        r[0].z
        for r in (tree.ray_cast(co + off + lift, up, ROOF_REACH) for off in (h, -h))
        if r[0] is not None
    ]
    return max(zs) if zs else None


def main():
    ob = bpy.data.objects.get(WALLS)
    if ob is None:
        raise SystemExit(f"{TAG}: no object {WALLS!r}")
    me = ob.data
    if me.users > 1:
        ob.data = me = me.copy()
    mw, inv = ob.matrix_world, ob.matrix_world.inverted()
    a, b = EAST_BLOCK
    L = math.dist(a, b)
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out = (t[1], -t[0])
    tree = roof_bvh(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(mw)

    def on_north(v):
        d = (v.co.x - a[0]) * out[0] + (v.co.y - a[1]) * out[1]
        along = (v.co.x - a[0]) * t[0] + (v.co.y - a[1]) * t[1]
        return -1.2 < d < 0.3 and -1.0 < along < L + 1.0 and LOW_TOP[0] < v.co.z < LOW_TOP[1]

    def top_edge(e):
        """A level open edge with its wall face under it."""
        if not e.is_boundary or abs(e.link_faces[0].normal.z) > 0.3:
            return False
        p, q = e.verts[0].co, e.verts[1].co
        return (
            abs(p.z - q.z) < 0.5 * (p - q).length
            and e.link_faces[0].calc_center_median().z < (p.z + q.z) / 2
        )

    north = [e for e in bm.edges if e.is_boundary and all(on_north(v) for v in e.verts)]
    if not north:
        raise SystemExit(
            f"{TAG}: no open top edge on the east block's north face (already closed?)"
        )
    target = {v: EAVE for e in north for v in e.verts}
    east = []
    for e in bm.edges:
        if e in north or not top_edge(e):
            continue
        mid = (e.verts[0].co + e.verts[1].co) / 2
        if not (
            EAST_BOX[0] < mid.x < EAST_BOX[1]
            and EAST_BOX[2] < mid.y < EAST_BOX[3]
            and EAST_LOW < mid.z < EAVE
        ):
            continue
        tops = {v: target.get(v) or roof_over(tree, v.co, e.link_faces[0].normal) for v in e.verts}
        if any(z is None or z - v.co.z < GAP_MIN for v, z in tops.items()):
            continue  # under no roof, or already closed up to it
        target.update(tops)
        east.append(e)
    edges = north + east
    run_n = sum(e.calc_length() for e in north)
    run_e = sum(e.calc_length() for e in east)
    below = {e: e.link_faces[0] for e in edges}  # the wall face under each open edge
    res = bmesh.ops.extrude_edge_only(bm, edges=edges)
    for v in (g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)):
        src = next(e.other_vert(v) for e in v.link_edges if e.other_vert(v) in target)
        v.co.z = target[src]
    faces = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
    uv = bm.loops.layers.uv.active
    for f in faces:
        e0 = next(e for e in f.edges if e in below)
        f0 = below[e0]
        f.material_index = f0.material_index
        f.smooth = f0.smooth
        f.normal_update()
        if f.normal.dot(f0.normal) < 0:
            f.normal_flip()
        if uv is not None:
            fit_uv(f0, f, uv)
    bm.transform(inv)
    bm.to_mesh(me)
    bm.free()
    me.update()
    print(
        f"{TAG} north face: {len(north)} edges ({run_n:.1f} m) to the eave {EAVE}; "
        f"east side: {len(east)} edges "
        f"({run_e:.1f} m) to the roof over them; +{len(faces)} faces of {WALLS}",
        flush=True,
    )


main()
