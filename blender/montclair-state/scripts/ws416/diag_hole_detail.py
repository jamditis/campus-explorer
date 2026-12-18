import bpy, bmesh, mathutils

# 1. Inspect boundary edges of Life Hall roof (LiDAR) in x=25..50, y=4..36
ro = bpy.data.objects["Life Hall roof (LiDAR)"]
mw = ro.matrix_world
bm = bmesh.new(); bm.from_mesh(ro.data)
bm.edges.ensure_lookup_table()
b_verts = []
for e in bm.edges:
    if len(e.link_faces) == 1:
        c = mw @ ((e.verts[0].co + e.verts[1].co) * 0.5)
        if 25 <= c.x <= 50 and 4 <= c.y <= 36:
            b_verts.append((c.x, c.y, c.z))
print(f"Life Hall roof boundary edges in x=25..50, y=4..36: {len(b_verts)}")
if b_verts:
    print("  x:", round(min(v[0] for v in b_verts),2), "..", round(max(v[0] for v in b_verts),2),
          "y:", round(min(v[1] for v in b_verts),2), "..", round(max(v[1] for v in b_verts),2),
          "z:", round(min(v[2] for v in b_verts),2), "..", round(max(v[2] for v in b_verts),2))
bm.free()

# 2. Check what is at the dotted curved arc! Sample points along the arc seen in the topdown render:
# In the topdown render (camera looking down, north=+Y? Wait: let's check camera orientation!)
# Camera was at (20, 40, 300) looking at (25, 25, 145) -> up vector rotated!
# Let's find ALL faces of Life Hall roof (LiDAR) in x=25..48, y=5..36 that have mat != 0 OR weird normals OR z < 147.6
print("\n=== Life Hall roof (LiDAR) faces in x=25..48, y=5..36 by material & z ===")
by_mat = {}
for p in ro.data.polygons:
    c = mw @ p.center
    if 25 <= c.x <= 48 and 5 <= c.y <= 36:
        mi = p.material_index
        mname = ro.data.materials[mi].name if mi < len(ro.data.materials) and ro.data.materials[mi] else str(mi)
        by_mat.setdefault(mname, []).append((c.x, c.y, c.z))
for k, v in by_mat.items():
    print(f"  mat={k}: {len(v)} polys, z={min(p[2] for p in v):.2f}..{max(p[2] for p in v):.2f}")

# 3. Check ALL small disconnected islands or faces in x=26..48, y=6..36 across ALL Life Hall objects
print("\n=== CHECKING FRAGMENTS IN x=26..48, y=6..36, z=145..149 ===")
for nm in [
    "Life Hall barrel tile eave course",
    "Life Hall eave soffit + fascia + rafter tails",
    "Life Hall hip + ridge cap tiles",
    "Gutters half-round (3f, Life/CCOM UNVERIFIED)",
    "WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED",
    "el coping strips School of Communication and Media (generic, UN",
    "Life Hall walls",
]:
    o = bpy.data.objects.get(nm)
    if not o: continue
    m = o.matrix_world
    pts = []
    for p in o.data.polygons:
        c = m @ p.center
        if 26 <= c.x <= 48 and 6 <= c.y <= 36 and c.z >= 144.0:
            pts.append((c.x, c.y, c.z))
    if pts:
        # Print 2D distribution in 4m bins
        bins = {}
        for x, y, z in pts:
            bk = (int(x//4)*4, int(y//4)*4)
            bins[bk] = bins.get(bk, 0) + 1
        print(f"  {nm}: {len(pts)} polys, z={min(p[2] for p in pts):.2f}..{max(p[2] for p in pts):.2f}, bins={sorted(bins.items())[:12]}")

# 4. Also print Life Hall roof (LiDAR) height map at 1m resolution in x=28..48, y=4..36!
print("\n=== Life Hall roof (LiDAR) 2m Z map (x=28..48, y=4..36) ===")
mwi = mw.inverted()
print("      " + "".join(f"{x:5d}" for x in range(28, 50, 2)))
for y in range(36, 2, -2):
    row = f"y={y:2d}: "
    for x in range(28, 50, 2):
        ok, loc, norm, idx = ro.ray_cast(mwi @ mathutils.Vector((x, y, 200)), (mwi.to_3x3() @ mathutils.Vector((0,0,-1))).normalized())
        if ok:
            row += f"{(mw @ loc).z:5.1f}"
        else:
            row += "   . "
    print(row)
