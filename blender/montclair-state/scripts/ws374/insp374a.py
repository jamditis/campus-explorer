import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if ('CCIS' in n or 'Computing' in n or 'QF_' in n or 'QE_' in n or n.startswith('WS36') or n.startswith('WS37'))]
sc=bpy.context.scene
for o in b.objects:
    if o: sc.collection.objects.link(o)
bpy.context.view_layer.update()
for o in sorted([o for o in b.objects if o and o.type=='MESH'],key=lambda o:o.name):
    mw=o.matrix_world; P=[uvz(mw@v.co) for v in o.data.vertices]
    if not P: continue
    us=[p[0] for p in P]; vs=[p[1] for p in P]; zs=[p[2] for p in P]
    if max(us)<-12 or min(us)>25 or max(vs)<15 or min(vs)>62: continue
    print('OBJ %s nv%d u %.1f..%.1f v %.1f..%.1f z %.2f..%.2f mats %s'%(o.name,len(P),min(us),max(us),min(vs),max(vs),min(zs),max(zs),[m.name for m in o.data.materials][:6]))
