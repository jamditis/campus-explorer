# sbx-cesouth S08 (merge208 CHAIN): contact shadows with nothing standing on them go, in the south campus (model y < 60).
# 'Furniture contact darkening (3h)' lays a dark ring of faces on the ground under each bench, bin and planter. Some of that
# furniture has since moved or gone, and its ring stayed: on the lawn east of Sprague Library (-42.4, 28.8) it reads as a
# blue-grey oval beside the planting bed. A ring is kept when a ray from its middle, 2 cm over it, meets anything within
# 2.0 m above; otherwise its faces are deleted. Nothing is added.
import bpy, bmesh
from mathutils import Vector
TAG = 'FSOUTH08'
NAME = 'Furniture contact darkening (3h)'
o = bpy.data.objects.get(NAME)
if o is None: raise SystemExit(TAG + ' missing ' + NAME)
dg = bpy.context.evaluated_depsgraph_get(); scn = bpy.context.scene
mw = o.matrix_world
bm = bmesh.new(); bm.from_mesh(o.data)
seen = set(); rings = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; comp = []; seen.add(f.index)
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    rings.append(comp)
gone = []; kept = 0; skipped = 0
for comp in rings:
    vs = {v for f in comp for v in f.verts}
    c = mw @ (sum((v.co for v in vs), Vector()) / len(vs))
    if c.y >= 60: skipped += 1; continue
    zt = max((mw @ v.co).z for v in vs)
    hit = False
    for dx, dy in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):
        r = scn.ray_cast(dg, Vector((c.x + dx, c.y + dy, zt + 0.02)), Vector((0, 0, 1)), distance=2.0)
        if r[0]: hit = True; break
    if hit: kept += 1
    else: gone.extend(comp)
bmesh.ops.delete(bm, geom=gone, context='FACES')
bm.to_mesh(o.data); bm.free(); o.data.update()
print(TAG, 'rings', len(rings), 'south kept', kept, 'removed', len(rings) - kept - skipped, 'faces', len(gone), 'north untouched', skipped, flush=True)
