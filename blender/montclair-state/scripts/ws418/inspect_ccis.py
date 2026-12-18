import bpy, mathutils
from collections import Counter

X0, X1 = 0.0, 48.0
Y0, Y1 = 185.0, 252.0

print("=== ALL MESH OBJECTS IN CCIS BBOX ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    pts = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
    by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
    bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)
    if bx1 >= X0 and bx0 <= X1 and by1 >= Y0 and by0 <= Y1:
        if bx1 - bx0 < 120 and by1 - by0 < 120:
            mats = [m.name if m else None for m in o.data.materials]
            print(f"  {o.name}: v={len(o.data.vertices)} f={len(o.data.polygons)} x=[{bx0:.2f},{bx1:.2f}] y=[{by0:.2f},{by1:.2f}] z=[{bz0:.2f},{bz1:.2f}] mats={mats}")

print("\n=== CCIS ROOF (LiDAR) DETAILS ===")
ob = bpy.data.objects.get("Center for Computing and Information Science roof (LiDAR)")
if ob:
    me = ob.data
    print("materials:", [m.name if m else None for m in me.materials])
    print("attributes:", [(a.name, a.domain, a.data_type) for a in me.attributes])
    mc = Counter(p.material_index for p in me.polygons)
    print("mat_counts:", dict(mc))
    for mi in sorted(mc):
        zs = [p.center.z for p in me.polygons if p.material_index == mi]
        xs = [p.center.x for p in me.polygons if p.material_index == mi]
        ys = [p.center.y for p in me.polygons if p.material_index == mi]
        print(f"  mat {mi} ({me.materials[mi].name if mi < len(me.materials) and me.materials[mi] else None}): n={mc[mi]} x=[{min(xs):.2f},{max(xs):.2f}] y=[{min(ys):.2f},{max(ys):.2f}] z=[{min(zs):.2f},{max(zs):.2f}]")

# Also check what that floating red triangle near Schmitt NE / CCIS SW is!
print("\n=== SMALL OBJECTS WITH z < 146 NEAR CCIS SOUTH / WEST (x=0..35, y=180..215) ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    pts = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
    by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
    bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)
    if bx1 >= 0 and bx0 <= 35 and by1 >= 180 and by0 <= 215 and bz0 < 146:
        if bx1 - bx0 < 80 and by1 - by0 < 80:
            print(f"  {o.name}: f={len(o.data.polygons)} x=[{bx0:.2f},{bx1:.2f}] y=[{by0:.2f},{by1:.2f}] z=[{bz0:.2f},{bz1:.2f}]")
