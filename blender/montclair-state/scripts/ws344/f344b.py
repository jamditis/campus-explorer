# ws344 f344b: Cole court plants (WS339_Cole_court_low_plants_rows_UNVERIFIED, 784 plants) still read as smooth domes at mid
# distance. Each plant gets 4 leaf clumps: jittered 12-vert icosahedra (0.35-0.55 of the plant radius, flattened 0.7) sat on
# the upper surface of the dome so the outline breaks into clumps. Clumps copy the plant's material, smooth flag and
# plant_rand tone. Species and clump size UNVERIFIED.
import bpy, bmesh, random, math
from mathutils import Vector
TAG='F344B'; random.seed(344)
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data
at=me.attributes.get('plant_rand'); print(TAG,'plant_rand',at and (at.domain,at.data_type),flush=True)
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
fl=bm.faces.layers.float.get('plant_rand')
seen=set(); isl=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; grp=[]; seen.add(f.index)
    while st:
        g=st.pop(); grp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    isl.append(grp)
print(TAG,'islands',len(isl),flush=True)
ico=bmesh.new(); bmesh.ops.create_icosphere(ico,subdivisions=1,radius=1.0)
IV=[v.co.copy() for v in ico.verts]; IF=[[v.index for v in f.verts] for f in ico.faces]; ico.free()
nc=0
for grp in isl:
    vs={v for f in grp for v in f.verts}; cs=[v.co for v in vs]
    cx=sum(c.x for c in cs)/len(cs); cy=sum(c.y for c in cs)/len(cs)
    zmax=max(c.z for c in cs); zmin=min(c.z for c in cs)
    r=max(math.hypot(c.x-cx,c.y-cy) for c in cs)
    h=zmax-zmin; mi=grp[0].material_index; sm=grp[0].smooth; pr=grp[0][fl] if fl else None
    for k in range(4):
        a=random.uniform(0,2*math.pi)+k*math.pi/2; d=random.uniform(0.25,0.6)*r
        px=cx+d*math.cos(a); py=cy+d*math.sin(a)
        cr=random.uniform(0.35,0.55)*r
        pz=zmax-h*0.55*(d/r)**2-cr*0.15
        nv=[]
        for p in IV:
            j=1+random.uniform(-0.18,0.18)
            nv.append(bm.verts.new(Vector((px+p.x*cr*j,py+p.y*cr*j,pz+p.z*cr*0.7*j))))
        for fi in IF:
            nf=bm.faces.new([nv[i] for i in fi]); nf.material_index=mi; nf.smooth=sm
            if fl: nf[fl]=pr
        nc+=1
bm.to_mesh(me); bm.free(); me.update()
print(TAG,'clumps',nc,'verts',len(me.vertices),'faces',len(me.polygons),flush=True)
