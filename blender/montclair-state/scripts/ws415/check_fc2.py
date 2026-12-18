import bpy
from mathutils import Vector, bvhtree

deps = bpy.context.evaluated_depsgraph_get()
t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
evt = t.evaluated_get(deps); met = evt.to_mesh()
bvh = bvhtree.BVHTree.FromPolygons([t.matrix_world @ v.co for v in met.vertices], [list(p.vertices) for p in met.polygons])
evt.to_mesh_clear()

fc = bpy.data.objects["Footpath control + expansion joints (3h)"]
mw = fc.matrix_world
flt = []; grd = []
for p in fc.data.polygons:
    c = mw @ p.center
    if 35 <= c.x <= 95 and 100 <= c.y <= 155:
        loc, n, idx, dist = bvh.ray_cast(Vector((c.x, c.y, 200.0)), Vector((0, 0, -1)), 150.0)
        if loc:
            gap = c.z - loc.z
            if gap > 0.35:
                flt.append((p.index, c.x, c.y, c.z, loc.z, gap))
            else:
                grd.append((p.index, c.x, c.y, c.z, loc.z, gap))
print(f"FLT={len(flt)}, GRD={len(grd)}")
if flt:
    print(f"  FLT x=[{min(a[1] for a in flt):.1f},{max(a[1] for a in flt):.1f}] y=[{min(a[2] for a in flt):.1f},{max(a[2] for a in flt):.1f}] z=[{min(a[3] for a in flt):.2f},{max(a[3] for a in flt):.2f}] terr_z=[{min(a[4] for a in flt):.2f},{max(a[4] for a in flt):.2f}]")
if grd:
    print(f"  GRD x=[{min(a[1] for a in grd):.1f},{max(a[1] for a in grd):.1f}] y=[{min(a[2] for a in grd):.1f},{max(a[2] for a in grd):.1f}] z=[{min(a[3] for a in grd):.2f},{max(a[3] for a in grd):.2f}] terr_z=[{min(a[4] for a in grd):.2f},{max(a[4] for a in grd):.2f}]")
