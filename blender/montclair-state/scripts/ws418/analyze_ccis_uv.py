import bpy, bmesh
from mathutils import Vector

O = Vector((5.04, 191.07, 0.0))
U = Vector((0.9188, -0.3947, 0.0)).normalized()
V = Vector((0.3947,  0.9188, 0.0)).normalized()

def uvz(p):
    d = Vector((p.x, p.y, 0.0)) - O
    return (d.dot(U), d.dot(V), p.z)

def dump_uv_bounds(name):
    o = bpy.data.objects.get(name)
    if not o:
        print(f"MISSING: {name}")
        return
    mw = o.matrix_world
    pts = [uvz(mw @ v.co) for v in o.data.vertices]
    us = [p[0] for p in pts]; vs = [p[1] for p in pts]; zs = [p[2] for p in pts]
    print(f"UV {name}: v={len(pts)} f={len(o.data.polygons)} u=[{min(us):.2f},{max(us):.2f}] v=[{min(vs):.2f},{max(vs):.2f}] z=[{min(zs):.2f},{max(zs):.2f}]")

names = [
    "Center for Computing and Information Science roof (LiDAR)",
    "Center for Computing and Information Science walls",
    "WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED",
    "WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED",
    "WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED",
    "WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED",
    "WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED",
    "WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED",
    "WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED",
    "WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED",
    "WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED",
    "WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED",
    "WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED",
    "WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED",
    "WS359_CCIS_E_bay_tall_group_raised_eave_arch_PH09_UNVERIFIED",
    "WS383_CCIS_N_eave_W_of_step_tile_overhang_fascia_UNVERIFIED",
    "WS385_CCIS_high_block_W_eave_soffit_brackets_UNVERIFIED",
    "WS322_Schmitt_CCIS_link_roof_fascia_red_PH10_UNVERIFIED",
    "WS324_Schmitt_CCIS_link_roof_membrane_white_ORTHO",
    "WS328_link_E_bay4_roof_cap_UNVERIFIED",
]
for n in names:
    dump_uv_bounds(n)

# Inspect exact wall top edges of CCIS walls (z > 153)
ob_w = bpy.data.objects["Center for Computing and Information Science walls"]
mw = ob_w.matrix_world
print("\n=== CCIS WALLS TOP BOUNDARY EDGES (z > 152) in UV ===")
top_v = {v.index: uvz(mw @ v.co) for v in ob_w.data.vertices if (mw @ v.co).z > 152}
for e in ob_w.data.edges:
    if e.vertices[0] in top_v and e.vertices[1] in top_v:
        a = top_v[e.vertices[0]]; b = top_v[e.vertices[1]]
        if abs(a[2] - b[2]) < 0.5 and ((a[0]-b[0])**2 + (a[1]-b[1])**2)**0.5 > 0.5:
            print(f"  ({a[0]:6.2f},{a[1]:6.2f},{a[2]:6.2f}) -> ({b[0]:6.2f},{b[1]:6.2f},{b[2]:6.2f})")

# Inspect WS377 parapet top vertices (z > 156.5) in UV
ob_377 = bpy.data.objects["WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED"]
mw377 = ob_377.matrix_world
print("\n=== WS377 TOP RING VERTICES (z > 156.4) in UV ===")
pts377 = sorted(set((round(uvz(mw377 @ v.co)[0], 2), round(uvz(mw377 @ v.co)[1], 2), round(uvz(mw377 @ v.co)[2], 2)) for v in ob_377.data.vertices if (mw377 @ v.co).z > 156.4))
for p in pts377:
    print(" ", p)

# Inspect WS374 vertices in UV
ob_374 = bpy.data.objects["WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED"]
mw374 = ob_374.matrix_world
print("\n=== WS374 UNIQUE (u,v,z) VERTICES ===")
pts374 = sorted(set((round(uvz(mw374 @ v.co)[0], 2), round(uvz(mw374 @ v.co)[1], 2), round(uvz(mw374 @ v.co)[2], 2)) for v in ob_374.data.vertices))
for p in pts374:
    print(" ", p)

# Inspect CCIS roof (LiDAR) eave fascia (mi=2) outer edges at z > 152
ob_r = bpy.data.objects["Center for Computing and Information Science roof (LiDAR)"]
mwr = ob_r.matrix_world
print("\n=== CCIS ROOF (LiDAR) MAT-2 FASCIA TOP EDGES (z > 153) in UV ===")
m2_vs = []
for p in ob_r.data.polygons:
    if p.material_index == 2:
        c = uvz(mwr @ p.center)
        if c[2] > 153.0:
            m2_vs.append(c)
print(f"  count={len(m2_vs)} u=[{min(p[0] for p in m2_vs):.2f},{max(p[0] for p in m2_vs):.2f}] v=[{min(p[1] for p in m2_vs):.2f},{max(p[1] for p in m2_vs):.2f}] z=[{min(p[2] for p in m2_vs):.2f},{max(p[2] for p in m2_vs):.2f}]")

# Also find what objects have red/terracotta faces near the link roof (u=10..20, v=2..12, z=145..150)
print("\n=== FACES NEAR FLOATING RED TRIANGLE OVER LINK (u=10..22, v=2..14, z=145..153) ===")
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mw0 = o.matrix_world
    pts = [mw0 @ Vector(c) for c in o.bound_box]
    if max(p.x for p in pts) < 12 or min(p.x for p in pts) > 26 or max(p.y for p in pts) < 185 or min(p.y for p in pts) > 202:
        continue
    hits = 0
    for poly in o.data.polygons:
        u, v, z = uvz(mw0 @ poly.center)
        if 10 <= u <= 22 and 2 <= v <= 14 and 145.5 <= z <= 152.0:
            hits += 1
    if hits:
        print(f"  {o.name}: {hits} faces in zone")
