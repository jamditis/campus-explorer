import bpy, math
from mathutils import Vector

deps = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene

# Reconstruct W camera from r414.sh: pos=(45.1,146.5,139.5), target=(80.9,133.4,143.5), lens=26mm
cam_pos = Vector((45.1, 146.5, 139.5))
target = Vector((80.9, 133.4, 143.5))
fwd = (target - cam_pos).normalized()
world_up = Vector((0, 0, 1))
right = fwd.cross(world_up).normalized()
up = right.cross(fwd).normalized()

# Sensor 36mm x 20.25mm (16:9), lens 26mm -> half_w = 18/26, half_h = 10.125/26
hw = 18.0 / 26.0
hh = 10.125 / 26.0

print("=== RAYCASTS FROM W CAMERA INTO LOWER-RIGHT (u=0.2..0.95, v=-0.9..-0.2) ===")
for v in [-0.3, -0.45, -0.6, -0.75]:
    hits = []
    for u in [0.25, 0.45, 0.65, 0.85]:
        d = (fwd + right * (u * hw) + up * (v * hh)).normalized()
        ok, loc, norm, idx, obj, mat = scene.ray_cast(deps, cam_pos, d)
        if ok:
            # Also raycast straight down from loc to see what's underneath
            ok2, loc2, _, _, obj2, _ = scene.ray_cast(deps, loc + Vector((0, 0, -0.05)), Vector((0, 0, -1)))
            under = f"{obj2.name}@z={loc2.z:.2f}(gap={loc.z-loc2.z:.2f})" if ok2 else "NONE"
            hits.append(f"u={u}: {obj.name}@({loc.x:.1f},{loc.y:.1f},{loc.z:.2f}) nz={norm.z:.2f} under={under}")
        else:
            hits.append(f"u={u}: MISS")
    print(f"v={v}:")
    for h in hits:
        print("  " + h)

print("")
print("=== CHECK WS414_west_court_terrain_smooth EFFECT ON Terrain_LiDAR_DTM_1m ===")
t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
ev = t.evaluated_get(deps)
me = ev.to_mesh()
# Sample a few steep polys in x 65..70, y 130..135
shown = 0
for p in me.polygons:
    c = t.matrix_world @ p.center
    if 65 <= c.x <= 70 and 130 <= c.y <= 135:
        n = (t.matrix_world.to_3x3() @ p.normal).normalized()
        if abs(n.z) < 0.7 and shown < 8:
            vs = [t.matrix_world @ me.vertices[vi].co for vi in p.vertices]
            zs = [round(v.z, 2) for v in vs]
            xs = [round(v.x, 2) for v in vs]
            ys = [round(v.y, 2) for v in vs]
            print(f"  poly {p.index}: center=({c.x:.2f},{c.y:.2f},{c.z:.2f}) nz={n.z:.2f} zs={zs}")
            shown += 1
ev.to_mesh_clear()

print("")
print("=== CHECK QM_terrain_band_underlay_UNVERIFIED IN EAST LAWN ===")
q = bpy.data.objects["QM_terrain_band_underlay_UNVERIFIED"]
print("  QM total polys:", len(q.data.polygons), "smooth:", sum(1 for p in q.data.polygons if p.use_smooth))
# Raycast from F camera (113.1,122.0,135.7) -> (90.9,112.3,140), lens=20mm into foreground lawn (v=-0.8..-0.3)
f_pos = Vector((113.1, 122.0, 135.7))
f_tgt = Vector((90.9, 112.3, 140.0))
ff = (f_tgt - f_pos).normalized()
fr = ff.cross(world_up).normalized()
fu = fr.cross(ff).normalized()
fhw = 18.0 / 20.0; fhh = 10.125 / 20.0
for v in [-0.4, -0.6, -0.8]:
    row = []
    for u in [-0.6, 0.0, 0.6]:
        d = (ff + fr * (u * fhw) + fu * (v * fhh)).normalized()
        ok, loc, norm, idx, obj, mat = scene.ray_cast(deps, f_pos, d)
        if ok:
            row.append(f"u={u}:{obj.name}@({loc.x:.1f},{loc.y:.1f},{loc.z:.2f}) nz={norm.z:.2f}")
    print(f"  F cam v={v}: " + " | ".join(row))
