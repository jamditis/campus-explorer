# ws399 f399g (Codex review on PR 456).
# P2: f399c placed each box without checking the other boxes, and Roof_hvac 40 landed in the corner of Roof_pent 24.
#     geo399c now refuses spots within 0.3 m of another box; ma399c_moves.json (v2) differs from ma399c_moves_v1.json (what
#     f399c applied) for Roof_hvac 40 and 48. Each changed box moves by (v2 - v1) from where f399c put it.
# P1: these generic rooftop boxes have inferred positions (DSM blobs; ws399 moved some by rule), so both objects carry
#     UNVERIFIED in their names (AGENTS.md rule 2). chunks.json, objects.json and bbox205.json are renamed to match.
import bpy, bmesh, json
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/ws399/'
v1={(m['obj'],m['first']):m for m in json.load(open(S+'ma399c_moves_v1.json'))}
v2={(m['obj'],m['first']):m for m in json.load(open(S+'ma399c_moves.json'))}
assert set(v1)==set(v2)
for k in v1:
    a,b=v1[k],v2[k]
    if (a['dx'],a['dy'],a['dz'])==(b['dx'],b['dy'],b['dz']): continue
    o=bpy.data.objects[k[0]]; me=o.data; mw=o.matrix_world; inv=mw.inverted()
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    st=[bm.verts[k[1]]]; seen={k[1]}
    while st:
        v=st.pop()
        for e in v.link_edges:
            w=e.other_vert(v)
            if w.index not in seen: seen.add(w.index); st.append(w)
    P=[mw@bm.verts[i].co for i in seen]
    bb=[min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)]
    exp=[a['bb'][0]+a['dx'],a['bb'][1]+a['dx'],a['bb'][2]+a['dy'],a['bb'][3]+a['dy'],a['bb'][4]+a['dz'],a['bb'][5]+a['dz']]
    assert len(seen)==8 and all(abs(x-y)<0.06 for x,y in zip(bb,exp)),(k,bb,exp)
    d=Vector((b['dx']-a['dx'],b['dy']-a['dy'],b['dz']-a['dz']))
    for i in seen:
        v=bm.verts[i]; v.co=inv@((mw@v.co)+d)
    bm.to_mesh(me); bm.free(); me.update()
    print('F399G re-moved',k,'by',tuple(round(x,2) for x in d),'->',b['level'],flush=True)
REN={'Roof_hvac':'Roof_hvac (DSM boxes, positions UNVERIFIED)','Roof_pent':'Roof_pent (DSM boxes, positions UNVERIFIED)'}
for old,new in REN.items():
    o=bpy.data.objects[old]; assert new not in bpy.data.objects
    o.name=new; assert o.name==new
    if o.data.users==1: o.data.name=new
    print('F399G renamed',old,'->',new,flush=True)
