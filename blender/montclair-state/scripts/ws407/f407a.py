# ws407 f407a (CHAIN for run407.sh): Morehead Hall barrel eave course. The course had two rows: one at the eave lip (z ~143.44,
# 391 pieces) and a second row of 541 separate bars sitting ~0.7 m up the roof (z ~144.27). From above the upper row read as a comb
# of loose bars along the south and north edges and a raised rib along the west edge; a real mission tile roof has no such row.
# Remove the upper row; the lip row stays as the tile-end course. Row heights measured in insp407.py.
import bpy, bmesh
from mathutils import Vector
o=bpy.data.objects['Morehead Hall barrel tile eave course']; me=o.data; mw=o.matrix_world
assert me.users==1
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); kill=[]; keep=0
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    c=sum((mw@x.co for x in comp),Vector())/len(comp)
    if c.z>143.9: kill+=comp
    else: keep+=1
print('F407 barrel verts before',len(bm.verts),'removing',len(kill),'(pieces %d), keeping %d pieces'%(len(kill)//8,keep),flush=True)
bmesh.ops.delete(bm,geom=kill,context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print('F407 barrel verts after',len(me.vertices),flush=True)
o['mx_note_ws407']='ws407: upper row of separate barrel bars (~0.7 m up the roof) removed; lip row kept'
print('F407 done',flush=True)
