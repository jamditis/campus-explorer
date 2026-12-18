import bpy, math
from mathutils import Vector
import numpy as np

U_ax = np.array([0.918198, -0.396123])
V_ax = np.array([0.396123,  0.918198])

def uv(v):
    return float(v.x*U_ax[0] + v.y*U_ax[1]), float(v.x*V_ax[0] + v.y*V_ax[1]), float(v.z)

# 1. Check the north and east parts of Schmitt Hall roof (LiDAR) boundary loop
ob = bpy.data.objects["Schmitt Hall roof (LiDAR)"]
me = ob.data; mw = ob.matrix_world
from collections import Counter
e_m0 = Counter()
for p in me.polygons:
    if p.material_index != 0: continue
    vs = list(p.vertices)
    for i in range(len(vs)):
        a, b = vs[i], vs[(i+1)%len(vs)]
        e_m0[(min(a,b), max(a,b))] += 1
b_edges = [e for e, c in e_m0.items() if c == 1]
adj = {}
for a, b in b_edges:
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)
# trace loop
start = next(iter(adj))
loop = [start]; vis = {start}; cur = start
while True:
    nxts = [x for x in adj[cur] if x not in vis]
    if not nxts: break
    cur = nxts[0]; vis.add(cur); loop.append(cur)

# Compress collinear points to get exact corner polygon!
pts = [uv(mw @ me.vertices[i].co) for i in loop]
corners = []
n = len(pts)
for i in range(n):
    p0 = np.array(pts[(i-1)%n][:2])
    p1 = np.array(pts[i][:2])
    p2 = np.array(pts[(i+1)%n][:2])
    d1 = p1 - p0; d2 = p2 - p1
    l1 = np.linalg.norm(d1); l2 = np.linalg.norm(d2)
    if l1 < 1e-4 or l2 < 1e-4: continue
    cos_a = np.dot(d1, d2) / (l1 * l2)
    if cos_a < 0.995: # corner!
        corners.append((i, loop[i], pts[i]))

print(f"=== OUTER EAVE CORNERS ({len(corners)} corners) ===")
for idx, vi, (u, v, z) in corners:
    print(f"  [{idx:3d}] vi={vi:4d}: u={u:7.3f}  v={v:7.3f}  z={z:7.3f}")

# 2. Check Schmitt Hall hip + ridge cap tiles
rc = bpy.data.objects.get("Schmitt Hall hip + ridge cap tiles")
if rc:
    me_rc = rc.data; mw_rc = rc.matrix_world
    print(f"\n=== hip + ridge cap tiles: V={len(me_rc.vertices)} F={len(me_rc.polygons)} ===")
    # Group connected components
    e_adj = {}
    for p in me_rc.polygons:
        vs = list(p.vertices)
        for i in range(len(vs)):
            a, b = vs[i], vs[(i+1)%len(vs)]
            e_adj.setdefault(a, set()).add(b)
            e_adj.setdefault(b, set()).add(a)
    seen = set(); comps = []
    for vi in range(len(me_rc.vertices)):
        if vi in seen: continue
        st = [vi]; seen.add(vi); comp = []
        while st:
            x = st.pop(); comp.append(x)
            for y in e_adj.get(x, ()):
                if y not in seen: seen.add(y); st.append(y)
        coords = [uv(mw_rc @ me_rc.vertices[x].co) for x in comp]
        us = [c[0] for c in coords]; vs = [c[1] for c in coords]; zs = [c[2] for c in coords]
        comps.append((len(comp), min(us), max(us), min(vs), max(vs), min(zs), max(zs)))
    print(f"  {len(comps)} connected components:")
    for ci, c in enumerate(sorted(comps, key=lambda x: x[3])):
        print(f"    comp[{ci:2d}]: V={c[0]:4d} u=[{c[1]:6.2f},{c[2]:6.2f}] v=[{c[3]:6.2f},{c[4]:6.2f}] z=[{c[5]:6.2f},{c[6]:6.2f}]")

# 3. Check OG_Schmitt_mansard_coping_cap structure
cp = bpy.data.objects.get("OG_Schmitt_mansard_coping_cap")
if cp:
    print(f"\n=== OG_Schmitt_mansard_coping_cap: V={len(cp.data.vertices)} F={len(cp.data.polygons)} mats={[m.name for m in cp.data.materials]} ===")
    print("  matrix_world:", cp.matrix_world)

# 4. Check Roof_hvac / Roof_vent / Roof_pent sitting on Schmitt roof
print("\n=== ROOFTOP ITEMS ON SCHMITT (u -75..-53, v 105..175, z 150..156) ===")
for name in ["Roof_hvac (DSM boxes, positions UNVERIFIED)", "Roof_vent", "Roof_pent (DSM boxes, positions UNVERIFIED)", "el roof exhaust fan hoods (generic, UNVERIFIED type)"]:
    o = bpy.data.objects.get(name)
    if not o: continue
    m = o.data; w = o.matrix_world
    hit = 0
    for p in m.polygons:
        c = uv(w @ p.center)
        if -76 <= c[0] <= -52 and 100 <= c[1] <= 176 and 150 <= c[2] <= 156:
            hit += 1
    if hit: print(f"  {name}: {hit} polys on Schmitt roof")
