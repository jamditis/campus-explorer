# ws423b (f423b): Fix Issue #241 (Student Center Plaza & Annex ground-over-paving and terrain-over-terrain fighting)
# Cleanly depresses 6 overlapping ground/terrain meshes beneath all 41 paving/walk/plaza/terrace/stair/ramp
# meshes in x=[-115, 25], y=[242, 325], keeping adjacent lawn edges flush (only exact-interior vertices
# depressed on high-res lawn patches) and densely sampling coarse WS60_terrain_edge_apron triangles
# (barycentric grid) so zero coarse triangles bridge over QXP plaza or MK lower walk.
# Also separates overlapping lawn layers (RZ2/QW >= 0.08 m under SA; WS60 >= 0.25 m under SA/QW in y>=247.5).
# University Hall is completely untouched.

import bpy, mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "F423C"
X0, X1 = -115.0, 25.0
Y0, Y1 = 242.0, 325.0
CLEAR_PAV = 0.10

HIGHRES_GROUNDS = [
    "SA_ground_lower_patch_UNVERIFIED",
    "RZ2_SC_LiDAR_ground_patch_UNVERIFIED",
    "QW_DTM_north_edge_ramp_UNVERIFIED",
    "UG_Partridge_E_seam_fill_lawn_UNVERIFIED",
    "MN lawn bank south of the Annex lower walk (UNVERIFIED)",
]

PAVING_PREFIXES = (
    "QXP_pedestrian_area_313024781_paving",
    "QY_plaza_rim_band_313024781",
    "QXP_footway_",
    "SB_footway_",
    "TY_footway_",
    "TX Partridge entrances",
    "MK lower walk slab",
    "ML SC SW wall-foot fill strip",
    "ML west-end stepped ramp",
    "MM terrace paving OSM 313027423",
    "StudentCenter court paving slab",
    "StudentCenter court steps",
    "WS24 Annex west asphalt plaza",
    "WS315_SC_Annex_walk_slab",
    "WS316_SC_Annex_stair_top_hex",
    "WS317_SC_",
    "WS318_SC_front_stair",
    "WS320_SC_court_steps",
    "Footpaths_OSM",
)

def build_bvh(obj):
    me = obj.data
    mw = obj.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices for p in me.polygons])

pav_bvhs = []
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render:
        continue
    if not o.name.startswith(PAVING_PREFIXES):
        continue
    if any(k in o.name.lower() for k in ("joint", "nosing", "soil_edge")):
        continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(p.x for p in bb) < X0 - 2 or min(p.x for p in bb) > X1 + 2:
        continue
    if max(p.y for p in bb) < Y0 - 2 or min(p.y for p in bb) > Y1 + 2:
        continue
    pav_bvhs.append((o.name, build_bvh(o)))

print(f"{TAG} built {len(pav_bvhs)} paving BVHs", flush=True)
DOWN = Vector((0.0, 0.0, -1.0))

def paving_z_at(x, y):
    orig = Vector((x, y, 165.0))
    best_z = None
    for nm, bvh in pav_bvhs:
        if nm == "Footpaths_OSM" and y < 245.5:
            continue
        loc, nrm, idx, dist = bvh.ray_cast(orig, DOWN, 45.0)
        if loc is not None and abs(nrm.z) > 0.35:
            if best_z is None or loc.z > best_z:
                best_z = loc.z
    return best_z

# Step 1: High-res lawn patches — clamp ONLY vertices whose exact (x,y) lies under paving
# so exterior lawn edges stay flush with the plaza rim (zero shadow slit).
for nm in HIGHRES_GROUNDS:
    o = bpy.data.objects.get(nm)
    if o is None:
        continue
    me = o.data; mw = o.matrix_world; mwi = mw.inverted()
    moved = 0
    for v in me.vertices:
        wc = mw @ v.co
        if not (X0 <= wc.x <= X1 and Y0 <= wc.y <= Y1):
            continue
        pz = paving_z_at(wc.x, wc.y)
        if pz is not None and wc.z > pz - CLEAR_PAV:
            wc.z = pz - CLEAR_PAV
            v.co = mwi @ wc
            moved += 1
    me.update()
    print(f"{TAG} {nm}: interior_clamped={moved}", flush=True)

# Step 2: Separate stacked high-res lawns (RZ2 and QW >= 0.08 m under SA in y=[247, 320])
sa_obj = bpy.data.objects.get("SA_ground_lower_patch_UNVERIFIED")
qw_obj = bpy.data.objects.get("QW_DTM_north_edge_ramp_UNVERIFIED")
sa_bvh = build_bvh(sa_obj) if sa_obj else None

