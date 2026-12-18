# ws417 (f417a): Rebuild Schmitt Hall mansard/hip roof, flat membrane deck, and coping cap
# as clean planar architectural geometry matching 2020 NJ ortho and existing eaves.
# Fixes:
#   1. Replaces stair-stepped Tetris south cutout and 5 m east pavilion finger on
#      OG_Schmitt_roof_membrane_deck and OG_Schmitt_mansard_coping_cap with a clean 8-vertex
#      rectilinear deck + uniform dark-bronze coping cap.
#   2. Replaces 3,950 crumpled/lumpy LiDAR mat-0 faces on Schmitt Hall roof (LiDAR) with
#      crisp, flat-shaded planar red-tile mansard/hip faces (exact outer eave z=149.057 m,
#      with SE east main and south-bridge eaves extended cleanly down-slope to tuck behind
#      the existing barrel-tile eave course, closing both dark eave slots; top deck z=151.340 m;
#      clean south hip pavilion & south connector bridge hip; exact slope/ridge geometry marked
#      UNVERIFIED, footprint verified against 2020 NJ ortho). Sets red terracotta roofc +
#      em_ringforce=1.0 on all sloped faces (zero grey patches, Issue #419).
#   3. Clamps 48 top vertices of ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED (z=149.11..149.25)
#      down to z=149.02 so the white infill wall tucks cleanly under the south bridge roof.
#   4. Removes redundant horizontal coping-line cap tiles (z > 150.95) and stale south-tongue /
#      east-finger cap tiles from Schmitt Hall hip + ridge cap tiles so none poke through the
#      clean coping or float above the rebuilt south slopes.
import bpy, bmesh
from mathutils import Vector

U_AX = Vector((0.918198, -0.396123, 0.0))
V_AX = Vector((0.396123,  0.918198, 0.0))

def uvz(u, v, z):
    return Vector((u * U_AX.x + v * V_AX.x, u * U_AX.y + v * V_AX.y, z))

def to_uv(co):
    return (co.x * U_AX.x + co.y * U_AX.y, co.x * V_AX.x + co.y * V_AX.y)

Z_EAVE = 149.057
Z_TOP  = 151.340
Z_DECK = 151.370

# Clean 8-vertex inner flat membrane deck polygon (CCW in UV, matching 2020 NJ ortho)
DECK_UV = [
    (-74.365, 110.488),  # D7 SW-W
    (-71.538, 110.488),  # D6 SW reflex
    (-71.538, 108.250),  # D5 SW-S
    (-54.195, 108.250),  # D4 SE
    (-53.945, 174.460),  # D3 NE
    (-70.655, 174.460),  # D2 NW-N
    (-70.655, 172.185),  # D1 NW reflex
    (-74.365, 172.185),  # D0 NW-W
]

# --- 1. Rebuild OG_Schmitt_roof_membrane_deck ---
deck_ob = bpy.data.objects.get("OG_Schmitt_roof_membrane_deck")
assert deck_ob is not None, "Missing OG_Schmitt_roof_membrane_deck"
bm = bmesh.new()
dverts = [bm.verts.new(uvz(u, v, Z_DECK)) for (u, v) in DECK_UV]
bm.faces.new(dverts)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < 0:
        f.normal_flip()
    f.smooth = False
bm.to_mesh(deck_ob.data)
bm.free()
deck_ob.data.update()
print(f"F417 deck rebuilt: V={len(deck_ob.data.vertices)} F={len(deck_ob.data.polygons)}")

# --- 2. Rebuild OG_Schmitt_mansard_coping_cap (clean 0.36 m wide rectangular coping, z=151.28..151.47) ---
cope_ob = bpy.data.objects.get("OG_Schmitt_mansard_coping_cap")
assert cope_ob is not None, "Missing OG_Schmitt_mansard_coping_cap"
HALF_W = 0.18
Z_CB = 151.28
Z_CT = 151.47

def offset_poly(pts, dist):
    n = len(pts)
    out = []
    for i in range(n):
        p0 = Vector((pts[(i - 1) % n][0], pts[(i - 1) % n][1]))
        p1 = Vector((pts[i][0], pts[i][1]))
        p2 = Vector((pts[(i + 1) % n][0], pts[(i + 1) % n][1]))
        e1 = (p1 - p0).normalized()
        e2 = (p2 - p1).normalized()
        n1 = Vector((e1.y, -e1.x))
        n2 = Vector((e2.y, -e2.x))
        denom = e1.x * e2.y - e1.y * e2.x
        if abs(denom) < 1e-6:
            q = p1 + n1 * dist
        else:
            rhs = (p1 + n2 * dist) - (p1 + n1 * dist)
            t = (rhs.x * e2.y - rhs.y * e2.x) / denom
            q = (p1 + n1 * dist) + e1 * t
        out.append((q.x, q.y))
    return out

