# ws407 inspect (no save): Morehead barrel course pieces: count, per-piece centre, long-axis direction, length; group by row.
import bpy, os, bmesh, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for o in bpy.data.objects:
    if o.name.startswith('Morehead') and o.type=='MESH':
        P=[o.matrix_world@v.co for v in o.data.vertices]
        if not P: continue
        print('INSP407 obj',o.name[:60],len(P),'x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)),[m.name for m in o.data.materials][:4],flush=True)
o=bpy.data.objects['Morehead Hall barrel tile eave course']; me=o.data; mw=o.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); parts=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    parts.append(comp)
print('INSP407 parts',len(parts),'verts',len(bm.verts),'faces',len(bm.faces),flush=True)
for comp in parts:
    P=[mw@x.co for x in comp]; c=sum(P,Vector())/len(P)
    # long axis: max pair distance
    best=(0,None)
    for i in range(len(P)):
        for j in range(i+1,len(P)):
            d=(P[i]-P[j]).length
            if d>best[0]: best=(d,P[i]-P[j])
    d=best[1]; ang=math.degrees(math.atan2(d.y,d.x))%180; slope=math.degrees(math.atan2(abs(d.z),d.xy.length))
    print('INSP407 p %.2f %.2f %.2f n%d L%.2f ang%.0f slope%.0f'%(c.x,c.y,c.z,len(P),best[0],ang,slope),flush=True)
