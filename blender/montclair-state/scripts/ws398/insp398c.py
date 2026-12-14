# ws398 insp398c: campus-wide stats for every scanned roof mesh ("... roof (LiDAR)"): faces, material use, height levels, step-wall share.
import bpy, json, os
from collections import Counter
out={}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.endswith('(LiDAR)') or 'roof' not in o.name: continue
    me=o.data; mw=o.matrix_world
    mats=[m.name if m else None for m in me.materials]
    zs=Counter(); vert=0; area_v=0; area_h=0; slope=0; area_s=0
    for p in me.polygons:
        n=(mw.to_3x3()@p.normal).normalized(); a=p.area
        if abs(n.z)<0.2: vert+=1; area_v+=a
        elif abs(n.z)>0.98: area_h+=a; zs[round((mw@p.center).z,1)]+=a
        else: slope+=1; area_s+=a
    top=sorted(zs.items(),key=lambda kv:-kv[1])[:6]
    xs=[(mw@v.co) for v in me.vertices]
    out[o.name]={'faces':len(me.polygons),'mats':mats,'vert_faces':vert,'area_vert':round(area_v),'area_flat':round(area_h),'area_slope':round(area_s),'slope_faces':slope,
      'levels':[(z,round(a)) for z,a in top],'hidden':o.hide_render,'cx':round(sum(v.x for v in xs)/len(xs)),'cy':round(sum(v.y for v in xs)/len(xs))}
    print('INSP398C',o.name,json.dumps(out[o.name]),flush=True)
json.dump(out,open('/workspace/ws398tmp/roofs398.json','w'),indent=0)
import sys; sys.stdout.flush(); os._exit(0)
