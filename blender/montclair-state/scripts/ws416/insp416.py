import bpy, mathutils

print("=== CCOM / SCM / MEDIA OBJECTS ===")
ccom_boxes = []
for o in bpy.data.objects:
    n = o.name.lower()
    if any(k in n for k in ["comm", "ccom", "scm", "media"]):
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        polys = len(o.data.polygons) if o.type == "MESH" else 0
        mats = [m.name for m in o.data.materials if m] if o.type == "MESH" else []
        print(f"{o.name} | {o.type} | polys={polys} | x={min(xs):.1f}..{max(xs):.1f} y={min(ys):.1f}..{max(ys):.1f} z={min(zs):.1f}..{max(zs):.1f} | hr={o.hide_render} | mats={mats[:4]}")
        ccom_boxes.append((min(xs), max(xs), min(ys), max(ys)))

if ccom_boxes:
    x0 = min(b[0] for b in ccom_boxes) - 5
    x1 = max(b[1] for b in ccom_boxes) + 5
    y0 = min(b[2] for b in ccom_boxes) - 5
    y1 = max(b[3] for b in ccom_boxes) + 5
    print(f"\n=== OTHER MESHES OVERLAPPING CCOM x={x0:.1f}..{x1:.1f} y={y0:.1f}..{y1:.1f} (z>125, span<250) ===")
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        n = o.name.lower()
        if any(k in n for k in ["comm", "ccom", "scm", "media"]):
            continue
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        if max(xs) >= x0 and min(xs) <= x1 and max(ys) >= y0 and min(ys) <= y1 and max(zs) > 125 and (max(xs)-min(xs)) < 250:
            mats = [m.name for m in o.data.materials if m]
            print(f"{o.name} | polys={len(o.data.polygons)} | x={min(xs):.1f}..{max(xs):.1f} y={min(ys):.1f}..{max(ys):.1f} z={min(zs):.1f}..{max(zs):.1f} | mats={mats[:3]}")