def ref_z_at(x, y, bvhs):
    orig = Vector((x, y, 165.0))
    rz = None
    for bvh in bvhs:
        if bvh is None:
            continue
        loc, nrm, _, _ = bvh.ray_cast(orig, DOWN, 45.0)
        if loc is not None and abs(nrm.z) > 0.35:
            if rz is None or loc.z < rz:
                rz = loc.z
    return rz

if sa_bvh:
    for nm in ("RZ2_SC_LiDAR_ground_patch_UNVERIFIED", "QW_DTM_north_edge_ramp_UNVERIFIED", "MN lawn bank south of the Annex lower walk (UNVERIFIED)"):
        o = bpy.data.objects.get(nm)
        if not o:
            continue
        me = o.data; mw = o.matrix_world; mwi = mw.inverted()
        moved = 0
        for v in me.vertices:
            wc = mw @ v.co
            if not (X0 <= wc.x <= X1 and 247.0 <= wc.y <= 320.0):
                continue
            rz = ref_z_at(wc.x, wc.y, [sa_bvh])
            if rz is not None and wc.z > rz - 0.08:
                wc.z = rz - 0.08
                v.co = mwi @ wc
                moved += 1
        me.update()
        print(f"{TAG} lawn-stack {nm}: lowered={moved}", flush=True)

qw_bvh = build_bvh(qw_obj) if qw_obj else None

# Step 3: Coarse WS60_terrain_edge_apron_LiDAR_to_skirt — dense barycentric sampling so ZERO
# coarse triangles bridge over QXP plaza, MK lower walk, footways, or SA/QW lawn.
ws60 = bpy.data.objects.get("WS60_terrain_edge_apron_LiDAR_to_skirt")
if ws60:
    me = ws60.data; mw = ws60.matrix_world; mwi = mw.inverted()
    wcoords = [mw @ v.co for v in me.vertices]
    # 3a) vertex-level clamp under paving and SA/QW
    v_moved = 0
    for i, wc in enumerate(wcoords):
        if not (X0 <= wc.x <= X1 and 244.0 <= wc.y <= 286.0):
            continue
        tz = None
        pz = paving_z_at(wc.x, wc.y)
        if pz is not None:
            tz = pz - 0.25
        if wc.y >= 247.5:
            rz = ref_z_at(wc.x, wc.y, [sa_bvh, qw_bvh])
            if rz is not None:
                tz = min(tz, rz - 0.25) if tz is not None else (rz - 0.25)
        if tz is not None and wc.z > tz:
            wc.z = tz
            me.vertices[i].co = mwi @ wc
            v_moved += 1

    # 3b) dense barycentric polygon bridging clamp (step 0.2 -> 21 sample points per triangle)
    b_moved = 0
    BARY = []
    for iu in range(6):
        for iv in range(6 - iu):
            u = iu / 5.0; v = iv / 5.0; w = 1.0 - u - v
            BARY.append((u, v, w))

    for _it in range(4):
        any_chg = False
        for poly in me.polygons:
            vs = list(poly.vertices)
            pts = [wcoords[vi] for vi in vs]
            if max(p.x for p in pts) < X0 or min(p.x for p in pts) > X1:
                continue
            if max(p.y for p in pts) < 244.0 or min(p.y for p in pts) > 286.0:
                continue
            # Fan-triangulate polygon
            worst_over = 0.0
            for k in range(1, len(pts) - 1):
                p0, p1, p2 = pts[0], pts[k], pts[k + 1]
                for u, v, w in BARY:
                    sx = u*p0.x + v*p1.x + w*p2.x
                    sy = u*p0.y + v*p1.y + w*p2.y
                    sz = u*p0.z + v*p1.z + w*p2.z
                    if not (X0 <= sx <= X1 and 245.0 <= sy <= 286.0):
                        continue
                    pz = paving_z_at(sx, sy)
                    if pz is not None and sz > pz - 0.12:
                        over = sz - (pz - 0.28)
                        if over > worst_over:
                            worst_over = over
                    if sy >= 248.0:
                        rz = ref_z_at(sx, sy, [sa_bvh])
                        if rz is not None and sz > rz - 0.12:
                            over = sz - (rz - 0.25)
                            if over > worst_over:
                                worst_over = over
            if worst_over > 0.0:
                for vi in vs:
                    wc = wcoords[vi]
                    if wc.y >= 246.5:
                        wc.z -= worst_over
                        me.vertices[vi].co = mwi @ wc
                        b_moved += 1
                        any_chg = True
        if not any_chg:
            break
    me.update()
    print(f"{TAG} WS60_terrain_edge_apron: v_clamped={v_moved}, bary_clamped={b_moved}", flush=True)

print(f"{TAG} DONE", flush=True)
