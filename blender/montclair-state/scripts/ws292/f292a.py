# ws292 f292a (merge208 CHAIN, base meshes): Calcia Hall's parapet (#246), and the main-file side of #242 and #243.
# - Calcia: the 1972 archive slide (digitalcommons.montclair.edu/digitizedslides/1397) shows the brick running up past the
#   slot windows to a flat top: the walls are a parapet. The model stops the brick at 147.37..147.42 under the roof (147.37)
#   and floats Calcia_coping_parapet at 148.12..148.44 over it, with sky between (Joe's shot 8). The brick rises here from
#   every top edge of the outer wall faces ('Calcia Hall walls', 'PT_Calcia_wall_top_infill_UNVERIFIED') to ZC, just under
#   the coping, faced both ways, in the wall's own brick material, on the 'facade' UV layer carried on from the wall's
#   face (its courses continue). Parapet height from the LiDAR coping: UNVERIFIED.
# - The campus-wide Roof_coping doubles Calcia's coping at 148.12..148.20: its faces within 0.6 m of Calcia_coping_parapet
#   and under 148.5 go (blender/scripted/calciacoping takes the same faces out of the published context.glb).
# - #242: the wear decal QY_walk_junction_wear_decals_UNVERIFIED goes (its Alpha is a noise mask; the export drew it opaque).
# - #243: the tulip poplar instance whose crown runs through the Cafe Diem pavilion and Sprague's east wall goes
#   (origin (-53.71, 69.81, 144.89); blender/scripted/treecut takes it out of the published t_-1_0).
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = 'F292A'; OB = bpy.data.objects
ZTOP, ZC = 147.2, 148.13

# --- Calcia parapet
FACADE = 'facade'  # the UV layer Calcia's brick materials sample (the top infill continues it too)
def uv_rate(n, pos, uvs):
    # a wall face's UV change per metre of height: u and v fitted as linear functions of the horizontal position along
    # the face and of height over all its corners (least squares), so a face's horizontal span does not leak into it
    h = Vector((-n.y, n.x, 0.0))
    if h.length < 1e-6: return None
    h.normalize()
    rows = [(pos[vi].dot(h), pos[vi].z) for vi in uvs]
    if max(r[1] for r in rows) - min(r[1] for r in rows) < 0.05: return None
    A = np.array([[sh, z, 1.0] for sh, z in rows]); out = []
    for k in (0, 1):
        sol, _, rank, _ = np.linalg.lstsq(A, np.array([uvs[vi][k] for vi in uvs]), rcond=None)
        if rank < 3: return None
        out.append(sol[1])
    return Vector(out)
def tops(o):
    # each top edge with its face's 'facade' UVs at both ends and their rate per metre of height, so the parapet's
    # courses carry on from the wall's
    mw = o.matrix_world; me = o.data; out = []
    uvl = me.uv_layers.get(FACADE) or me.uv_layers.active
    cnt = {}
    for p in me.polygons:
        for k in p.edge_keys: cnt[k] = cnt.get(k, 0) + 1
    for p in me.polygons:
        n = (mw.to_3x3() @ p.normal).normalized()
        if abs(n.z) > 0.3: continue
        lu = {me.loops[li].vertex_index: uvl.data[li].uv.copy() for li in p.loop_indices}
        rate = uv_rate(n, {vi: mw @ me.vertices[vi].co for vi in lu}, lu)
        for k in p.edge_keys:
            a, b = (mw @ me.vertices[k[0]].co, mw @ me.vertices[k[1]].co)
            if cnt[k] == 1 and ZTOP <= a.z < ZC - 0.05 and ZTOP <= b.z < ZC - 0.05 and abs(a.z - b.z) < 0.02 and (a - b).length > 0.01:
                out.append((a.copy(), b.copy(), p.material_index, n, o, (lu[k[0]], lu[k[1]], rate)))
    print(TAG, o.name, 'uv layer', uvl.name, flush=True)
    return out
walls, infill = OB['Calcia Hall walls'], OB['PT_Calcia_wall_top_infill_UNVERIFIED']
ti, tw = tops(infill), tops(walls)
def near_seg(p, segs, d=0.05):
    for a, b, *_ in segs:
        ab = b - a; ab.z = 0; L = ab.length
        if L < 1e-6: continue
        ap = p - a; ap.z = 0; t = max(0, min(1, ap.dot(ab) / (L * L)))
        q = a + (b - a) * t
        if ((p.x - q.x) ** 2 + (p.y - q.y) ** 2) ** 0.5 < d: return True
    return False
