import bpy
from mathutils import Vector, bvhtree

deps = bpy.context.evaluated_depsgraph_get()
t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
evt = t.evaluated_get(deps); met = evt.to_mesh()
bvh = bvhtree.BVHTree.FromPolygons([t.matrix_world @ v.co for v in met.vertices], [list(p.vertices) for p in met.polygons])
evt.to_mesh_clear()

fc = bpy.data.objects["Footpath control + expansion joints (3h)"]
mw = fc.matrix_world
floating = []
for p in fc.data.polygons:
    c = mw @ p.center
    if 35 <= c.x <= 95 and 100 <= c.y <= 155:
        loc, n, idx, dist = bvh.ray_cast(Vector((c.x, c.y, 200.0)), Vector((0, 0, -1)), 150.0)
        if loc and c.z - loc.z > 0.35:
            floating.append((c.z - loc.z, c.x, c.y, c.z, loc.z))
floating.sort(reverse=True)
print(f"FLOATING FC POLYS in (35..95, 100..155) gap>0.35m: {len(floating)}")
for f in floating[:12]:
    print(f"  gap={f[0]:+.2f} @ ({f[1]:.1f},{f[2]:.1f}) fc_z={f[3]:.2f} terr_z={f[4]:.2f}")
