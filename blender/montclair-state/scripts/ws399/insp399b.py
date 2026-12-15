# ws399 insp399b (read-only): dump Morehead Hall and Life Hall roof meshes (world coords) to /workspace/ws399tmp/rims399.json
import bpy, json, os
out={}
for n in ['Morehead Hall roof (LiDAR)','Life Hall roof (LiDAR)']:
    o=bpy.data.objects[n]; mw=o.matrix_world
    out[n]={'mats':[m.name if m else None for m in o.data.materials],'v':[list(mw@v.co) for v in o.data.vertices],'f':[[list(p.vertices),p.material_index] for p in o.data.polygons],'users':o.data.users,'mods':[m.name for m in o.modifiers],'mw_identity':[list(r) for r in mw]}
    print('INSP399B',n,len(o.data.vertices),len(o.data.polygons),out[n]['mats'],out[n]['mods'],flush=True)
json.dump(out,open('/workspace/ws399tmp/rims399.json','w'))
import sys; sys.stdout.flush(); os._exit(0)
