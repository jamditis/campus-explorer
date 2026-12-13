# buried lower-storey window parts on the old base wall line (u ~17) under the WS374 east wall
import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=[n for n in a.objects if ('CCIS' in n or 'Computing' in n) and not n.startswith('QE_ref')]
for o in b.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world; me=o.data; rows=[]; umax=-9
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        us=[x[0] for x in vs]; vv=[x[1] for x in vs]; zs=[x[2] for x in vs]
        cu=sum(us)/len(us); cv=sum(vv)/len(vv); cz=sum(zs)/len(zs)
        if 16.5<cu<17.6 and 23.5<cv<56.3 and 133<cz<141.6:
            rows.append((cu,cv,cz,max(us),me.materials[p.material_index].name[:24] if me.materials else '-')); umax=max(umax,max(us))
    if rows:
        import collections
        mc=collections.Counter(r[4] for r in rows)
        print('OBJ',o.name[:60],'n',len(rows),'umax %.2f'%umax,'zrange %.1f..%.1f'%(min(r[2] for r in rows),max(r[2] for r in rows)),'vrange %.1f..%.1f'%(min(r[1] for r in rows),max(r[1] for r in rows)),dict(mc))
