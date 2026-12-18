import bpy
from mathutils import Vector, bvhtree

deps = bpy.context.evaluated_depsgraph_get()

# 1. Check ALL walk/pave/path/plaza objects near (35..95, 105..160)
print("=== ALL WALK/PAVE OBJECTS IN (35..95, 105..160) ===")
for obj in bpy.data.objects:
    if obj.type != 'MESH' or obj.hide_viewport or obj.hide_render:
        continue
    nm = obj.name.lower()
    if not any(k in nm for k in ['walk', 'path', 'pave', 'plaza', 'apron', 'court', 'step', 'slab', 'curb', 'joint', 'concrete']):
        continue
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]
    if max(xs) < 35 or min(xs) > 95 or max(ys) < 105 or min(ys) > 160:
        continue
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    zs = [ (obj.matrix_world @ v.co).z for v in me.vertices if 35 <= (obj.matrix_world @ v.co).x <= 95 and 105 <= (obj.matrix_world @ v.co).y <= 160 ]
    ev.to_mesh_clear()
    if zs:
        print(f"  {obj.name}: n={len(zs)}, z=[{min(zs):.2f}, {max(zs):.2f}], mean={sum(zs)/len(zs):.2f}")

# 2. Sample a dense grid (step 2m) in x 45..85, y 110..150 comparing Footpaths_OSM vs Terrain_LiDAR_DTM_1m
def make_bvh(name):
    obj = bpy.data.objects.get(name)
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [obj.matrix_world @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return obj, bvhtree.BVHTree.FromPolygons(verts, polys)

t_obj, t_bvh = make_bvh("Terrain_LiDAR_DTM_1m")
f_obj, f_bvh = make_bvh("Footpaths_OSM")

def z_at(bvh, x, y):
    loc, n, idx, dist = bvh.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)), 150.0)
    return loc.z if loc else None

print("")
print("=== LARGEST FOOTPATHS_OSM - TERRAIN GAPS (|gap| > 0.30m) in x 40..90, y 105..155 ===")
gaps = []
for y in range(105, 156, 2):
    for x in range(40, 91, 2):
        fz = z_at(f_bvh, x, y)
        tz = z_at(t_bvh, x, y)
        if fz is not None and tz is not None:
            g = fz - tz
            if abs(g) > 0.30:
                gaps.append((g, x, y, fz, tz))
gaps.sort(reverse=True)
print(f"  Total points with |gap|>0.30m: {len(gaps)}")
for g, x, y, fz, tz in gaps[:25]:
    print(f"  ({x},{y}): F={fz:.2f}, T={tz:.2f}, gap={g:+.2f}")

# 3. Check where the steep Terrain_LiDAR_DTM_1m faces (|nz|<0.7) in West Court (x 45..90, y 105..140) are located!
print("")
print("=== STEEP TERRAIN FACES (|nz|<0.7) IN WEST COURT BY (x_bin, y_bin) ===")
ev = t_obj.evaluated_get(deps)
me = ev.to_mesh()
bins = {}
for p in me.polygons:
    c = t_obj.matrix_world @ p.center
    if 45 <= c.x <= 90 and 105 <= c.y <= 140:
        nz = abs((t_obj.matrix_world.to_3x3() @ p.normal).normalized().z)
        if nz < 0.7:
            k = (int(c.x // 5) * 5, int(c.y // 5) * 5)
            bins[k] = bins.get(k, 0) + 1
ev.to_mesh_clear()
for k, cnt in sorted(bins.items(), key=lambda kv: -kv[1])[:20]:
    print(f"  x={k[0]}..{k[0]+5}, y={k[1]}..{k[1]+5}: {cnt} steep polys")
