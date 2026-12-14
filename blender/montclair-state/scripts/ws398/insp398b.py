# ws398 insp398b: dump Memorial Auditorium roof/walls/coping meshes (world coords, faces, materials, modifiers) to /workspace/ws398tmp/ma398.json
import bpy, json, os
out={}
for n in ['Memorial Auditorium roof (LiDAR)','Memorial Auditorium walls','el coping strips Memorial Auditorium (generic, UNVERIFIED profi']:
    cands=[o for o in bpy.data.objects if o.name.startswith(n)]
    for o in cands:
        mw=o.matrix_world
        out[o.name]={'mats':[m.name if m else None for m in o.data.materials],'mods':[(m.name,m.type,m.show_render) for m in o.modifiers],
          'parent':o.parent.name if o.parent else None,'colls':[c.name for c in o.users_collection],'users':o.data.users,
          'v':[list(mw@v.co) for v in o.data.vertices],'f':[[list(p.vertices),p.material_index] for p in o.data.polygons]}
        print('INSP398B',o.name,len(o.data.vertices),len(o.data.polygons),out[o.name]['mats'],out[o.name]['mods'],out[o.name]['colls'],flush=True)
# other objects referencing Memorial in name
for o in bpy.data.objects:
    if 'Memorial' in o.name or 'Auditorium' in o.name: print('INSP398B obj',o.name,o.type,o.hide_render,flush=True)
json.dump(out,open('/workspace/ws398tmp/ma398.json','w'))
import sys; sys.stdout.flush(); os._exit(0)
