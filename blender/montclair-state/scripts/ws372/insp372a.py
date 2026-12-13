# ws372 insp372a (read-only): faces near the brick block south-end coping notch (u -3..1, v 6.5..10.5, z > 152.5)
import bpy, os
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if ('CCIS' in n or 'Computing' in n or 'WS3' in n or 'QF_' in n or 'QE_' in n or 'downpipe' in n.lower() or 'coping' in n.lower())]
sc=bpy.context.scene
for o in b.objects:
    if o: sc.collection.objects.link(o)
bpy.context.view_layer.update()
for o in sorted([o for o in b.objects if o and o.type=='MESH'],key=lambda o:o.name):
    mw=o.matrix_world; me=o.data; rows=[]
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        cu,cv,cz=sum(us)/len(us),sum(vv)/len(vv),sum(zs)/len(zs)
        if -3.2<cu<1.2 and 6.5<cv<10.5 and max(zs)>152.8:
            n=(mw.to_3x3()@p.normal).normalized(); nu,nv=n.dot(U),n.dot(V)
            mat=me.materials[p.material_index].name[:28] if me.materials else '-'
            rows.append('  f%d %s u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f n(u%.2f v%.2f z%.2f)'%(p.index,mat,min(us),max(us),min(vv),max(vv),min(zs),max(zs),nu,nv,n.z))
    if rows:
        print('OBJ',o.name,len(rows),'mods',[m.name for m in o.modifiers]); print('\n'.join(rows[:120]))
