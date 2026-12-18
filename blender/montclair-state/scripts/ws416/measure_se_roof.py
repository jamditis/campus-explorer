import bpy, mathutils

ro = bpy.data.objects["Life Hall roof (LiDAR)"]
mw = ro.matrix_world
me = ro.data

# 1. Sample average roofc on Life Hall flat membrane near u=20..35, v=20..45
rc = me.attributes.get("roofc")
cols = []
for i, v in enumerate(me.vertices):
    w = mw @ v.co
    if 20 <= w.x <= 45 and 15 <= w.y <= 45 and w.z > 147.6:
        c = rc.data[i].color
        cols.append((c[0], c[1], c[2], c[3]))
if cols:
    avg = [sum(c[k] for c in cols)/len(cols) for k in range(4)]
    print(f"Avg flat roofc (n={len(cols)}): ({avg[0]:.4f}, {avg[1]:.4f}, {avg[2]:.4f}, {avg[3]:.4f})")

# 2. Check exact eave line of Life Hall roof along south edge (x=20..34, y=4..10) and east-wing south edge (x=40..48, y=22..27) and east edge (x=46..52, y=23..42)
print("\n=== South eave verts (z < 145.45, x=24..34, y=4..10) ===")
se = sorted([(mw @ v.co) for v in me.vertices if 24 <= (mw@v.co).x <= 34 and 4 <= (mw@v.co).y <= 10 and (mw@v.co).z < 145.45], key=lambda v: v.x)
for v in se[::max(1, len(se)//8)] + (se[-1:] if se else []):
    print(f"  ({v.x:.2f}, {v.y:.2f}, {v.z:.2f})")

print("\n=== East-wing south eave verts (z < 145.45, x=40..48, y=22..27) ===")
ew_s = sorted([(mw @ v.co) for v in me.vertices if 40 <= (mw@v.co).x <= 48 and 22 <= (mw@v.co).y <= 27 and (mw@v.co).z < 145.45], key=lambda v: v.x)
for v in ew_s[::max(1, len(ew_s)//8)] + (ew_s[-1:] if ew_s else []):
    print(f"  ({v.x:.2f}, {v.y:.2f}, {v.z:.2f})")

print("\n=== East-wing east eave verts (z < 145.45, x=46..52, y=23..42) ===")
ew_e = sorted([(mw @ v.co) for v in me.vertices if 46 <= (mw@v.co).x <= 52 and 23 <= (mw@v.co).y <= 42 and (mw@v.co).z < 145.45], key=lambda v: v.y)
for v in ew_e[::max(1, len(ew_e)//8)] + (ew_e[-1:] if ew_e else []):
    print(f"  ({v.x:.2f}, {v.y:.2f}, {v.z:.2f})")

# 3. Check exact top-of-slope (where z hits 147.74) on the east wing (y=36..42) and south edge (x=22..28)
print("\n=== Slope top on east wing at y=38..40 ===")
etop = sorted([(mw @ v.co) for v in me.vertices if 42 <= (mw@v.co).x <= 52 and 38 <= (mw@v.co).y <= 40], key=lambda v: v.x)
for v in etop[::max(1, len(etop)//10)]:
    print(f"  ({v.x:.2f}, {v.y:.2f}, {v.z:.2f})")

print("\n=== Slope top on south edge at x=24..26 ===")
stop = sorted([(mw @ v.co) for v in me.vertices if 24 <= (mw@v.co).x <= 26 and 6 <= (mw@v.co).y <= 16], key=lambda v: v.y)
for v in stop[::max(1, len(stop)//10)]:
    print(f"  ({v.x:.2f}, {v.y:.2f}, {v.z:.2f})")
