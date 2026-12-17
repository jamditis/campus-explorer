# ws400 insp400a (read-only): list Morehead Hall objects and dump walls/roof/parapet meshes (world coords) to /workspace/ws400tmp/mh400.json
import bpy, json, os
out={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=o.name.lower()
    if 'morehead' in n:
        mw=o.matrix_world; me=o.data
        bb=[mw@__import__('mathutils').Vector(c) for c in o.bound_box]
        xs=[b.x for b in bb]; ys=[b.y for b in bb]; zs=[b.z for b in bb]
        print('INSP400A',repr(o.name),len(me.vertices),len(me.polygons),[m.name if m else None for m in me.materials],[m.name for m in o.modifiers],'users',me.users,'bb %.1f %.1f %.1f %.1f %.2f %.2f'%(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)),'props',list(o.keys())[:12],flush=True)
        if len(me.vertices)<60000:
            out[o.name]={'v':[list(mw@v.co) for v in me.vertices],'f':[[list(p.vertices),p.material_index] for p in me.polygons],'mats':[m.name if m else None for m in me.materials]}
json.dump(out,open('/workspace/ws400tmp/mh400.json','w'))
import sys; sys.stdout.flush(); os._exit(0)
