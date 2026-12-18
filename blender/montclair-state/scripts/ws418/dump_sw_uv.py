import bpy
from mathutils import Vector

O = Vector((5.04, 191.07, 0.0))
U = Vector((0.9188, -0.3947, 0.0)).normalized()
V = Vector((0.3947,  0.9188, 0.0)).normalized()
def uvz(p):
    d = Vector((p.x, p.y, 0.0)) - O
    return (d.dot(U), d.dot(V), p.z)

# 1. Print ALL top vertices of CCIS walls (z > 153) ordered around perimeter
ob_w = bpy.data.objects["Center for Computing and Information Science walls"]
mw = ob_w.matrix_world
print("=== CCIS WALLS TOP EDGES (z > 152, ALL) ===")
top_v = {v.index: uvz(mw @ v.co) for v in ob_w.data.vertices if (mw @ v.co).z > 152}
edges = []
for e in ob_w.data.edges:
    if e.vertices[0] in top_v and e.vertices[1] in top_v:
        a = top_v[e.vertices[0]]; b = top_v[e.vertices[1]]
        if abs(a[2] - b[2]) < 1.0 and ((a[0]-b[0])**2 + (a[1]-b[1])**2)**0.5 > 0.3:
            edges.append((a, b))
# Summarize by grouping collinear/nearby segments
for a, b in sorted(edges, key=lambda x: (round(x[0][0],1), round(x[0][1],1))):
    print(f"  ({a[0]:6.2f},{a[1]:6.2f},{a[2]:6.2f}) -> ({b[0]:6.2f},{b[1]:6.2f},{b[2]:6.2f})")

# 2. Check UV bounds of key CCIS objects
for name in [
    "WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED",
    "WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED",
    "WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED",
    "WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED",
    "WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED",
    "WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED",
    "WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED",
    "WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED",
    "WS359_CCIS_E_bay_tall_group_raised_eave_arch_PH09_UNVERIFIED",
    "WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED",
    "WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED",
    "WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED",
]:
    o = bpy.data.objects.get(name)
    if not o: continue
    m = o.matrix_world
    pts = [uvz(m @ v.co) for v in o.data.vertices]
    print(f"UV {name}: u=[{min(p[0] for p in pts):.2f},{max(p[0] for p in pts):.2f}] v=[{min(p[1] for p in pts):.2f},{max(p[1] for p in pts):.2f}] z=[{min(p[2] for p in pts):.2f},{max(p[2] for p in pts):.2f}]")

# 3. Check CCIS roof (LiDAR) eave fascia outer UV coordinates on W (u < 0) and S (v < 15)
ob_r = bpy.data.objects["Center for Computing and Information Science roof (LiDAR)"]
mwr = ob_r.matrix_world
print("\n=== CCIS ROOF (LiDAR) MAT-2 FASCIA POLYS ON S (v<15, z>152) and W (u<0, z>152) ===")
s_fas = []
w_fas = []
for p in ob_r.data.polygons:
    if p.material_index == 2:
        c = uvz(mwr @ p.center)
        if c[2] > 152:
            if c[1] < 15: s_fas.append(c)
            if c[0] < 0: w_fas.append(c)
print(f"  S fascia (v<15, z>152): n={len(s_fas)} u=[{min(p[0] for p in s_fas):.2f},{max(p[0] for p in s_fas):.2f}] v=[{min(p[1] for p in s_fas):.2f},{max(p[1] for p in s_fas):.2f}] z=[{min(p[2] for p in s_fas):.2f},{max(p[2] for p in s_fas):.2f}]")
print(f"  W fascia (u<0, z>152): n={len(w_fas)} u=[{min(p[0] for p in w_fas):.2f},{max(p[0] for p in w_fas):.2f}] v=[{min(p[1] for p in w_fas):.2f},{max(p[1] for p in w_fas):.2f}] z=[{min(p[2] for p in w_fas):.2f},{max(p[2] for p in w_fas):.2f}]")
# Sample W fascia by v-bin
for v0 in range(8, 60, 4):
    sub = [p for p in w_fas if v0 <= p[1] < v0+4]
    if sub:
        print(f"    W v=[{v0},{v0+4}): n={len(sub)} u=[{min(p[0] for p in sub):.2f},{max(p[0] for p in sub):.2f}] z=[{min(p[2] for p in sub):.2f},{max(p[2] for p in sub):.2f}]")
for u0 in range(-6, 20, 4):
    sub = [p for p in s_fas if u0 <= p[0] < u0+4]
    if sub:
        print(f"    S u=[{u0},{u0+4}): n={len(sub)} v=[{min(p[1] for p in sub):.2f},{max(p[1] for p in sub):.2f}] z=[{min(p[2] for p in sub):.2f},{max(p[2] for p in sub):.2f}]")

# 4. Check what the mat-4 (WS326_flat_roof_grey_membrane) brick-block flat roof is in UV!
m4_vs = [uvz(mwr @ ob_r.data.vertices[vi].co) for p in ob_r.data.polygons if p.material_index == 4 for vi in p.vertices]
if m4_vs:
    print(f"\n=== MAT-4 (WS326 brick-block flat roof) in UV ===")
    print(f"  u=[{min(p[0] for p in m4_vs):.2f},{max(p[0] for p in m4_vs):.2f}] v=[{min(p[1] for p in m4_vs):.2f},{max(p[1] for p in m4_vs):.2f}] z=[{min(p[2] for p in m4_vs):.2f},{max(p[2] for p in m4_vs):.2f}]")

# 5. Check what the floating red triangle over the link roof is! (diag418_ccis_live_SE.jpg bottom-left)
print("\n=== CHECK FLOATING RED FACES AT z=146..153 NEAR LINK (u=-2..16, v=0..12) ===")
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    m = o.matrix_world
    pts = [m @ Vector(c) for c in o.bound_box]
    if max(p.x for p in pts) < 0 or min(p.x for p in pts) > 30 or max(p.y for p in pts) < 180 or min(p.y for p in pts) > 205:
        continue
    for poly in o.data.polygons:
        u, v, z = uvz(m @ poly.center)
        if -2 <= u <= 16 and 0 <= v <= 12 and 146.2 <= z <= 152.5:
            mn = o.data.materials[poly.material_index].name if poly.material_index < len(o.data.materials) and o.data.materials[poly.material_index] else None
            if mn and any(k in mn.lower() for k in ('tile','roof','red','terracotta')):
                print(f"  {o.name} poly {poly.index} mat={mn} u={u:.2f} v={v:.2f} z={z:.2f}")
