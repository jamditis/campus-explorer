import bpy, bmesh, math
from mathutils import Vector

obj = bpy.data.objects["Susan A. Cole Hall roof (LiDAR)"]
me = obj.data
mw = obj.matrix_world

bm = bmesh.new()
bm.from_mesh(me)
bm.transform(mw)

# Get boundary loop of mat 0
m0_b_edges = [e for e in bm.edges if sum(1 for f in e.link_faces if f.material_index == 0) == 1]
adj = {}
for e in m0_b_edges:
    a, b = e.verts[0], e.verts[1]
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)

v0 = next(iter(adj))
loop = []
cur, prev = v0, None
visited = set()
while cur not in visited:
    visited.add(cur)
    loop.append(cur.co.copy())
    nxts = [n for n in adj[cur] if n != prev]
    if not nxts: break
    prev, cur = cur, nxts[0]

# Compute exact angle from loop edges
sx = sy = 0.0
n = len(loop)
for i in range(n):
    d = loop[(i+1)%n] - loop[i]
    L = d.xy.length
    if L > 0.2:
        ang4 = math.atan2(d.y, d.x) * 4.0
        sx += L * math.cos(ang4)
        sy += L * math.sin(ang4)
theta = math.atan2(sy, sx) / 4.0
print(f"Exact roof axis theta = {math.degrees(theta):.4f} deg")

U = Vector((math.cos(theta), math.sin(theta)))
V = Vector((-math.sin(theta), math.cos(theta)))
O = Vector((-114.0, -98.0))

def to_uv(p):
    d = Vector((p.x - O.x, p.y - O.y))
    return d.dot(U), d.dot(V)

# Extract corners in (u, v)
uvs = [to_uv(p) for p in loop]
corners = []
for i in range(n):
    p_prev = Vector(uvs[(i-1)%n])
    p_cur = Vector(uvs[i])
    p_next = Vector(uvs[(i+1)%n])
    d1 = p_cur - p_prev; d2 = p_next - p_cur
    if d1.length > 0.05 and d2.length > 0.05:
        if math.degrees(d1.angle(d2)) > 25:
            corners.append((round(p_cur.x, 3), round(p_cur.y, 3), round(loop[i].z, 3)))

print(f"\nCorners in building (U, V) ({len(corners)}):")
for idx, c in enumerate(corners):
    print(f"  {idx:2d}: u={c[0]:7.3f}  v={c[1]:7.3f}  z={c[2]:.3f}")

# Print height map in rotated (U, V) at 2m resolution
grid = {}
for v in bm.verts:
    if any(f.material_index == 0 for f in v.link_faces):
        u, vv = to_uv(v.co)
        gu = int(round(u / 2.0)) * 2
        gv = int(round(vv / 2.0)) * 2
        grid[(gu, gv)] = max(grid.get((gu, gv), -999), v.co.z)

u_min = min(k[0] for k in grid); u_max = max(k[0] for k in grid)
v_min = min(k[1] for k in grid); v_max = max(k[1] for k in grid)
print(f"\n=== BUILDING-ALIGNED LIDAR HEIGHT MAP (round(z-142.9), 2m grid) u=[{u_min},{u_max}] v=[{v_min},{v_max}] ===")
for gv in range(v_max, v_min - 1, -2):
    row = f"{gv:3d} " + "".join(
        (str(min(9, max(0, int(round(grid[(gu, gv)] - 142.9))))) if (gu, gv) in grid else ".")
        for gu in range(u_min, u_max + 1, 2)
    )
    print(row)

# Sample peak z along main spine (v near 0..10), west wing (u near -48..-36), east wing (u near 40..50)
def max_z_in(u0, u1, v0, v1):
    zs = [v.co.z for v in bm.verts if any(f.material_index == 0 for f in v.link_faces)
          and u0 <= to_uv(v.co)[0] <= u1 and v0 <= to_uv(v.co)[1] <= v1]
    return (round(max(zs), 3), round(sum(zs)/len(zs), 3), len(zs)) if zs else None

print("\nPeak z in key zones:")
print("  Main spine (u=-35..35, v=-2..10):", max_z_in(-35, 35, -2, 10))
print("  West wing N (u=-52..-35, v=0..25):", max_z_in(-52, -35, 0, 25))
print("  West wing S (u=-52..-35, v=-25..0):", max_z_in(-52, -35, -25, 0))
print("  East wing N (u=35..54, v=0..25):", max_z_in(35, 54, 0, 25))
print("  East wing S (u=35..54, v=-25..0):", max_z_in(35, 54, -25, 0))

# Also check exact peak v along main spine for several u slices
print("\nMain spine ridge profile (u -> v_peak, z_peak):")
for u_c in range(-44, 48, 4):
    pts = [(to_uv(v.co)[1], v.co.z) for v in bm.verts if any(f.material_index == 0 for f in v.link_faces)
           and abs(to_uv(v.co)[0] - u_c) < 1.5 and -8 <= to_uv(v.co)[1] <= 18]
    if pts:
        vp, zp = max(pts, key=lambda x: x[1])
        print(f"  u={u_c:3d}: v_peak={vp:6.2f}, z_peak={zp:.3f}")

# Check related objects in rotated (U, V, Z)
print("\n=== RELATED OBJECTS IN ROTATED (U, V, Z) ===")
for name in [
    "TZ_Cole_north_addition_UNVERIFIED",
    "Cole Hall south Mission gable (top MEASURED 151.57; outline UNV",
    "TW_Cole_roof_towers_UNVERIFIED",
    "WS307_Cole_wing_cupola_E_octagon_PH04_UNVERIFIED",
    "WS307_Cole_wing_cupola_W_octagon_PH04_UNVERIFIED",
]:
    o = bpy.data.objects.get(name)
    if not o: continue
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    uvs2 = [to_uv(p) for p in pts]
    zs2 = [p.z for p in pts]
    print(f"  {name[:48]}: u=[{min(u for u,v in uvs2):.2f},{max(u for u,v in uvs2):.2f}] v=[{min(v for u,v in uvs2):.2f},{max(v for u,v in uvs2):.2f}] z=[{min(zs2):.2f},{max(zs2):.2f}]")

bm.free()
