# ws391 insp391a (read-only): faces near the CCIS east bay / east wall join (u 16.8..19, v 18.5..24, z 146..158); report vertical/thin faces with material.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.startswith(('Context_skirt','BD_farfield','Terrain')): continue
    mw=o.matrix_world; me=o.data
    n=0;rows=[]
    for p in me.polygons:
        c=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        cu=sum(x[0] for x in c)/len(c);cv=sum(x[1] for x in c)/len(c);cz=sum(x[2] for x in c)/len(c)
        if 16.8<cu<19 and 18.5<cv<24.5 and 146<cz<158:
            nw=(mw.to_3x3()@p.normal); 
            mat=o.material_slots[p.material_index].material.name if p.material_index<len(o.material_slots) and o.material_slots[p.material_index].material else None
            rows.append((cu,cv,cz,p.area,(nw.dot(U),nw.dot(V),nw.z),mat,[tuple(round(t,2) for t in x) for x in c]))
    if rows:
        print('INSP391A obj',o.name,len(rows),flush=True)
        for r in rows[:40]:
            print('   f u%.2f v%.2f z%.2f A%.3f n(%.2f,%.2f,%.2f) %s %s'%(r[0],r[1],r[2],r[3],*r[4],r[5],r[6]),flush=True)
