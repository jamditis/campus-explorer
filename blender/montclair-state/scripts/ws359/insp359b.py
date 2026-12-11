# ws359 insp359b: what crosses the new arch at the old head line (v 16.6-18.95, z 154.0-154.35, u 16.85-17.35), on ws359a: per object/material, z range
import bpy, collections
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.startswith('WS359'): continue
    mw=o.matrix_world; bb=[mw@Vector(c) for c in o.bound_box]
    if max(b.z for b in bb)<154.0 or min(b.z for b in bb)>154.35: continue
    cx=sum(b.x for b in bb)/8; cy=sum(b.y for b in bb)/8
    if abs(cx-15)>150 or abs(cy-200)>150: continue
    d=collections.defaultdict(list)
    for p in o.data.polygons:
        vs=[uvz(mw@o.data.vertices[i].co) for i in p.vertices]
        if any(16.85<u<17.35 and 16.6<v<18.95 and 154.0<z<154.35 for u,v,z in vs):
            mn=o.data.materials[p.material_index].name if o.data.materials and o.data.materials[p.material_index] else '-'
            d[mn].append(vs)
    for mn,l in d.items():
        zs=[z for f in l for u,v,z in f]; us=[u for f in l for u,v,z in f]; vv=[v for f in l for u,v,z in f]
        print(o.name[:55],'|',mn,'faces',len(l),'z %.2f..%.2f u %.2f..%.2f v %.2f..%.2f'%(min(zs),max(zs),min(us),max(us),min(vv),max(vv)))
