import bpy, bmesh, mathutils

# 1. Exact coordinates of WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED eave/wall top
w = bpy.data.objects["WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED"]
wm = w.matrix_world
print("=== WS281 eave fascia polys ===")
for i, p in enumerate(w.data.polygons):
    mn = w.data.materials[p.material_index].name
    if mn == "Eave_fascia_dark_wood":
        vs = [wm @ w.data.vertices[vi].co for vi in p.vertices]
        print(f"  fascia p{i}: " + ", ".join(f"({v.x:.2f},{v.y:.2f},{v.z:.2f})" for v in vs))

print("=== WS281 wall top edge endpoints (z > 145.0) ===")
top_vs = [wm @ v.co for v in w.data.vertices if (wm @ v.co).z > 145.0]
if top_vs:
    # Sort by angle or print corners
    # Project onto Life Hall U, V
    U = mathutils.Vector((0.9777832367586061, -0.20961856290382183))
    V = mathutils.Vector((0.20961856290382183, 0.9777832367586061))
    uvs = [((v.x*U.x + v.y*U.y), (v.x*V.x + v.y*V.y), v.x, v.y, v.z) for v in top_vs]
    print(f"  count={len(uvs)}, u={min(p[0] for p in uvs):.2f}..{max(p[0] for p in uvs):.2f}, v={min(p[1] for p in uvs):.2f}..{max(p[1] for p in uvs):.2f}, z={min(p[4] for p in uvs):.2f}..{max(p[4] for p in uvs):.2f}")
    # Print extreme points
    for label, fn in [("min_v", lambda p: p[1]), ("max_v", lambda p: -p[1]), ("min_u", lambda p: p[0]), ("max_u", lambda p: -p[0])]:
        best = min(uvs, key=fn)
        print(f"  {label}: u={best[0]:.2f} v={best[1]:.2f} xy=({best[2]:.2f},{best[3]:.2f}) z={best[4]:.2f}")

# 2. Exact boundary of the hole in Life Hall roof (LiDAR) in U,V coordinates
ro = bpy.data.objects["Life Hall roof (LiDAR)"]
rm = ro.matrix_world
U = mathutils.Vector((0.9777832367586061, -0.20961856290382183))
V = mathutils.Vector((0.20961856290382183, 0.9777832367586061))
bm = bmesh.new(); bm.from_mesh(ro.data); bm.edges.ensure_lookup_table()
hole_pts = []
for e in bm.edges:
    if len(e.link_faces) == 1:
        c = rm @ ((e.verts[0].co + e.verts[1].co) * 0.5)
        u = c.x*U.x + c.y*U.y
        v = c.x*V.x + c.y*V.y
        if 25 <= u <= 42 and 10 <= v <= 42:
            hole_pts.append((u, v, c.x, c.y, c.z))
print(f"\n=== Life Hall roof boundary in u=25..42, v=10..42 ({len(hole_pts)} edges) ===")
# Bin by v (every 2m) and print min/max u and z
by_v = {}
for u, v, x, y, z in hole_pts:
    bv = int(v // 2) * 2
    by_v.setdefault(bv, []).append((u, v, x, y, z))
for bv in sorted(by_v):
    pts = by_v[bv]
    us = [p[0] for p in pts]; zs = [p[4] for p in pts]
    print(f"  v={bv:2d}..{bv+2:2d}: n={len(pts):2d}, u={min(us):.2f}..{max(us):.2f}, z={min(zs):.2f}..{max(zs):.2f}")
bm.free()

# 3. Also inspect the dotted curved arc: faces in u=23..40, v=12..42 with flat-shaded normal tilt (nz < 0.995)
print("\n=== Dotted arc faces in u=23..40, v=12..42 (nz < 0.995 and z > 147.0) ===")
arc = []
n3 = rm.to_3x3()
for p in ro.data.polygons:
    c = rm @ p.center
    u = c.x*U.x + c.y*U.y
    v = c.x*V.x + c.y*V.y
    if 23 <= u <= 40 and 12 <= v <= 42 and c.z > 147.0:
        nz = (n3 @ p.normal).normalized().z
        if nz < 0.995:
            arc.append((u, v, c.z, nz))
print(f"  count={len(arc)}, u={min(p[0] for p in arc):.2f}..{max(p[0] for p in arc):.2f}, v={min(p[1] for p in arc):.2f}..{max(p[1] for p in arc):.2f}, z={min(p[2] for p in arc):.2f}..{max(p[2] for p in arc):.2f}")
