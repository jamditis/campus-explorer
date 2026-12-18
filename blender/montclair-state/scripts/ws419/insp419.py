import bpy, bmesh, math
from mathutils import Vector

obj = bpy.data.objects["Susan A. Cole Hall roof (LiDAR)"]
me = obj.data
mw = obj.matrix_world

walls = bpy.data.objects["Susan A. Cole Hall walls"]
wbm = bmesh.new()
wbm.from_mesh(walls.data)
wbm.transform(walls.matrix_world)
sx = sy = 0.0
for e in wbm.edges:
    d = e.verts[1].co - e.verts[0].co
    if abs(d.z) < 0.05 and d.xy.length > 2.0:
        ang = math.atan2(d.y, d.x)
        ang4 = ang * 4.0
        sx += d.xy.length * math.cos(ang4)
        sy += d.xy.length * math.sin(ang4)
theta = math.atan2(sy, sx) / 4.0
print(f"Exact axis theta = {math.degrees(theta):.4f} deg")

U = Vector((math.cos(theta), math.sin(theta)))
V = Vector((-math.sin(theta), math.cos(theta)))
O = Vector((-114.0, -98.0))

def to_uv(p):
    d = Vector((p.x - O.x, p.y - O.y))
    return d.dot(U), d.dot(V)

top_edges = []
for e in wbm.edges:
    p0, p1 = e.verts[0].co, e.verts[1].co
    if p0.z > 142.0 and p1.z > 142.0 and abs(p0.z - p1.z) < 0.1:
        u0, v0 = to_uv(p0); u1, v1 = to_uv(p1)
        L = math.hypot(u1-u0, v1-v0)
        if L > 0.5:
            top_edges.append((round(u0,2), round(v0,2), round(u1,2), round(v1,2), round(L,2), round(p0.z,3)))
print("Wall top edges (u0,v0 -> u1,v1, L, z):")
for te in sorted(top_edges):
    print(" ", te)
wbm.free()

bm = bmesh.new()
bm.from_mesh(me)
bm.transform(mw)

m0_b_edges = [e for e in bm.edges if sum(1 for f in e.link_faces if f.material_index == 0) == 1]
adj = {}
for e in m0_b_edges:
    a, b = e.verts[0], e.verts[1]
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)

visited = set()
loops = []
for v in adj:
    if v in visited: continue
    loop = []
    cur, prev = v, None
    while cur not in visited:
        visited.add(cur)
        loop.append(cur)
        nxts = [n for n in adj[cur] if n != prev]
        if not nxts: break
        prev, cur = cur, nxts[0]
    loops.append(loop)

print(f"\nMat-0 boundary loops: {len(loops)}")
for i, lp in enumerate(loops):
    uvs = [to_uv(v.co) for v in lp]
    zs = [v.co.z for v in lp]
    print(f"  Loop {i}: {len(lp)} verts, u=[{min(u for u,v in uvs):.2f},{max(u for u,v in uvs):.2f}], v=[{min(v for u,v in uvs):.2f},{max(v for u,v in uvs):.2f}], z=[{min(zs):.3f},{max(zs):.3f}]")
    c_pts = []
    n = len(lp)
    for k in range(n):
        p_prev = Vector(uvs[(k-1)%n])
        p_cur = Vector(uvs[k])
        p_next = Vector(uvs[(k+1)%n])
        d1 = p_cur - p_prev; d2 = p_next - p_cur
        if d1.length > 0.05 and d2.length > 0.05:
            ang = math.degrees(d1.angle(d2))
            if ang > 25:
                c_pts.append((round(p_cur.x, 3), round(p_cur.y, 3), round(lp[k].co.z, 3)))
    print(f"  Loop {i} corners ({len(c_pts)}):")
    for cp in c_pts:
        print("   ", cp)

grid = {}
for v in bm.verts:
    if any(f.material_index == 0 for f in v.link_faces):
        u, vv = to_uv(v.co)
        gu = int(round(u / 2.0)) * 2
        gv = int(round(vv / 2.0)) * 2
        grid[(gu, gv)] = max(grid.get((gu, gv), -999), v.co.z)

print("\n=== LIDAR ROOF HEIGHT MAP (z - 142, 2m grid, V top-to-bottom) ===")
print("v\\u " + "".join(f"{(u//10)%10 if u%10==0 else ' '}" for u in range(-54, 56, 2)))
for gv in range(28, -32, -2):
    row2 = f"{gv:3d} " + "".join(
        (str(min(9, max(0, int(round(grid[(gu, gv)] - 142.0))))) if (gu, gv) in grid else ".")
        for gu in range(-54, 56, 2)
    )
    print(row2)

rc = me.attributes.get("roofc")
if rc:
    cols = [tuple(round(c, 3) for c in rc.data[i].color) for i in range(min(500, len(rc.data)))]
    avg = [round(sum(c[j] for c in cols)/len(cols), 3) for j in range(4)]
    mn = [round(min(c[j] for c in cols), 3) for j in range(4)]
    mx = [round(max(c[j] for c in cols), 3) for j in range(4)]
    print(f"\nroofc stats: avg={avg} min={mn} max={mx}")

print("\n=== RELATED OBJECTS IN (U, V, Z) ===")
for name in [
    "TZ_Cole_north_addition_UNVERIFIED",
    "Cole Hall south Mission gable (top MEASURED 151.57; outline UNV",
    "TW_Cole_roof_towers_UNVERIFIED",
    "WS307_Cole_wing_cupola_E_octagon_PH04_UNVERIFIED",
    "WS307_Cole_wing_cupola_W_octagon_PH04_UNVERIFIED",
    "Susan A. Cole Hall hip + ridge cap tiles",
    "Susan A. Cole Hall eave soffit + fascia + rafter tails",
    "Susan A. Cole Hall barrel tile eave course",
]:
    o = bpy.data.objects.get(name)
    if not o: continue
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    uvs = [to_uv(p) for p in pts]
    zs = [p.z for p in pts]
    print(f"  {name[:48]}: u=[{min(u for u,v in uvs):.2f},{max(u for u,v in uvs):.2f}] v=[{min(v for u,v in uvs):.2f},{max(v for u,v in uvs):.2f}] z=[{min(zs):.2f},{max(zs):.2f}]")

bm.free()
