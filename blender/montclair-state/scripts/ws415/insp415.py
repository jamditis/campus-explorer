import bpy
from mathutils import Vector

deps = bpy.context.evaluated_depsgraph_get()

def inspect_box(title, x0, x1, y0, y1):
    print(f"=== {title} (x {x0}..{x1}, y {y0}..{y1}) ===")
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.hide_viewport or obj.hide_render:
            continue
        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
            continue
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        in_zs = []
        steep = 0
        polys = 0
        for p in me.polygons:
            c = obj.matrix_world @ p.center
            if x0 <= c.x <= x1 and y0 <= c.y <= y1:
                polys += 1
                in_zs.append(c.z)
                n = (obj.matrix_world.to_3x3() @ p.normal).normalized()
                if abs(n.z) < 0.85:
                    steep += 1
        ev.to_mesh_clear()
        if polys > 0:
            mats = [m.name if m else None for m in obj.data.materials]
            print(f"  {obj.name}: polys={polys}, steep(|nz|<0.85)={steep}, z=[{min(in_zs):.2f}, {max(in_zs):.2f}], mean={sum(in_zs)/len(in_zs):.2f}, mods={[m.name for m in obj.modifiers]}, mats={mats[:3]}")

inspect_box("WEST COURT (between Speech & Memorial)", 50, 88, 106, 138)
inspect_box("EAST LAWN (in front of Speech/Memorial)", 88, 130, 98, 148)
