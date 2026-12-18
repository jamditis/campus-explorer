import bpy
from mathutils import Vector, bvhtree

t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
print("Terrain loc/rot/scale:", t.location, t.rotation_euler, t.scale)

# Check holes in Terrain_LiDAR_DTM_1m over West Court (45..93, 101..141)
deps = bpy.context.evaluated_depsgraph_get()
ev = t.evaluated_get(deps)
me = ev.to_mesh()
verts = [t.matrix_world @ v.co for v in me.vertices]
polys = [list(p.vertices) for p in me.polygons]
ev.to_mesh_clear()
t_bvh = bvhtree.BVHTree.FromPolygons(verts, polys)

hits = 0; misses = 0; low_z = 0
miss_pts = []
for x in range(45, 94, 2):
    for y in range(101, 142, 2):
        loc, n, idx, dist = t_bvh.ray_cast(Vector((x, y, 250.0)), Vector((0, 0, -1)), 300.0)
        if loc:
            hits += 1
            if loc.z < 130.0:
                low_z += 1
        else:
            misses += 1
            if len(miss_pts) < 15:
                miss_pts.append((x, y))
print(f"=== WEST COURT TERRAIN 2m GRID: hits={hits}, misses={misses}, low_z(<130)={low_z} ===")
print("  sample misses:", miss_pts)

# Check BEFORE WS414_west_court_terrain_smooth: disable WS414 mod temporarily and check z & steep faces!
m414 = t.modifiers.get("WS414_west_court_terrain_smooth")
m414.show_viewport = False
bpy.context.view_layer.update()
deps2 = bpy.context.evaluated_depsgraph_get()
ev2 = t.evaluated_get(deps2)
me2 = ev2.to_mesh()
steep_before = 0; total_wc = 0; zs_before = []
for p in me2.polygons:
    c = t.matrix_world @ p.center
    if 54 <= c.x <= 84 and 110 <= c.y <= 132:
        total_wc += 1
        zs_before.append(c.z)
        n = (t.matrix_world.to_3x3() @ p.normal).normalized()
        if abs(n.z) < 0.7:
            steep_before += 1
ev2.to_mesh_clear()
m414.show_viewport = True
bpy.context.view_layer.update()
deps3 = bpy.context.evaluated_depsgraph_get()
ev3 = t.evaluated_get(deps3)
me3 = ev3.to_mesh()
steep_after = 0; zs_after = []
for p in me3.polygons:
    c = t.matrix_world @ p.center
    if 54 <= c.x <= 84 and 110 <= c.y <= 132:
        zs_after.append(c.z)
        n = (t.matrix_world.to_3x3() @ p.normal).normalized()
        if abs(n.z) < 0.7:
            steep_after += 1
ev3.to_mesh_clear()
print(f"=== INTERIOR WEST COURT (54..84, 110..132): total={total_wc} ===")
print(f"  BEFORE WS414: steep(|nz|<0.7)={steep_before}, z=[{min(zs_before):.2f}, {max(zs_before):.2f}]")
print(f"  AFTER  WS414: steep(|nz|<0.7)={steep_after}, z=[{min(zs_after):.2f}, {max(zs_after):.2f}]")

# Check Footpaths_OSM in the foreground of W camera (x 40..75, y 120..150) — why is there a white bridge over dark green?
# Cast a vertical column of rays at u=0.55 and u=0.75 from v=-0.35 down to v=-0.95 step 0.05
cam_pos = Vector((45.1, 146.5, 139.5))
target = Vector((80.9, 133.4, 143.5))
fwd = (target - cam_pos).normalized()
right = fwd.cross(Vector((0, 0, 1))).normalized()
up = right.cross(fwd).normalized()
hw = 18.0 / 26.0; hh = 10.125 / 26.0
print("")
print("=== VERTICAL SCAN AT u=0.75 IN W CAMERA ===")
for vi in range(-35, -96, -5):
    v = vi / 100.0
    d = (fwd + right * (0.75 * hw) + up * (v * hh)).normalized()
    ok, loc, norm, idx, obj, mat = bpy.context.scene.ray_cast(deps3, cam_pos, d)
    if ok:
        print(f"  v={v:+.2f}: {obj.name} @ ({loc.x:.1f},{loc.y:.1f},{loc.z:.2f}) nz={norm.z:.2f}")

# Check QM_terrain_band_underlay_UNVERIFIED mesh geometry on East Lawn (100..120, 105..135)
q = bpy.data.objects["QM_terrain_band_underlay_UNVERIFIED"]
qme = q.data; qmw = q.matrix_world
# Measure dihedral angles between adjacent faces on East Lawn
import bmesh, math
bm = bmesh.new(); bm.from_mesh(qme)
dihedrals = []
for e in bm.edges:
    if len(e.link_faces) == 2:
        c = qmw @ ((e.verts[0].co + e.verts[1].co) * 0.5)
        if 95 <= c.x <= 125 and 100 <= c.y <= 145:
            ang = math.degrees(e.calc_face_angle(0.0))
            dihedrals.append(ang)
bm.free()
dihedrals.sort(reverse=True)
print("")
print(f"=== QM EAST LAWN DIHEDRAL ANGLES (n={len(dihedrals)}) ===")
print(f"  max={dihedrals[0]:.1f} deg, p95={dihedrals[int(len(dihedrals)*0.05)]:.1f}, p90={dihedrals[int(len(dihedrals)*0.10)]:.1f}, median={dihedrals[len(dihedrals)//2]:.1f}")
print(f"  edges > 15 deg: {sum(1 for a in dihedrals if a > 15)}, > 25 deg: {sum(1 for a in dihedrals if a > 25)}")
