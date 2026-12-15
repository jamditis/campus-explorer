# ws399 f399f: remove the large Roof_pent box north of the Memorial Auditorium house (Roof_pent first vertex 16, 24 x 16 m,
# lowered by f399d to z 142.50-145.47). Lowering hid the corners that stuck out on the wing roof, but part of the box lies
# outside the building's footprint, so it still showed as a grey slab on the north facade (renders/test/20261214-1853,
# insp399d.out: Roof_pent at 64.3, 114.9, 144.3). It is an old DSM blob with no photo of a penthouse there: its 8 vertices
# and faces are deleted. UNVERIFIED.
import bpy, bmesh
o=bpy.data.objects['Roof_pent']; me=o.data; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
st=[bm.verts[16]]; seen={16}
while st:
    v=st.pop()
    for e in v.link_edges:
        w=e.other_vert(v)
        if w.index not in seen: seen.add(w.index); st.append(w)
P=[mw@bm.verts[i].co for i in seen]
bb=[min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)]
assert len(seen)==8 and all(abs(a-b)<0.06 for a,b in zip(bb,[47.2,71.1,105.7,122.2,142.50,145.47])),bb
bmesh.ops.delete(bm,geom=[bm.verts[i] for i in seen],context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print('F399F deleted Roof_pent island 16 (8 verts)',[round(x,2) for x in bb],flush=True)
