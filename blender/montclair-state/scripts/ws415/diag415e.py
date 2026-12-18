import bpy
from mathutils import Vector

# 1. Inspect the Terrain_LiDAR_DTM_1m modifier stack & where WS414_west_court_terrain_smooth sits
t = bpy.data.objects["Terrain_LiDAR_DTM_1m"]
print("=== TERRAIN MODIFIERS (last 6) ===")
for m in t.modifiers[-6:]:
    print(" ", m.name, m.type, "vp=", m.show_viewport, "ren=", m.show_render)

# Check why poly 289993 has 1m z jump: check if ws414_sz is actually varying or if Terrain has a cliff there BEFORE WS414
# Let's inspect vertices of poly 289993 before and after WS414
m414 = t.modifiers.get("WS414_west_court_terrain_smooth")
deps = bpy.context.evaluated_depsgraph_get()
ev = t.evaluated_get(deps)
me = ev.to_mesh()
p = me.polygons[289993]
v_after = [t.matrix_world @ me.vertices[vi].co for vi in p.vertices]
ev.to_mesh_clear()

m414.show_viewport = False
bpy.context.view_layer.update()
deps2 = bpy.context.evaluated_depsgraph_get()
ev2 = t.evaluated_get(deps2)
me2 = ev2.to_mesh()
p2 = me2.polygons[289993]
v_before = [t.matrix_world @ me2.vertices[vi].co for vi in p2.vertices]
ev2.to_mesh_clear()
m414.show_viewport = True

print("=== POLY 289993 BEFORE vs AFTER WS414 ===")
for i, (vb, va) in enumerate(zip(v_before, v_after)):
    print(f"  v{i}: ({vb.x:.2f},{vb.y:.2f}) z_before={vb.z:.3f} -> z_after={va.z:.3f} (dz={va.z-vb.z:+.3f})")

# Check Material Ground_ortho_grass vs Lawn_Varied_Oct_local_fade on West Court vs West Lawn!
print("")
print("=== TERRAIN MATERIAL IN WEST LAWN (x 35..50, y 135..155) vs WEST COURT (x 55..85, y 112..134) ===")
bpy.context.view_layer.update()
deps3 = bpy.context.evaluated_depsgraph_get()
ev3 = t.evaluated_get(deps3)
me3 = ev3.to_mesh()
wl_mats = {}; wc_mats = {}
for poly in me3.polygons:
    c = t.matrix_world @ poly.center
    mname = t.data.materials[poly.material_index].name if poly.material_index < len(t.data.materials) and t.data.materials[poly.material_index] else "None"
    if 35 <= c.x <= 50 and 135 <= c.y <= 155:
        wl_mats[mname] = wl_mats.get(mname, 0) + 1
    elif 55 <= c.x <= 85 and 112 <= c.y <= 134:
        wc_mats[mname] = wc_mats.get(mname, 0) + 1
ev3.to_mesh_clear()
print("  West Lawn mats:", wl_mats)
print("  West Court mats:", wc_mats)

# Also check what sun angle is in the scene (is West Court in shadow of Speech/Memorial?)
for obj in bpy.data.objects:
    if obj.type == 'LIGHT':
        print("  LIGHT:", obj.name, obj.data.type, "rot_deg=", [round(a*57.2958, 1) for a in obj.rotation_euler], "energy=", obj.data.energy)

# Check Footpaths_OSM modifiers and why (63.8, 126.5) has a 0.9m vertical drop
f = bpy.data.objects["Footpaths_OSM"]
print("")
print("=== FOOTPATHS_OSM MODIFIERS ===")
for m in f.modifiers:
    print(" ", m.name, m.type, "vp=", m.show_viewport)

evf = f.evaluated_get(deps3)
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
print(f"=== FOOTPATHS_OSM STEEP POLYS IN WEST COURT: {len(steep_f)} ===")
for s in steep_f[:10]:
    print(f"  dz={s[0]:.2f} @ ({s[1]:.1f},{s[2]:.1f},{s[3]:.2f}) nz={s[4]:.2f}")
