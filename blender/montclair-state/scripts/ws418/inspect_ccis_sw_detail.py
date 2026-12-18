import bpy, bmesh
from mathutils import Vector

O = Vector((5.04, 191.07, 0.0))
U = Vector((0.9188, -0.3947, 0.0)).normalized()
V = Vector((0.3947,  0.9188, 0.0)).normalized()
def uvz(p):
    d = Vector((p.x, p.y, 0.0)) - O
    return (d.dot(U), d.dot(V), p.z)

# 1. Inspect WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED material & attributes
ob368 = bpy.data.objects["WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED"]
print("=== WS368_CCIS_N_end_hip_tile ===")
print("mats:", [m.name for m in ob368.data.materials])
print("attrs:", [(a.name, a.domain, a.data_type) for a in ob368.data.attributes])

# Inspect WS363_CCIS_roof_tile_ring shader nodes (brief)
mat63 = bpy.data.materials.get("WS363_CCIS_roof_tile_ring")
if mat63 and mat63.use_nodes:
    print("WS363_CCIS_roof_tile_ring nodes:", [(n.type, n.name, getattr(n, 'attribute_name', '')) for n in mat63.node_tree.nodes])

# 2. Inspect exact eave outline of CCIS roof (LiDAR) mat-2 (fascia) in SW and S
ob_r = bpy.data.objects["Center for Computing and Information Science roof (LiDAR)"]
mw = ob_r.matrix_world
print("\n=== CCIS ROOF (LiDAR) FASCIA (mi=2) TOP-EDGE SEGMENTS (z > 152.5) ===")
# Get all vertices of mi=2 faces with z > 153.0
bm = bmesh.new()
bm.from_mesh(ob_r.data)
bm.transform(mw)
fas_edges = []
for f in bm.faces:
    if f.material_index != 2: continue
    # find top horizontal edge of fascia quad
    verts = sorted(f.verts, key=lambda v: v.co.z, reverse=True)
    if len(verts) >= 2 and verts[0].co.z > 152.8 and verts[1].co.z > 152.8:
        a = uvz(verts[0].co); b = uvz(verts[1].co)
        fas_edges.append((a, b))
# Sort around perimeter roughly by angle from center (u=5, v=32)
import math
fas_edges.sort(key=lambda e: math.atan2((e[0][1]+e[1][1])/2 - 32, (e[0][0]+e[1][0])/2 - 5))
for a, b in fas_edges:
    if a[0] < 18.5 and (a[1] < 38 or a[0] < -2):
        print(f"  ({a[0]:6.2f},{a[1]:6.2f},{a[2]:6.2f}) -> ({b[0]:6.2f},{b[1]:6.2f},{b[2]:6.2f})")

# 3. Inspect WS365 vertices in UV
ob365 = bpy.data.objects["WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED"]
mw365 = ob365.matrix_world
print("\n=== WS365 DECK CORNERS (mat 0, z > 156.9) ===")
m0_vs = set()
for p in ob365.data.polygons:
    if p.material_index == 0:
        for vi in p.vertices:
            u,v,z = uvz(mw365 @ ob365.data.vertices[vi].co)
            m0_vs.add((round(u,2), round(v,2), round(z,2)))
for pt in sorted(m0_vs):
    print(" ", pt)

# 4. Inspect QF_CCIS_stucco_skin_recessed_openings_photo top vertices (z > 153) on S and W
ob_qf = bpy.data.objects.get("QF_CCIS_stucco_skin_recessed_openings_photo")
if ob_qf:
    mwq = ob_qf.matrix_world
    pts_q = [uvz(mwq @ v.co) for v in ob_qf.data.vertices if (mwq @ v.co).z > 153.5]
    print(f"\n=== QF_CCIS_stucco_skin top (z>153.5): n={len(pts_q)} u=[{min(p[0] for p in pts_q):.2f},{max(p[0] for p in pts_q):.2f}] v=[{min(p[1] for p in pts_q):.2f},{max(p[1] for p in pts_q):.2f}] z=[{min(p[2] for p in pts_q):.2f},{max(p[2] for p in pts_q):.2f}] ===")

# 5. Inspect Roof_vent objects on CCIS (u=-2..15, v=12..52)
ob_rv = bpy.data.objects.get("Roof_vent")
if ob_rv:
    mrv = ob_rv.matrix_world
    # group by component or just find centers in CCIS bbox
    hits = [uvz(mrv @ p.center) for p in ob_rv.data.polygons if 0 <= (mrv @ p.center).x <= 40 and 190 <= (mrv @ p.center).y <= 245]
    if hits:
        print(f"\n=== Roof_vent on CCIS: {len(hits)} polys, u=[{min(p[0] for p in hits):.2f},{max(p[0] for p in hits):.2f}] v=[{min(p[1] for p in hits):.2f},{max(p[1] for p in hits):.2f}] z=[{min(p[2] for p in hits):.2f},{max(p[2] for p in hits):.2f}] ===")

bm.free()
