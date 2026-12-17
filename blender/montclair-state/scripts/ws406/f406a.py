# ws406 f406a (CHAIN for run406.sh): Morehead Hall entrance pavilion, west face. The barrel tile eave course along the main roof's
# hip edge ran straight through the thin entrance pavilion body and its tile ends poked ~0.1 m out of the pavilion face, a dashed
# dark line across the stucco below the cornice (seen from the west walk). Remove the barrel pieces whose centre lies across the
# pavilion's width; the row now stops against the pavilion sides, as a real eave course would. Pavilion frame measured in insp406.py.
import bpy, bmesh
from mathutils import Vector
N=Vector((-0.97,0.24,0)).normalized(); A=Vector((0.24,0.97,0)).normalized()
o=bpy.data.objects['Morehead Hall barrel tile eave course']; me=o.data; mw=o.matrix_world
assert me.users==1
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); kill=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    c=sum((mw@x.co for x in comp),Vector())/len(comp)
    if 24.5<c.dot(N)<26.2 and -53.0<c.dot(A)<-46.85 and 143.5<c.z<145.0: kill+=comp
print('F406 barrel verts before',len(bm.verts),'removing',len(kill),'(pieces %d)'%(len(kill)//8),flush=True)
bmesh.ops.delete(bm,geom=kill,context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print('F406 barrel verts after',len(me.vertices),flush=True)
o['mx_note_ws406']='ws406: barrel pieces that crossed the entrance pavilion face removed'
print('F406 done',flush=True)
