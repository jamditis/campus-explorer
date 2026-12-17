# ws409 survey (no save): every Roof_coping loose part; gap from its underside to the first surface below (5 samples)
import bpy, os, bmesh
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
o=bpy.data.objects['Roof_coping']; me=o.data; mw=o.matrix_world
hidden=[o]
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); k=0
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    P=[mw@a.co for a in comp]; zb=min(p.z for p in P)
    bot=[p for p in P if p.z<zb+0.02]
    # long axis endpoints from bottom verts
    import itertools
    A,B=max(itertools.combinations(bot,2),key=lambda ab:(ab[0]-ab[1]).length) if len(bot)>1 else (bot[0],bot[0])
    c=sum(bot,Vector())/len(bot)
    gaps=[]; names=set()
    for t in [0.1,0.3,0.5,0.7,0.9]:
        q=A.lerp(B,t); q=q.lerp(c,0.5); q.z=zb-0.005
        h=sc.ray_cast(dg,q,Vector((0,0,-1)))
        if h[4] is o: h=sc.ray_cast(dg,h[1]-Vector((0,0,0.005)),Vector((0,0,-1)))
        if h[0]: gaps.append(zb-h[1].z); names.add(h[4].name[:28])
        else: gaps.append(99)
    print('G409 %d nv %d c(%.1f,%.1f) len %.1f zb %.2f gaps %s hit %s'%(k,len(P),c.x,c.y,(A-B).length,zb,' '.join('%.2f'%g for g in gaps),sorted(names)),flush=True)
    k+=1
