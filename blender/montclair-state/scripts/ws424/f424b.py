# ws424b: Fix Issue #313 (remove orphaned free-standing stair, cheek wall, and handrails from
# Alexander Kasser Theater roof (LiDAR) on Kasser/Cole plaza deck, and grade COLE_plaza_deck_bs
# >= 0.08 m above Terrain_LiDAR_DTM_1m in the newly exposed footprint so no grass pokes through)
# and trim the 3.5 m protruding segments of WS339_Cole_addition_E_plinth_UNVERIFIED that sliced
# through Cole Hall's east shrub bed and blocked the concrete sidewalk.
# University Hall is completely untouched.

import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = "F424B"

# 1. Issue #313: Remove orphaned free-standing stair components in Alexander Kasser Theater roof (LiDAR)
kobj = bpy.data.objects.get("Alexander Kasser Theater roof (LiDAR)")
if kobj is None:
    raise SystemExit(f"{TAG} ERROR: Alexander Kasser Theater roof (LiDAR) not found")

mw = kobj.matrix_world
me = kobj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()

visited = set()
del_faces = []
del_comps = 0
for f in bm.faces:
    if f.index in visited:
        continue
    stack = [f]
    cf = []
    visited.add(f.index)
    while stack:
        cur = stack.pop()
        cf.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index)
                    stack.append(nf)
    pts = [mw @ v.co for f2 in cf for v in f2.verts]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    if not (x0 >= -193.0 and x1 <= -183.5 and y0 >= -68.5 and y1 <= -60.5 and z1 <= 131.5):
        continue
    mats = set(
        me.materials[f2.material_index].name
        for f2 in cf
        if f2.material_index < len(me.materials) and me.materials[f2.material_index]
    )
    is_step = bool(mats & {"Kasser_step_concrete_cm", "Kasser_step_nosing_cm"})
    is_rail = (mats == {"Arcade_rail_maroon_ck"}) and (y1 < -60.8) and (z1 < 131.5)
    is_cheek = (mats == {"Arcade_stucco_white_ck"}) and (y1 < -65.0) and (z1 < 131.0)
    if is_step or is_rail or is_cheek:
        del_faces.extend(cf)
        del_comps += 1

if del_faces:
    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    loose_v = [v for v in bm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.to_mesh(me)
    me.update()
bm.free()
print(f"{TAG} Kasser #313: deleted {del_comps} orphaned stair/rail/cheek components ({len(del_faces)} faces)", flush=True)

# 1b. Grade COLE_plaza_deck_bs in the exposed stair footprint x=[-192.5, -186.5], y=[-68.5, -59.5]
# at least 0.08 m above Terrain_LiDAR_DTM_1m so no green grass pokes through the paved plaza
deck = bpy.data.objects.get("COLE_plaza_deck_bs")
dtm = bpy.data.objects.get("Terrain_LiDAR_DTM_1m")
if deck and dtm:
    dmw = dtm.matrix_world
    dme = dtm.data
    # Build local BVH of DTM polygons inside x=[-196,-184], y=[-71,-57]
    dverts = [dmw @ v.co for v in dme.vertices]
    dpolys = []
    for p in dme.polygons:
        v0 = dverts[p.vertices[0]]
        if -196.0 <= v0.x <= -184.0 and -71.0 <= v0.y <= -57.0:
            dpolys.append(tuple(p.vertices))
    dbvh = BVHTree.FromPolygons(dverts, dpolys)
    DOWN = Vector((0.0, 0.0, -1.0))

    cmw = deck.matrix_world
    cmwi = cmw.inverted()
    cme = deck.data
    lifted = 0
    max_dz = 0.0
    for v in cme.vertices:
        wp = cmw @ v.co
        if -192.5 <= wp.x <= -186.5 and -68.5 <= wp.y <= -59.5:
            # Sample DTM height at (wp.x, wp.y) and 4 nearby 0.5m offsets to prevent triangle bridging
            max_gz = None
            for ox, oy in ((0,0), (0.5,0), (-0.5,0), (0,0.5), (0,-0.5)):
                hit, _, _, _ = dbvh.ray_cast(Vector((wp.x+ox, wp.y+oy, 138.0)), DOWN, 16.0)
                if hit is not None and (max_gz is None or hit.z > max_gz):
                    max_gz = hit.z
            if max_gz is not None:
                target_z = max_gz + 0.08
                if wp.z < target_z:
                    dz = target_z - wp.z
                    wp.z = target_z
                    v.co = cmwi @ wp
                    lifted += 1
                    if dz > max_dz:
                        max_dz = dz
    cme.update()
    print(f"{TAG} COLE_plaza_deck_bs: lifted {lifted} verts >= 0.08 m above DTM (max dz=+{max_dz:.3f} m)", flush=True)

# 2. Trim protruding segments of WS339_Cole_addition_E_plinth_UNVERIFIED past Cole north addition NE corner
theta = math.radians(-13.2121)
nx, ny = -math.sin(theta), math.cos(theta)
corner_x, corner_y = -93.695, -65.556
def sdist(x, y):
    return (x - corner_x) * nx + (y - corner_y) * ny

pobj = bpy.data.objects.get("WS339_Cole_addition_E_plinth_UNVERIFIED")
if pobj is None:
    raise SystemExit(f"{TAG} ERROR: WS339_Cole_addition_E_plinth_UNVERIFIED not found")

pmw = pobj.matrix_world
pmwi = pmw.inverted()
pme = pobj.data
pbm = bmesh.new()
pbm.from_mesh(pme)
pbm.faces.ensure_lookup_table()

pvis = set()
pdel_faces = []
pdel_comps = 0
pclamped = 0

for f in pbm.faces:
    if f.index in pvis:
        continue
    stack = [f]
    cf = []
    pvis.add(f.index)
    while stack:
        cur = stack.pop()
        cf.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in pvis:
                    pvis.add(nf.index)
                    stack.append(nf)
    verts_set = list({v for f2 in cf for v in f2.verts})
    sds = [sdist((pmw @ v.co).x, (pmw @ v.co).y) for v in verts_set]
    if min(sds) > -0.02:
        pdel_faces.extend(cf)
        pdel_comps += 1
    elif max(sds) > 0.0:
        for v in verts_set:
            wp = pmw @ v.co
            sd = sdist(wp.x, wp.y)
            if sd > 0.0:
                wp.x -= sd * nx
                wp.y -= sd * ny
                v.co = pmwi @ wp
                pclamped += 1

if pdel_faces:
    bmesh.ops.delete(pbm, geom=pdel_faces, context="FACES")
    loose_v = [v for v in pbm.verts if not v.link_faces]
    if loose_v:
        bmesh.ops.delete(pbm, geom=loose_v, context="VERTS")
pbm.to_mesh(pme)
pme.update()
pbm.free()
print(f"{TAG} Cole plinth: deleted {pdel_comps} protruding components ({len(pdel_faces)} faces), clamped {pclamped} corner verts flush to NE corner", flush=True)