segs = ti + [s for s in tw if not near_seg((s[0] + s[1]) / 2, ti)]
mats = []
bm = bmesh.new(); uv = bm.loops.layers.uv.new(FACADE)
length = 0.0; norate = 0
for a, b, mi, n, o, (ua, ub, rate) in segs:
    m = o.material_slots[mi].material
    if m not in mats: mats.append(m)
    k = mats.index(m)
    a2, b2 = Vector((a.x, a.y, ZC)), Vector((b.x, b.y, ZC))
    L = (b - a).length
    for quad, ccw in (((a, b, b2, a2), True), ((b, a, a2, b2), False)):
        vs = [bm.verts.new(v) for v in quad]
        f = bm.faces.new(vs); f.material_index = k
        f.normal_update()
        if (f.normal.x * n.x + f.normal.y * n.y > 0) != ccw: f.normal_flip()
        if rate is None:
            norate += 1
            r = Vector((0.0, 0.5))  # a face too short to read its rate: 0.5 per metre of height
        else:
            r = rate
        top_a, top_b = ua + r * (ZC - a.z), ub + r * (ZC - b.z)
        # by vertex, not loop order: normal_flip above reverses the loops
        at = dict(zip(vs, (ua, ub, top_b, top_a) if ccw else (ub, ua, top_a, top_b)))
        for loop in f.loops:
            loop[uv].uv = at[loop.vert]
    length += L
me = bpy.data.meshes.new('WS292_Calcia_parapet_brick_UNVERIFIED')
bm.to_mesh(me); bm.free()
for m in mats: me.materials.append(m)
po = OB.new('WS292_Calcia_parapet_brick_UNVERIFIED', me)
for c in walls.users_collection: c.objects.link(po)
rates = sorted(abs(x[5][2].y) for x in segs if x[5][2] is not None)
print(TAG, 'v rate per m: median %.3f max %.3f; |u rate| max %.3f' % (rates[len(rates) // 2], rates[-1],
      max(abs(x[5][2].x) for x in segs if x[5][2] is not None)), flush=True)
print(TAG, 'parapet: infill edges', len(ti), 'wall edges', len(tw), 'kept', len(segs), 'length %.1f m' % length, 'no rate', norate,
      'faces', len(me.polygons), 'materials', [m.name for m in mats], flush=True)
zb = sorted(round(min(s[0].z, s[1].z), 2) for s in segs)
print(TAG, 'parapet bottoms', zb[:3], zb[len(zb) // 2], zb[-3:], flush=True)

# --- Roof_coping faces doubling Calcia's coping
cop = OB['Calcia_coping_parapet']
cbm = bmesh.new(); cbm.from_mesh(cop.data); cbm.transform(cop.matrix_world); tree = BVHTree.FromBMesh(cbm)
rc = OB['Roof_coping']; rbm = bmesh.new(); rbm.from_mesh(rc.data); mw = rc.matrix_world
gone = [f for f in rbm.faces if (lambda c: c.z < 148.5 and (tree.find_nearest(c)[3] or 9) < 0.6)(mw @ f.calc_center_median())]
zs = sorted({round((mw @ v.co).z, 2) for f in gone for v in f.verts})
bmesh.ops.delete(rbm, geom=gone, context='FACES'); rbm.to_mesh(rc.data); rbm.free(); cbm.free()
print(TAG, 'Roof_coping faces gone', len(gone), 'z', zs, flush=True)

# --- #242 decal, #243 tree
d = OB.get('QY_walk_junction_wear_decals_UNVERIFIED')
print(TAG, 'decal', bool(d), d and len(d.data.polygons), flush=True)
if d: bpy.data.objects.remove(d, do_unlink=True)
P0 = Vector((-53.71, 69.81))
def centre(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((sum(v.x for v in ws) / 8, sum(v.y for v in ws) / 8)), max(v.z for v in ws)
near = [(o, *centre(o)) for o in OB if o.type == 'MESH' and o.name.startswith('T_')]
near = [(o, c, top) for o, c, top in near if (c - P0).length < 2.0]
print(TAG, 'trees near', [(o.name, o.data.name, tuple(round(v, 2) for v in c), round(top, 2)) for o, c, top in near], flush=True)
t = [o for o, c, top in near if 'Tulip' in o.name + o.data.name]
if len(t) != 1: raise SystemExit('F292A expected one tree')
bpy.data.objects.remove(t[0], do_unlink=True)
