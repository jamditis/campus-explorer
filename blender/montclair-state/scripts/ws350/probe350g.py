# ws350 read-only: material of the top face at the dark patch points; sun light direction
import bpy
from mathutils import Vector
o=next(o for o in bpy.data.objects if o.name.startswith('WS113_terrain_fan_fill'))
dg=bpy.context.evaluated_depsgraph_get()
for m in o.modifiers: m.show_viewport=m.show_render
dg.update(); oe=o.evaluated_get(dg)
for x,y in [(-230.9,-248.68),(-230.6,-248.3),(-230.3,-247.9),(-231.9,-248.7),(-233.0,-248.0),(-236,-247.5)]:
    ok,loc,nor,idx=oe.ray_cast(Vector((x,y,200)),Vector((0,0,-1)))
    me=oe.data; print('MAT',x,y,ok,round(loc.z,3),me.materials[me.polygons[idx].material_index].name if ok else None)
for l in bpy.data.objects:
    if l.type=='LIGHT' and l.name.endswith('GOLDEN'): print('SUN',l.name,tuple(round(a,3) for a in (l.matrix_world.to_3x3()@Vector((0,0,-1)))))
