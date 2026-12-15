# ws399 f399c: Memorial Auditorium leftovers from the ws398 rebuild.
# (a) rooftop boxes that straddled the new tower/house outlines move by geo399c's shifts (scripts/ws399/ma399c_moves.json);
#     each box is found by its first vertex index and checked against its recorded bbox before it moves.
# (b) the rebuilt roof mesh had no 'roofc' colour attribute, so the shared roof shader multiplied it by black and it read a
#     darker brown-grey than its neighbours (renders/wip/20261214-1649). It gets one even membrane tone: the Speech
#     Building roof's per-channel median of the lighter half of its roofc colours (alpha = that roof's median alpha).
import bpy, bmesh, json
from mathutils import Vector
MV=json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws399/ma399c_moves.json'))
for mv in MV:
    o=bpy.data.objects[mv['obj']]; me=o.data; mw=o.matrix_world; inv=mw.inverted()
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    st=[bm.verts[mv['first']]]; seen={mv['first']}
    while st:
        v=st.pop()
        for e in v.link_edges:
            w=e.other_vert(v)
            if w.index not in seen: seen.add(w.index); st.append(w)
    P=[mw@bm.verts[i].co for i in seen]
    bb=[min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)]
    assert all(abs(a-b)<0.06 for a,b in zip(bb,mv['bb'])),(mv,bb)
    d=Vector((mv['dx'],mv['dy'],mv['dz']))
    for i in seen:
        v=bm.verts[i]; v.co=inv@((mw@v.co)+d)
    bm.to_mesh(me); bm.free(); me.update()
    print('F399C moved',mv['obj'],mv['first'],len(seen),'verts by',tuple(round(x,2) for x in d),'->',mv['level'],flush=True)
src=bpy.data.objects['Speech Building roof (LiDAR)'].data.attributes['roofc']
cols=[tuple(c.color) for c in src.data]
lum=lambda c:0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
med=sorted(lum(c) for c in cols)[len(cols)//2]
hi=[c for c in cols if lum(c)>=med]
tone=[sorted(c[k] for c in hi)[len(hi)//2] for k in range(3)]+[sorted(c[3] for c in cols)[len(cols)//2]]
me=bpy.data.objects['Memorial Auditorium roof (LiDAR levels, blocks UNVERIFIED)'].data
a=me.attributes.get('roofc') or me.attributes.new('roofc','FLOAT_COLOR','POINT')
for c in a.data: c.color=tone
me.update()
print('F399C Memorial roof roofc',[round(t,3) for t in tone],len(a.data),flush=True)
