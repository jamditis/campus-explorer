# ws401 insp401a (read-only): list Life Hall objects; dump small meshes (world coords) to /workspace/ws401tmp/lh401.json
import bpy, json, os
from mathutils import Vector
out={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=o.name.lower()
    if 'life hall' in n or 'life_hall' in n:
        mw=o.matrix_world; me=o.data
        bb=[mw@Vector(c) for c in o.bound_box]
        xs=[b.x for b in bb]; ys=[b.y for b in bb]; zs=[b.z for b in bb]
        print('INSP401A',repr(o.name),len(me.vertices),len(me.polygons),[m.name if m else None for m in me.materials],[m.name for m in o.modifiers],'users',me.users,'hide',o.hide_render,'bb %.1f %.1f %.1f %.1f %.2f %.2f'%(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)),flush=True)
        if len(me.vertices)<80000:
            out[o.name]={'v':[list(mw@v.co) for v in me.vertices],'f':[[list(p.vertices),p.material_index] for p in me.polygons],'mats':[m.name if m else None for m in me.materials]}
json.dump(out,open('/workspace/ws401tmp/lh401.json','w'))
import sys; sys.stdout.flush(); os._exit(0)
