# ws409 inspect (no save): Roof_coping and el coping on Dickson; WS408 wall verts
import bpy, os, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
for nm in ['Roof_coping','el coping strips Dickson Hall (generic, UNVERIFIED profile)']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    print('I409',nm[:30],'mats',[m.name if m else None for m in me.materials],'parent',o.parent.name if o.parent else None,'nf',len(me.polygons),flush=True)
    g=collections.defaultdict(list)
    for p in me.polygons:
        vs=[mw@me.vertices[i].co for i in p.vertices]; c=sum(vs,Vector())/len(vs)
        if -184<c.x<-128 and 76<c.y<161:
            g[round(min(v.z for v in vs),1)].append((c.x,c.y,p.normal.z))
    for z in sorted(g):
        L=g[z]; print('I409  zmin %.1f n %d x %.1f..%.1f y %.1f..%.1f'%(z,len(L),min(a[0] for a in L),max(a[0] for a in L),min(a[1] for a in L),max(a[1] for a in L)),flush=True)
# Roof_coping islands on Dickson (loose parts)
o=bpy.data.objects['Roof_coping']; me=o.data; mw=o.matrix_world
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set()
for v in bm.verts:
    if v.index in seen: continue
    w=mw@v.co
    if not(-184<w.x<-128 and 76<w.y<161): continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        a=st.pop(); comp.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b.index not in seen: seen.add(b.index); st.append(b)
    P=[mw@a.co for a in comp]
    print('C409 comp nv %d x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f'%(len(P),min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),min(p.z for p in P),max(p.z for p in P)),flush=True)
o=bpy.data.objects['WS408_Dickson_wing_east_step_wall_UNVERIFIED']; mw=o.matrix_world
print('V409 wall',[tuple(round(c,3) for c in mw@v.co) for v in o.data.vertices],flush=True)
