# ws347 f347a: Cole court dry plants (the 12 WS346 dry plants in WS339_Cole_court_low_plants_rows_UNVERIFIED): (1) dry material
# greyer (grey-brown ramp, less saturated, still dark so it does not read as stones); (2) 8 of the 12 get 4-7 bare stems
# (thin tapered 4-sided prisms, grey-brown, leaning out 10-35 deg, slightly bent, poking 4-9 cm above the plant top); 3 of those lose 2 of
# their 4 leaf clumps (die-back). Stems are part of the plants mesh (new material, no new object). UNVERIFIED.
import bpy, bmesh, random, math
from mathutils import Vector
TAG='F347A'; random.seed(347); OB=bpy.data.objects
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data; assert o.matrix_world.is_identity
dm=bpy.data.materials['WS346_Court_low_plants_dry_straw_UNVERIFIED']; nt=dm.node_tree
E=nt.nodes['Color Ramp'].color_ramp.elements; E[0].color=(0.085,0.068,0.044,1); E[-1].color=(0.22,0.18,0.12,1)
for n in ('F342C_dark','F342C_light'): nt.nodes[n].inputs['Saturation'].default_value=0.7
st=bpy.data.materials.get('WS347_Court_dry_stem_grey_UNVERIFIED')
if st is None:
    st=bpy.data.materials.new('WS347_Court_dry_stem_grey_UNVERIFIED'); st.use_nodes=True
    b=st.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(0.24,0.21,0.17,1); b.inputs['Roughness'].default_value=0.85
    st.diffuse_color=(0.24,0.21,0.17,1)
if st.name not in [m.name for m in me.materials]: me.materials.append(st)
MN=[m.name for m in me.materials]; DI=MN.index(dm.name); SI=MN.index(st.name)
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); isl=[]
for f in bm.faces:
    if f.index in seen or f.material_index!=DI: continue
    s=[f]; g=[]; seen.add(f.index)
    while s:
        x=s.pop(); g.append(x)
        for e in x.edges:
            for h in e.link_faces:
                if h.index not in seen and h.material_index==DI: seen.add(h.index); s.append(h)
    isl.append(g)
def info(g):
    vs={v for f in g for v in f.verts}; c=sum((v.co for v in vs),Vector())/len(vs); return vs,c
bodies=[g for g in isl if len(g)==80]; cl=[g for g in isl if len(g)!=80]
P=[]
for g in bodies:
    vs,c=info(g); P.append({'vs':vs,'c':c,'cl':[]})
for g in cl:
    vs,c=info(g); k=min(range(len(P)),key=lambda i:(P[i]['c'].xy-c.xy).length_squared); P[k]['cl'].append((g,vs,c))
print(TAG,'dry plants',len(P),'clumps',[len(p['cl']) for p in P],flush=True)
assert len(P)==12
newf=[]; sel=random.sample(range(12),8); die=set(sel[:3]); ns=0; nd=0; delf=[]
for i in sel:
    p=P[i]; vs=p['vs']; zmin=min(v.co.z for v in vs); allz=[v.co.z for v in vs]+[v.co.z for (_,cv,_) in p['cl'] for v in cv]; ztop=max(allz)
    xs=[v.co.x for v in vs]; ys=[v.co.y for v in vs]; c=p['c']
    if i in die:
        for (g,cv,cc) in random.sample(p['cl'],2): delf+=g; nd+=1
    for k in range(random.randint(4,7)):
        bx=c.x+random.uniform(-0.35,0.35)*(max(xs)-min(xs)); by=c.y+random.uniform(-0.3,0.3)*(max(ys)-min(ys))
        b0=Vector((bx,by,zmin+0.03))
        tl=math.radians(random.uniform(10,35)); L=(ztop-zmin-0.03)/math.cos(tl)+random.uniform(0.04,0.09)
        ph=math.atan2(by-c.y,bx-c.x)+random.uniform(-0.6,0.6)
        tip=b0+Vector((math.cos(ph)*math.sin(tl),math.sin(ph)*math.sin(tl),math.cos(tl)))*L
        ax=(tip-b0).normalized(); px=ax.orthogonal().normalized(); py=ax.cross(px)
        r0=random.uniform(0.004,0.006); r1=0.0015
        ring=lambda q,r:[bm.verts.new(q+(px*math.cos(a)+py*math.sin(a))*r) for a in (0.3,1.87,3.44,5.01)]
        mid=b0+(tip-b0)*0.55+px*random.uniform(-0.02,0.02)+py*random.uniform(-0.015,0.015)
        R=[ring(b0,r0),ring(mid,(r0+r1)/2),ring(tip,r1)]
        for a,bb in zip(R[:-1],R[1:]):
            for j in range(4):
                f=bm.faces.new((a[j],a[(j+1)%4],bb[(j+1)%4],bb[j])); f.material_index=SI; f.smooth=False
        f=bm.faces.new(R[-1]); f.material_index=SI
        ns+=1
bmesh.ops.delete(bm,geom=list(set(delf)),context='FACES')
sf=[f for f in bm.faces if f.material_index==SI]; bmesh.ops.recalc_face_normals(bm,faces=sf)
bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
print(TAG,'stems',ns,'on',len(sel),'plants; clumps removed',nd,'faces',len(me.polygons),flush=True)
