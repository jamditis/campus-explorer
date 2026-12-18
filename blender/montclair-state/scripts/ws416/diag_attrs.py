import bpy, mathutils

ro = bpy.data.objects["Life Hall roof (LiDAR)"]
me = ro.data
mw = ro.matrix_world
print("Attributes:", [(a.name, a.domain, a.data_type) for a in me.attributes])
print("UV layers:", [u.name for u in me.uv_layers])

# Sample flat roof Z and attribute values in u=20..35, v=20..40
U = mathutils.Vector((0.9777832367586061, -0.20961856290382183))
V = mathutils.Vector((0.20961856290382183, 0.9777832367586061))
flat_zs = []
for v in me.vertices:
    w = mw @ v.co
    u = w.x*U.x + w.y*U.y; vv = w.x*V.x + w.y*V.y
    if 15 <= u <= 35 and 20 <= vv <= 45 and w.z > 147.5:
        flat_zs.append(w.z)
flat_zs.sort()
print(f"Flat roof Z (n={len(flat_zs)}): min={flat_zs[0]:.3f} med={flat_zs[len(flat_zs)//2]:.3f} max={flat_zs[-1]:.3f}")

# Check roofc or other color attributes on flat & slope faces
for a in me.attributes:
    if a.data_type in ("FLOAT_COLOR", "BYTE_COLOR", "FLOAT") and a.domain in ("POINT", "CORNER", "FACE"):
        vals = []
        for i in range(min(200, len(a.data))):
            d = a.data[i]
            vals.append(tuple(round(x,3) for x in d.color) if hasattr(d, "color") else round(d.value, 3))
        print(f"  attr {a.name} ({a.domain}, {a.data_type}): sample={vals[:3]}")

# Check exact east-wing south eave and east eave of Life Hall roof (LiDAR) near x=38..50, y=20..38
print("\n=== East-wing corner boundary (x=38..52, y=20..35, z<145.6) ===")
pts = []
for v in me.vertices:
    w = mw @ v.co
    if 38 <= w.x <= 52 and 20 <= w.y <= 35 and w.z < 145.6:
        pts.append((w.x, w.y, w.z))
if pts:
    for label, fn in [("min_x", lambda p: p[0]), ("max_x", lambda p: -p[0]), ("min_y", lambda p: p[1]), ("max_y", lambda p: -p[1])]:
        b = min(pts, key=fn)
        print(f"  {label}: ({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f})")

# Check south eave near x=20..35, y=4..10, z<145.6
print("\n=== South eave near WS281 (x=20..35, y=4..10, z<145.6) ===")
pts2 = []
for v in me.vertices:
    w = mw @ v.co
    if 20 <= w.x <= 35 and 4 <= w.y <= 10 and w.z < 145.6:
        pts2.append((w.x, w.y, w.z))
if pts2:
    for label, fn in [("min_x", lambda p: p[0]), ("max_x", lambda p: -p[0]), ("min_y", lambda p: p[1]), ("max_y", lambda p: -p[1])]:
        b = min(pts2, key=fn)
        print(f"  {label}: ({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f})")
