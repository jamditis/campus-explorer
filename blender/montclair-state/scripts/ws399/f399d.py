# SUPERSEDED in ws399: applied in ws399c, then the same box was deleted by f399f.py (ws399d, main).
# ws399 f399d: Memorial Auditorium, the large Roof_pent box at the wing level north of the house (first vertex 16,
# bb x 47.2-71.1, y 105.7-122.2, z 145.37-148.34). 70 % of it sits inside the raised house block; its two corners stick out
# past the house's angled north wall as 3 m grey slabs on the wing roof (renders/test/20261214-1845, the grey slab on the
# house N wall noted by ws398; an old DSM blob, no photo shows a penthouse there). geo399c found no clear spot for a box
# this size, so it is lowered until its top (145.47) is under the wing roof (145.57): hidden, nothing deleted. UNVERIFIED.
import bpy, bmesh
from mathutils import Vector
o=bpy.data.objects['Roof_pent']; me=o.data; mw=o.matrix_world; inv=mw.inverted()
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
st=[bm.verts[16]]; seen={16}
while st:
    v=st.pop()
    for e in v.link_edges:
        w=e.other_vert(v)
        if w.index not in seen: seen.add(w.index); st.append(w)
P=[mw@bm.verts[i].co for i in seen]
bb=[min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)]
assert len(seen)==8 and all(abs(a-b)<0.06 for a,b in zip(bb,[47.2,71.1,105.7,122.2,145.37,148.34])),bb
dz=145.47-bb[5]
for i in seen:
    v=bm.verts[i]; v.co=inv@((mw@v.co)+Vector((0,0,dz)))
bm.to_mesh(me); bm.free(); me.update()
print('F399D lowered Roof_pent 16 by %.2f m, top now %.2f'%(dz,bb[5]+dz),flush=True)
