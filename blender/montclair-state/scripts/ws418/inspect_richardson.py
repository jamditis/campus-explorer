import bpy, mathutils

objs = []
for o in bpy.data.objects:
    if 'richardson' in o.name.lower() or 'rich' in o.name.lower():
        objs.append(o)

print(f"=== Named Richardson objects ({len(objs)}) ===")
xmin=ymin=zmin=1e9
xmax=ymax=zmax=-1e9
for o in sorted(objs, key=lambda x: x.name):
    if o.type == 'MESH':
        pts = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
        by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
        bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)
        xmin, xmax = min(xmin, bx0), max(xmax, bx1)
        ymin, ymax = min(ymin, by0), max(ymax, by1)
        zmin, zmax = min(zmin, bz0), max(zmax, bz1)
        mats = [m.name if m else None for m in o.data.materials]
        attrs = [a.name for a in o.data.attributes]
        mods = [(m.name, m.type) for m in o.modifiers]
        print(f"  {o.name}: v={len(o.data.vertices)} f={len(o.data.polygons)} x=[{bx0:.2f},{bx1:.2f}] y=[{by0:.2f},{by1:.2f}] z=[{bz0:.2f},{bz1:.2f}] mats={mats} mods={mods}")
        if 'roof' in o.name.lower():
            print(f"    attrs={attrs}")
            # material index breakdown
            from collections import Counter
            mc = Counter(p.material_index for p in o.data.polygons)
            print(f"    mat_counts={dict(mc)}")
    else:
        print(f"  {o.name}: type={o.type} loc={tuple(round(v,2) for v in o.location)}")

print(f"\nCombined Richardson bbox: x=[{xmin:.2f},{xmax:.2f}] y=[{ymin:.2f},{ymax:.2f}] z=[{zmin:.2f},{zmax:.2f}]")

# Also find ANY mesh object overlapping Richardson bbox (expanded by 3m) with z > 140
print("\n=== Other mesh objects overlapping Richardson bbox (zmax > 140) ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH' or o in objs:
        continue
    pts = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    bx0, bx1 = min(p.x for p in pts), max(p.x for p in pts)
    by0, by1 = min(p.y for p in pts), max(p.y for p in pts)
    bz0, bz1 = min(p.z for p in pts), max(p.z for p in pts)
    if bx1 >= xmin - 3 and bx0 <= xmax + 3 and by1 >= ymin - 3 and by0 <= ymax + 3 and bz1 > 140:
        if bx1 - bx0 < 200 and by1 - by0 < 200:
            mats = [m.name if m else None for m in o.data.materials]
            print(f"  {o.name}: v={len(o.data.vertices)} f={len(o.data.polygons)} x=[{bx0:.2f},{bx1:.2f}] y=[{by0:.2f},{by1:.2f}] z=[{bz0:.2f},{bz1:.2f}] mats={mats}")
