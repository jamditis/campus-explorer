import bpy
from mathutils import Vector
F='/workspace/nj-scenes/montclair-state/montclair_state_ws340b.blend'
with bpy.data.libraries.load(F) as (a,b): b.objects=[n for n in a.objects if 'CAM' not in n]
res=[]
for o in b.objects:
    if o.type!='MESH' or o.hide_render: continue
    tb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(p.x for p in tb)<-90 or min(p.x for p in tb)>-82 or max(p.y for p in tb)<-82 or min(p.y for p in tb)>-66 or max(p.z for p in tb)<134: continue
    mw=o.matrix_world; n3=mw.to_3x3(); k=0; xs=[]
    for f in o.data.polygons:
        c=mw@f.center
        if -90<c.x<-82 and -82<c.y<-66 and 133<c.z<144:
            nn=(n3@f.normal).normalized()
            if nn.x<-0.7: k+=1; xs.append(round(c.x,1))
    if k: print('W',o.name[:60],k,min(xs),max(xs),[m.name[:20] for m in o.data.materials if m][:4])
