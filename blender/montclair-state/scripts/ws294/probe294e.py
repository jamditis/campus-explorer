# ws294 probe (read only): every object (any name) with faces in x -334..-300, y -32..-14, z 121.3..124.7 (the deck's
# ground level at the SW corner, #257): name, face count, z span, materials and their blend/alpha
import bpy
from mathutils import Vector
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    if max(v.x for v in ws) < -334 or min(v.x for v in ws) > -300 or max(v.y for v in ws) < -32 or min(v.y for v in ws) > -14: continue
    if max(v.z for v in ws) < 121.3 or min(v.z for v in ws) > 124.7: continue
    mw = o.matrix_world; n = 0; zs = []; mats = set()
    for p in o.data.polygons:
        c = mw @ p.center
        if -334 <= c.x <= -300 and -32 <= c.y <= -14 and 121.3 <= c.z <= 124.7:
            n += 1; zs.append(c.z)
            m = o.material_slots[p.material_index].material if o.material_slots else None
            if m: mats.add((m.name[:30], getattr(m, 'blend_method', ''), round(m.diffuse_color[3], 2)))
    if n: print('P294E', repr(o.name[:50]), n, round(min(zs), 2), round(max(zs), 2), sorted(mats)[:4], flush=True)
