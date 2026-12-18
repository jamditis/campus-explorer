import bpy, mathutils, json
from mathutils import Vector

# Check orientation of CCIS from WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED & WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED
targets = [
    "Center for Computing and Information Science roof (LiDAR)",
    "Center for Computing and Information Science walls",
    "WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED",
    "WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED",
    "WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED",
    "WS369_CCIS_deck_W_edge_parapet_coping_LIDAR_UNVERIFIED",
    "WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED",
    "WS377_CCIS_high_block_roof_well_deck_blocks_LIDAR_UNVERIFIED",
    "WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED",
    "WS362_CCIS_E_bay_barrel_tiles_caps_rods_PH09_UNVERIFIED",
    "WS363_CCIS_ridge_break_cap_apex_rod_PH09_UNVERIFIED",
]
# Also find any object starting with WS36, WS37, WS38 with CCIS in name
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if 'CCIS' in o.name and o.name not in targets and any(k in o.name.lower() for k in ('roof','deck','hip','eave','parapet','coping','ridge','cap','tile')):
        targets.append(o.name)

for name in targets:
    o = bpy.data.objects.get(name)
    if not o:
        print(f"MISSING: {name}")
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    x0,x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0,y1 = min(p.y for p in pts), max(p.y for p in pts)
    z0,z1 = min(p.z for p in pts), max(p.z for p in pts)
    mats = [m.name if m else None for m in o.data.materials]
    print(f"OBJ {name}: v={len(o.data.vertices)} f={len(o.data.polygons)} x=[{x0:.2f},{x1:.2f}] y=[{y0:.2f},{y1:.2f}] z=[{z0:.2f},{z1:.2f}] mats={mats}")

# Print exact vertices of WS365, WS368, WS374, and the wall top perimeter of CCIS walls
ob_w = bpy.data.objects.get("Center for Computing and Information Science walls")
if ob_w:
    print("\n=== CCIS WALLS TOP VERTICES (z > 152) ===")
    top_vs = sorted([(round((ob_w.matrix_world @ v.co).x, 3), round((ob_w.matrix_world @ v.co).y, 3), round((ob_w.matrix_world @ v.co).z, 3)) for v in ob_w.data.vertices if (ob_w.matrix_world @ v.co).z > 152])
    print(f"count={len(top_vs)}:", top_vs[:40])

# Print bounding corners of mat-0, mat-4, mat-6, mat-8 on CCIS roof (LiDAR)
ob_r = bpy.data.objects.get("Center for Computing and Information Science roof (LiDAR)")
if ob_r:
    me = ob_r.data
    print("\n=== CCIS ROOF (LiDAR) FACE GROUPS BY MATERIAL ===")
    for mi, mat in enumerate(me.materials):
        polys = [p for p in me.polygons if p.material_index == mi]
        if not polys: continue
        xs = [p.center.x for p in polys]; ys = [p.center.y for p in polys]; zs = [p.center.z for p in polys]
        # also min/max vertex z
        vids = set(vi for p in polys for vi in p.vertices)
        vzs = [(ob_r.matrix_world @ me.vertices[vi].co).z for vi in vids]
        print(f"  mi={mi} ({mat.name if mat else None}): f={len(polys)} x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] vz=[{min(vzs):.2f},{max(vzs):.2f}]")

    # Find disconnected components of sloped roof faces (mi in 0,6,8,9)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # Check mat-4 (flat grey membrane) vertices
    m4_faces = [f for f in bm.faces if f.material_index == 4]
    if m4_faces:
        m4_vs = set(v for f in m4_faces for v in f.verts)
        print(f"\n  mat-4 (WS326_flat_roof_grey_membrane): f={len(m4_faces)} v={len(m4_vs)} x=[{min(v.co.x for v in m4_vs):.2f},{max(v.co.x for v in m4_vs):.2f}] y=[{min(v.co.y for v in m4_vs):.2f},{max(v.co.y for v in m4_vs):.2f}] z=[{min(v.co.z for v in m4_vs):.2f},{max(v.co.z for v in m4_vs):.2f}]")
    bm.free()
