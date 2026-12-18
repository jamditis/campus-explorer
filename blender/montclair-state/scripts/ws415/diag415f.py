import bpy
from mathutils import Vector

t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
f = bpy.data.objects["Footpaths_OSM"]
m414 = t.modifiers.get("WS414_west_court_terrain_smooth")

# Check Footpaths_OSM steep polys BEFORE WS414
m414.show_viewport = False
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
evf = f.evaluated_get(deps)
mef = evf.to_mesh()
steep_f = []
for poly in mef.polygons:
    c = f.matrix_world @ poly.center
    if 50 <= c.x <= 85 and 110 <= c.y <= 138:
        n = (f.matrix_world.to_3x3() @ poly.normal).normalized()
        if abs(n.z) < 0.7:
            vs = [f.matrix_world @ mef.vertices[vi].co for vi in poly.vertices]
            dz = max(v.z for v in vs) - min(v.z for v in vs)
            steep_f.append((dz, c.x, c.y, c.z, n.z))
evf.to_mesh_clear()
steep_f.sort(reverse=True)
print(f"=== FOOTPATHS_OSM STEEP POLYS IN WEST COURT BEFORE WS414: {len(steep_f)} ===")
for s in steep_f[:8]:
    print(f"  dz={s[0]:.2f} @ ({s[1]:.1f},{s[2]:.1f},{s[3]:.2f}) nz={s[4]:.2f}")

# Check Terrain_LiDAR_DTM_1m Z range in West Court BEFORE WS414
evt = t.evaluated_get(deps)
met = evt.to_mesh()
# Check where rays hit vs miss on 1m grid x 45..93, y 101..141
from mathutils import bvhtree
verts = [t.matrix_world @ v.co for v in met.vertices]
polys = [list(p.vertices) for p in met.polygons]
evt.to_mesh_clear()
bvh = bvhtree.BVHTree.FromPolygons(verts, polys)
miss_x = {}; low_pts = []
for x in range(45, 94):
    for y in range(101, 142):
        loc, n, idx, dist = bvh.ray_cast(Vector((x, y, 250.0)), Vector((0, 0, -1)), 300.0)
        if not loc:
            miss_x[x] = miss_x.get(x, 0) + 1
        elif loc.z < 130.0:
            low_pts.append((x, y, round(loc.z, 2)))
print("=== 1m GRID MISSES BEFORE WS414 BY X ===")
print("  miss_x:", sorted(miss_x.items())[:20], "total misses:", sum(miss_x.values()))
print("  low_pts (<130):", len(low_pts), low_pts[:10])

# Also check what the brown stripes on the SE lawn of Memorial/Speech are (around x 90..115, y 75..105)
print("=== OBJECTS WITH BROWN/TERRACE/STEP/BED IN x 85..125, y 70..110 ===")
for obj in bpy.data.objects:
    if obj.type != 'MESH' or obj.hide_viewport or obj.hide_render:
        continue
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]
    if max(xs) < 85 or min(xs) > 125 or max(ys) < 70 or min(ys) > 110:
        continue
    if any(k in obj.name.lower() for k in ['step', 'stair', 'bed', 'garden', 'terrace', 'wall', 'hedge', 'bench', 'planter', 'mulch']):
        print(f"  {obj.name}: x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}]")
