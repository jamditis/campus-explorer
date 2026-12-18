import bpy
from mathutils import Vector

deps = bpy.context.evaluated_depsgraph_get()
t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
f = bpy.data.objects["Footpaths_OSM"]
q = bpy.data.objects["QM_terrain_band_underlay_UNVERIFIED"]

# 1. Check West Court interior Terrain steep faces
evt = t.evaluated_get(deps); met = evt.to_mesh()
steep_t = 0; tot_t = 0; zs_t = []
for p in met.polygons:
    c = t.matrix_world @ p.center
    if 54 <= c.x <= 84 and 110 <= c.y <= 132:
        tot_t += 1; zs_t.append(c.z)
        n = (t.matrix_world.to_3x3() @ p.normal).normalized()
        if abs(n.z) < 0.7:
            steep_t += 1
evt.to_mesh_clear()
print(f"VERIFY TERRAIN WC (54..84, 110..132): total={tot_t}, steep(|nz|<0.7)={steep_t}, z=[{min(zs_t):.2f}, {max(zs_t):.2f}]")

# 2. Check West Court Footpaths_OSM steep faces & max dz
evf = f.evaluated_get(deps); mef = evf.to_mesh()
steep_f = 0; max_dz = 0.0; max_pt = None
for p in mef.polygons:
    c = f.matrix_world @ p.center
    if 50 <= c.x <= 85 and 110 <= c.y <= 138:
        n = (f.matrix_world.to_3x3() @ p.normal).normalized()
        if abs(n.z) < 0.7:
            steep_f += 1
            vs = [f.matrix_world @ mef.vertices[vi].co for vi in p.vertices]
            dz = max(v.z for v in vs) - min(v.z for v in vs)
            if dz > max_dz:
                max_dz = dz; max_pt = (round(c.x,1), round(c.y,1), round(c.z,2))
evf.to_mesh_clear()
print(f"VERIFY FOOTPATHS WC: steep(|nz|<0.7)={steep_f}, max_dz={max_dz:.2f} @ {max_pt}")

# 3. Check QM smooth shading
n_sm = sum(1 for p in q.data.polygons if p.use_smooth)
print(f"VERIFY QM: smooth={n_sm}/{len(q.data.polygons)}")
