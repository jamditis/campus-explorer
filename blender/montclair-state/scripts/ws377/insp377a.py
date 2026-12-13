# ws377: objects with faces near the u 1.15 cheek foot / eave (u -1.5..1.3, v 55..58.5, z 151..155.5) in ws377b; per object uvz bbox of those faces
import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws377b.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b): b.objects=list(a.objects)
for o in b.objects:
    if o is None or o.type!='MESH' or o.hide_render: continue
    mw=o.matrix_world; vs=[uvz(mw@v.co) for v in o.data.vertices]
    hit=[]
    for f in o.data.polygons:
        q=[vs[i] for i in f.vertices]; c=[sum(x[k] for x in q)/len(q) for k in range(3)]
        if -1.5<c[0]<1.3 and 55<c[1]<58.5 and 151<c[2]<155.5: hit.append(q)
    if hit:
        fl=[x for q in hit for x in q]
        print('OBJ',o.name,len(hit),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(min(x[0] for x in fl),max(x[0] for x in fl),min(x[1] for x in fl),max(x[1] for x in fl),min(x[2] for x in fl),max(x[2] for x in fl)))
