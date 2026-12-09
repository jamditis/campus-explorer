# ws340 f340a (merge208 CHAIN, on ws339c)
# 1) Susan A. Cole Hall walls, east end wall of the east block (faces 67-73, x -86.6..-84.4, y -90.25..-81.14): the tops stepped
#    142.93/140.95/139.72 from the LiDAR roofline, leaving slots under the 142.2-142.5 eave soffit and cutting the procedural
#    windows at uneven heights. All top verts on that wall now sit at 142.93 (same as the neighbouring full-height faces, hidden
#    under the eave course); facade UV v re-derived as z - base (base taken per vertex from the existing linear mapping).
# 2) WS339 court plants read as a field of round bubbles. Each mound is flattened (~0.27 m), stretched along its row (13 deg) and
#    narrowed across it so the mulch shows between rows, with size jitter, lumpy noise and two greens. Rows/species UNVERIFIED.
import bpy, bmesh, math, random
from mathutils import Vector, noise
TAG='F340A'; OB=bpy.data.objects; random.seed(340)
w=OB['Susan A. Cole Hall walls']; me=w.data; M=w.matrix_world; Mi=M.inverted(); uv=me.uv_layers['facade'].data
assert me.users==1
moved=0; done=set()
for fi in range(67,74):
    p=me.polygons[fi]; c=M@p.center
    assert -86.7<c.x<-84.3 and p.normal.x>0.9 and p.material_index==0,(fi,c,p.normal)
    for l in p.loop_indices:
        vi=me.loops[l].vertex_index; v=me.vertices[vi]; wz=(M@v.co).z
        if wz>139.0:
            base=wz-uv[l].uv[1]
            if vi not in done:
                q=M@v.co; q.z=142.93; v.co=Mi@q; done.add(vi); moved+=1
            uv[l].uv[1]=142.93-base
# fix UV of neighbour faces' loops on moved verts too (74 shares the corner vertex)
for p in me.polygons:
    if 67<=p.index<=73: continue
    for l in p.loop_indices:
        vi=me.loops[l].vertex_index
        if vi in done:
            print(TAG,'shared vert on face',p.index,flush=True)
            # keep F74 a clean rectangle: it is a separate lower wall (139.62); give it its own vertex
me.update()
print(TAG,'wall top verts raised',moved,flush=True); assert 4<=moved<=8,moved
# F74 shares the corner vertex at (-84.42,-81.14); if raised it becomes a sloped top. Split it off and keep 139.72 there.
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
f74=bm.faces[74]; uvl=bm.loops.layers.uv['facade']
for lp in f74.loops:
    if lp.vert.index in done:
        nv=bm.verts.new(lp.vert.co.copy())
        q=M@nv.co; q.z=139.72; nv.co=Mi@q
        old=lp.vert
        verts=[nv if x.vert==old else x.vert for x in f74.loops]
        uvs=[tuple(x[uvl].uv) for x in f74.loops]; mi=f74.material_index; sm=f74.smooth
        bm.faces.remove(f74); nf=bm.faces.new(verts); nf.material_index=mi; nf.smooth=sm
        for x,u in zip(nf.loops,uvs): x[uvl].uv=u
        for x in nf.loops:
            if x.vert==nv: x[uvl].uv=(x[uvl].uv[0], x[uvl].uv[1]-(142.93-139.72))
        print(TAG,'F74 corner split',flush=True)
        break
bm.to_mesh(me); me.update(); bm.free()
# 2) court plants
pl=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; pm=pl.data; PM=pl.matrix_world; PMi=PM.inverted()
bm=bmesh.new(); bm.from_mesh(pm); bm.verts.ensure_lookup_table()
ea=Vector((math.cos(math.radians(13)),math.sin(math.radians(13)),0)); ec=Vector((-ea.y,ea.x,0))
seen=set(); isl=[]
for v in bm.verts:
    if v.index in seen: continue
    st=[v]; comp=[]; seen.add(v.index)
    while st:
        u=st.pop(); comp.append(u)
        for e in u.link_edges:
            q=e.other_vert(u)
            if q.index not in seen: seen.add(q.index); st.append(q)
    isl.append(comp)
print(TAG,'plant islands',len(isl),flush=True); assert 700<len(isl)<900
g2=bpy.data.materials.get('WS340_Court_low_plants_olive_UNVERIFIED')
if g2 is None:
    g2=pm.materials[0].copy(); g2.name='WS340_Court_low_plants_olive_UNVERIFIED'
    bs=[n for n in g2.node_tree.nodes if n.type=='BSDF_PRINCIPLED'] if g2.use_nodes else []
    if bs:
        c=bs[0].inputs['Base Color'].default_value; bs[0].inputs['Base Color'].default_value=(c[0]*1.25,c[1]*1.12,c[2]*0.8,1)
    else: g2.diffuse_color=(0.09,0.14,0.05,1)
if g2.name not in [m.name for m in pm.materials]: pm.materials.append(g2)
mi2=[m.name for m in pm.materials].index(g2.name)
for comp in isl:
    P=[PM@u.co for u in comp]; zb=min(p.z for p in P)
    cx=sum(p.x for p in P)/len(P); cy=sum(p.y for p in P)/len(P); C=Vector((cx,cy,zb))
    sa=random.uniform(1.15,1.45); sc=random.uniform(0.68,0.82); sz=random.uniform(0.55,0.78)
    for u,p in zip(comp,P):
        d=p-C; a=d.dot(ea); b=d.dot(ec); h=d.z
        n=noise.noise(p*4.0)
        q=C+ea*(a*sa)+ec*(b*sc)+Vector((0,0,h*sz))
        r=Vector((q.x-cx,q.y-cy,0))
        if r.length>1e-4: q+=r.normalized()*n*0.03
        if h>0.02: q.z+=n*0.03
        u.co=PMi@q
    if random.random()<0.35:
        vs=set(comp)
        for f in {f for u in comp for f in u.link_faces}: f.material_index=mi2
bm.to_mesh(pm); pm.update(); bm.free()
print(TAG,'plants reshaped',flush=True)
