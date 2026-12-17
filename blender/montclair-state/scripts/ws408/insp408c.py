# ws408 inspect (no save): Roof_pent / Roof_hvac DSM box components near the Dickson wing's east line
import bpy, os, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
K=0.07; S0=-169.37
for o in bpy.data.objects:
    if not (o.name.startswith('Roof_pent') or o.name.startswith('Roof_hvac')) or o.type!='MESH': continue
    me=o.data; mw=o.matrix_world
    print('I408C obj',repr(o.name),'users',me.users,'verts',len(me.vertices),'mats',[m.name for m in me.materials if m],flush=True)
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen=set(); ci=0
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            x=st.pop(); comp.append(x)
            for e in x.link_edges:
                q=e.other_vert(x)
                if q.index not in seen: seen.add(q.index); st.append(q)
        ci+=1
        P=[mw@x.co for x in comp]
        if any(abs(p.x-K*p.y-S0)<3 and 76<p.y<162 for p in P):
            ss=[p.x-K*p.y-S0 for p in P]
            print('I408C comp',ci,'n',len(P),'x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f ds %.2f..%.2f'%(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P),min(ss),max(ss)),'firstidx',comp[0].index,flush=True)
    bm.free()
