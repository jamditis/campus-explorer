import bpy
from mathutils import Vector, bvhtree

deps = bpy.context.evaluated_depsgraph_get()

def make_bvh(name):
    obj = bpy.data.objects.get(name)
    if not obj: return None, None
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [obj.matrix_world @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return obj, bvhtree.BVHTree.FromPolygons(verts, polys)

t_obj, t_bvh = make_bvh("Terrain_LiDAR_DTM_1m")
q_obj, q_bvh = make_bvh("QM_terrain_band_underlay_UNVERIFIED")
f_obj, f_bvh = make_bvh("Footpaths_OSM")

def z_at(bvh, x, y):
    if not bvh: return None
    loc, n, idx, dist = bvh.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)), 150.0)
    return (loc.z, n.z) if loc else None

print("=== 1. WEST COURT WALKWAY vs TERRAIN (grid x 45..85 step 4, y 108..146 step 4) ===")
for y in range(108, 147, 4):
    row = []
    for x in range(45, 86, 4):
        fz = z_at(f_bvh, x, y)
        tz = z_at(t_bvh, x, y)
        if fz and tz:
            gap = fz[0] - tz[0]
            if abs(gap) > 0.15:
                row.append(f"({x},{y}):F={fz[0]:.2f},T={tz[0]:.2f},gap={gap:+.2f}")
    if row:
        print("  " + " | ".join(row))

print("")
print("=== 2. WEST COURT TERRAIN MATERIAL & SHADING ===")
if t_obj:
    ev = t_obj.evaluated_get(deps)
    me = ev.to_mesh()
    mat_counts = {}
    smooth_counts = {True: 0, False: 0}
    nz_bins = {"<0.5": 0, "0.5-0.7": 0, "0.7-0.85": 0, "0.85-0.95": 0, ">=0.95": 0}
    for p in me.polygons:
        c = t_obj.matrix_world @ p.center
        if 50 <= c.x <= 88 and 106 <= c.y <= 138:
            m = t_obj.data.materials[p.material_index].name if p.material_index < len(t_obj.data.materials) and t_obj.data.materials[p.material_index] else "None"
            mat_counts[m] = mat_counts.get(m, 0) + 1
            smooth_counts[p.use_smooth] += 1
            nz = abs((t_obj.matrix_world.to_3x3() @ p.normal).normalized().z)
            if nz < 0.5: nz_bins["<0.5"] += 1
            elif nz < 0.7: nz_bins["0.5-0.7"] += 1
            elif nz < 0.85: nz_bins["0.7-0.85"] += 1
            elif nz < 0.95: nz_bins["0.85-0.95"] += 1
            else: nz_bins[">=0.95"] += 1
    ev.to_mesh_clear()
    print("  Terrain mats:", mat_counts, "smooth:", smooth_counts, "nz_bins:", nz_bins)

print("")
print("=== 3. EAST LAWN (x 90..120, y 105..140) — TOP SURFACE (Terrain vs QM_underlay) ===")
top_counts = {"T": 0, "Q": 0, "none": 0}
for y in range(105, 141, 5):
    row = []
    for x in range(90, 121, 5):
        tz = z_at(t_bvh, x, y)
        qz = z_at(q_bvh, x, y)
        if tz and qz:
            top = "Q" if qz[0] >= tz[0] else "T"
            top_counts[top] += 1
            row.append(f"({x},{y}):{top}(Q={qz[0]:.2f},T={tz[0]:.2f})")
        elif tz:
            top_counts["T"] += 1
            row.append(f"({x},{y}):T={tz[0]:.2f}")
        elif qz:
            top_counts["Q"] += 1
            row.append(f"({x},{y}):Q={qz[0]:.2f}")
        else:
            top_counts["none"] += 1
    print("  " + " | ".join(row))
print("  Top counts:", top_counts)

for name, obj in [("QM", q_obj), ("Terrain", t_obj)]:
    if not obj: continue
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    sm = {True: 0, False: 0}
    nz_bins = {"<0.7": 0, "0.7-0.85": 0, "0.85-0.95": 0, ">=0.95": 0}
    z_list = []
    for p in me.polygons:
        c = obj.matrix_world @ p.center
        if 88 <= c.x <= 128 and 100 <= c.y <= 145:
            sm[p.use_smooth] += 1
            nz = abs((obj.matrix_world.to_3x3() @ p.normal).normalized().z)
            if nz < 0.7: nz_bins["<0.7"] += 1
            elif nz < 0.85: nz_bins["0.7-0.85"] += 1
            elif nz < 0.95: nz_bins["0.85-0.95"] += 1
            else: nz_bins[">=0.95"] += 1
            z_list.append(c.z)
    ev.to_mesh_clear()
    print(f"  East Lawn {name}: polys={len(z_list)}, smooth={sm}, nz_bins={nz_bins}")
