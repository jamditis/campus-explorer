import bpy, mathutils

print("=== LIFE HALL OBJECTS ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    n = o.name.lower()
    if "life" in n:
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        polys = len(o.data.polygons) if o.type == "MESH" else 0
        mats = [m.name for m in o.data.materials if m] if o.type == "MESH" else []
        print(f"{o.name} | {o.type} | polys={polys} | x={min(xs):.1f}..{max(xs):.1f} y={min(ys):.1f}..{max(ys):.1f} z={min(zs):.1f}..{max(zs):.1f} | hr={o.hide_render} | mats={mats[:3]}")

# Check Life Hall roof (LiDAR) coverage in the hole region (x 20..60, y 0..60)
roof = bpy.data.objects.get("Life Hall roof (LiDAR)")
walls = bpy.data.objects.get("Life Hall walls")
if roof and walls:
    print("\n=== LIFE HALL WALLS & ROOF GRID (x 15..60, y 0..70, step 5m) ===")
    # Project roof and wall poly centers onto 5m grid
    r_cells = set()
    w_cells = set()
    for p in roof.data.polygons:
        c = roof.matrix_world @ p.center
        r_cells.add((int(c.x // 5) * 5, int(c.y // 5) * 5))
    for p in walls.data.polygons:
        c = walls.matrix_world @ p.center
        w_cells.add((int(c.x // 5) * 5, int(c.y // 5) * 5))
    for y in range(65, -5, -5):
        row = f"y={y:3d}: "
        for x in range(0, 65, 5):
            r = (x, y) in r_cells
            w = (x, y) in w_cells
            row += "B" if (r and w) else ("R" if r else ("W" if w else "."))
        print(row)
