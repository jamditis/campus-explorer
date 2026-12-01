# ws294 probe (read only): around the second deck opening (#257): every hit of a vertical line, x -310..-272 every 2 m,
# y -44..-22 every 2 m, z 118..131 (ground level and the lowest band), by object
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
trees = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    n = o.name
    if not any(k in n for k in ('rhd', 'Red Hawk', 'WS68', 'KY_college', 'LH_college', 'fn_', 'WS74', 'Road', 'road', 'asphalt', 'drive', 'Terrain')): continue
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(v.x for v in ws) < -345 or min(v.x for v in ws) > -305 or max(v.y for v in ws) < -36 or min(v.y for v in ws) > 2: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    trees.append((n[:24], BVHTree.FromBMesh(bm))); bm.free()
for y in (-32, -28, -24, -20, -14, -8, -2):
    row = []
    for x in (-340, -336, -332, -328, -322, -316, -310):
        hits = []
        for n, t in trees:
            z = 131.0
            while True:
                loc, nor, idx, d = t.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), z - 118)
                if loc is None: break
                hits.append((round(loc.z, 2), n[:10]))
                z = loc.z - 0.005
        hits.sort(reverse=True)
        row.append(f"{x}:{'/'.join(f'{h[0]}{h[1][:3]}' for h in hits)}")
    print('P294C', y, ' '.join(row), flush=True)