outer_uv = offset_poly(DECK_UV, +HALF_W)
inner_uv = offset_poly(DECK_UV, -HALF_W)

bm = bmesh.new()
n = len(DECK_UV)
vo_b = [bm.verts.new(uvz(u, v, Z_CB)) for (u, v) in outer_uv]
vo_t = [bm.verts.new(uvz(u, v, Z_CT)) for (u, v) in outer_uv]
vi_b = [bm.verts.new(uvz(u, v, Z_CB)) for (u, v) in inner_uv]
vi_t = [bm.verts.new(uvz(u, v, Z_CT)) for (u, v) in inner_uv]
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((vo_t[i], vo_t[j], vi_t[j], vi_t[i]))
    bm.faces.new((vo_b[i], vo_b[j], vo_t[j], vo_t[i]))
    bm.faces.new((vi_t[i], vi_t[j], vi_b[j], vi_b[i]))
    bm.faces.new((vi_b[i], vi_b[j], vo_b[j], vo_b[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    f.smooth = False
bm.to_mesh(cope_ob.data)
bm.free()
cope_ob.data.update()
print(f"F417 coping rebuilt: V={len(cope_ob.data.vertices)} F={len(cope_ob.data.polygons)}")

# --- 3. Rebuild Schmitt Hall roof (LiDAR) mat-0 faces as clean planar red-tile mansard + south hip pavilion ---
roof_ob = bpy.data.objects.get("Schmitt Hall roof (LiDAR)")
assert roof_ob is not None, "Missing Schmitt Hall roof (LiDAR)"
me = roof_ob.data

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()

del_faces = [f for f in bm.faces if f.material_index == 0]
bmesh.ops.delete(bm, geom=del_faces, context='FACES')
loose_v = [v for v in bm.verts if not v.link_faces]
if loose_v:
    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')

# Outer eave corners (extended cleanly down-slope at SE east main u=-50.65 & south bridge E/W/S
# to tuck behind Schmitt Hall barrel tile eave course and close dark overhang slots)
E = {
    "E0":  (-77.365, 175.183, Z_EAVE),
    "E1":  (-73.653, 175.189, Z_EAVE),
    "E2":  (-73.656, 177.392, Z_EAVE),
    "E3":  (-50.550, 177.460, 148.756),  # NE eave tucked behind barrel tile eave
    "E6":  (-50.650, 105.276, 148.643),  # SE eave tucked behind barrel tile eave (u=-50.78..-50.35)
    "E7":  (-59.439, 105.246, Z_EAVE),
    "E8":  (-59.443, 103.840, Z_EAVE),
    "E9":  (-60.772, 103.830, Z_EAVE),
    "E10": (-60.776,  99.068, Z_EAVE),
    # South bridge eaves extended down-slope to tuck behind barrel tile eave course (E: u=-61.55, W: u=-66.65, S: v=92.60)
    "E11": (-61.450,  99.062, 148.950),  # Bridge NE reflex tucked behind E barrel tiles
    "E12": (-61.450,  92.550, 148.950),  # Bridge SE corner
    "E13": (-66.700,  92.550, 148.950),  # Bridge SW corner
    "E14": (-66.700,  99.223, 148.950),  # Bridge NW reflex tucked behind W barrel tiles
    "E15": (-70.193,  99.218, Z_EAVE),
    "E16": (-70.190, 103.750, Z_EAVE),
    "E17": (-74.537, 103.746, Z_EAVE),
    "E18": (-74.539, 107.487, Z_EAVE),
    "E19": (-77.368, 107.479, Z_EAVE),
}

D = {
    "D7": (-74.365, 110.488, Z_TOP),
    "D6": (-71.538, 110.488, Z_TOP),
    "D5": (-71.538, 108.250, Z_TOP),
    "D4": (-54.195, 108.250, Z_TOP),
    "D3": (-53.945, 174.460, Z_TOP),
    "D2": (-70.655, 174.460, Z_TOP),
    "D1": (-70.655, 172.185, Z_TOP),
    "D0": (-74.365, 172.185, Z_TOP),
}

# South hip pavilion ridge & south connector bridge ridge (UNVERIFIED ridge heights)
P = {
    "P_N": (-65.483, 108.250, Z_TOP),
    "P_S": (-65.483, 103.750, Z_TOP),
    "B_N": (-64.075, 102.350, 150.720),  # bridge ridge centered between -61.45 and -66.70, meeting pavilion south slope
    "B_S": (-64.075,  95.175, 150.720),  # 2.625 m back from south eave v=92.55 -> symmetric 45-deg hip
}

V = {}
for grp in (E, D, P):
    for k, (u, v, z) in grp.items():
        V[k] = bm.verts.new(uvz(u, v, z))

FACE_DEFS = [
    ("E19", "E0", "D0", "D7"),
    ("E0",  "E1", "D1", "D0"),
    ("E1",  "E2", "D2", "D1"),
    ("E2",  "E3", "D3", "D2"),
    ("E3",  "E6", "D4", "D3"),
    ("E6",  "E7", "P_N", "D4"),
    ("E7",  "E8", "P_N"),
    ("E8",  "E9", "P_N"),
    ("E9",  "E10", "P_S", "P_N"),
    ("E15", "E16", "P_N", "P_S"),
    ("E10", "E11", "B_N", "P_S"),
    ("E14", "E15", "P_S", "B_N"),
    ("E11", "E12", "B_S", "B_N"),
    ("E12", "E13", "B_S"),
    ("E13", "E14", "B_N", "B_S"),
    ("E16", "E17", "D5", "P_N"),
    ("E17", "E18", "D6", "D5"),
    ("E18", "E19", "D7", "D6"),
    ("D7", "D6", "D5", "P_N", "D4", "D3", "D2", "D1", "D0"),
]

new_faces = []
for fkeys in FACE_DEFS:
    f = bm.faces.new([V[k] for k in fkeys])
    f.material_index = 0
    f.smooth = False
    if f.normal.z < 0:
        f.normal_flip()
    new_faces.append(f)

bm.normal_update()
bm.to_mesh(me)
bm.free()

rc = me.attributes.get("roofc")
if rc is None:
    rc = me.attributes.new("roofc", 'FLOAT_COLOR', 'POINT')
em = me.attributes.get("em_ringforce")
if em is None:
    em = me.attributes.new("em_ringforce", 'FLOAT', 'FACE')

RED_TILE = (0.2991, 0.1950, 0.1395, 1.0)
for p in me.polygons:
    if p.material_index == 0:
        is_flat_cap = (p.normal.z > 0.99)
        em.data[p.index].value = 0.0 if is_flat_cap else 1.0
        if not is_flat_cap:
            for vi in p.vertices:
                rc.data[vi].color = RED_TILE

me.update()
print(f"F417 roof rebuilt: deleted={len(del_faces)} added={len(new_faces)} total_F={len(me.polygons)}")

# --- 4. Clamp ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED top verts so wall tucks under roof ---
on_ob = bpy.data.objects.get("ON_Schmitt_low_block_wall_infill_to_roof_UNVERIFIED")
if on_ob:
    clamped = 0
    for v in on_ob.data.vertices:
        if v.co.z > 149.02:
            v.co.z = 149.02
            clamped += 1
    on_ob.data.update()
    print(f"F417 ON_south_infill clamped: {clamped} verts to z<=149.02")

# --- 5. Clean Schmitt Hall hip + ridge cap tiles ---
cap_ob = bpy.data.objects.get("Schmitt Hall hip + ridge cap tiles")
if cap_ob:
    bm = bmesh.new()
    bm.from_mesh(cap_ob.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    vis = set()
    to_del_verts = []
    kept_comps = 0
    del_comps = 0
    for v in bm.verts:
        if v.index in vis:
            continue
        stack = [v]
        vis.add(v.index)
        comp = []
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in vis:
                    vis.add(o.index)
                    stack.append(o)
        uvs = [to_uv(cv.co) for cv in comp]
        zs = [cv.co.z for cv in comp]
        u_max = max(p[0] for p in uvs)
        v_min = min(p[1] for p in uvs); v_max = max(p[1] for p in uvs)
        z_min = min(zs)
        if (z_min > 150.95) or (v_max < 110.8) or (u_max > -53.5 and 129.0 < v_min < 139.0):
            to_del_verts.extend(comp)
            del_comps += 1
        else:
            kept_comps += 1
    if to_del_verts:
        bmesh.ops.delete(bm, geom=to_del_verts, context='VERTS')
    bm.to_mesh(cap_ob.data)
    bm.free()
    cap_ob.data.update()
    print(f"F417 cap tiles cleaned: removed_comps={del_comps} kept_comps={kept_comps} rem_F={len(cap_ob.data.polygons)}")
