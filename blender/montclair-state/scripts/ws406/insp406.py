# ws406 inspect (no save): Morehead entrance pavilion extents in its own frame and barrel eave-course pieces near it.
import bpy, os, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
N=Vector((-0.97,0.24,0)).normalized(); A=Vector((0.24,0.97,0)).normalized()
for nm in [o.name for o in bpy.data.objects if o.name.startswith('Morehead entrance')]:
    o=bpy.data.objects[nm]
    if o.type!='MESH': continue
    P=[o.matrix_world@v.co for v in o.data.vertices]
    a=[p.dot(N) for p in P]; b=[p.dot(A) for p in P]; z=[p.z for p in P]
    print('INSP406 obj',nm[:45],len(P),'n %.2f..%.2f a %.2f..%.2f z %.2f..%.2f'%(min(a),max(a),min(b),max(b),min(z),max(z)),flush=True)
o=bpy.data.objects['Morehead entrance pavilion body']
P=[o.matrix_world@v.co for v in o.data.vertices]
pts=sorted(set((round(p.dot(N),2),round(p.dot(A),2)) for p in P))
print('INSP406 body na',pts[:80],flush=True)
o=bpy.data.objects['Morehead Hall barrel tile eave course']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); parts=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        x=st.pop(); comp.append(x.index)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    parts.append(comp)
print('INSP406 barrel parts',len(parts),'verts',len(bm.verts),flush=True)
mw=o.matrix_world
for comp in parts:
    P=[mw@bm.verts[i].co for i in comp]; c=sum(P,Vector())/len(P)
    if -44<c.y<-36 or (c.dot(A)>-50 and c.dot(A)<-30 and c.dot(N)>20):
        pass
    a=c.dot(N); b=c.dot(A)
    if abs(c.x+37)<4 and abs(c.y+42)<6:
        print('INSP406 part n %.2f a %.2f z %.2f nv %d nrange %.2f..%.2f'%(a,b,c.z,len(P),min(p.dot(N) for p in P),max(p.dot(N) for p in P)),flush=True)
