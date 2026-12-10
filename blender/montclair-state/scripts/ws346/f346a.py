# ws346 f346a: Cole court planting (WS339_Cole_court_low_plants_rows_UNVERIFIED): (1) a slight bow in the rows: every plant
# (with its leaf clumps) shifted across the row by A*4t(1-t) (t along the row, A 0.12 m), tapered to ~0 at the outer rows so
# the bed edges stay put; base z follows the court bed; (2) ~4% of plants thinned (0.55-0.7 across, 0.7-0.85 high, about
# their base); (3) 12 plants (~1.6%) given a dry straw-brown copy of the olive material (dead/dying). UNVERIFIED (ws335 drone
# image A shows the striped planting but not single plants).
import bpy, bmesh, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F346A'; random.seed(346); OB=bpy.data.objects
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data; assert o.matrix_world.is_identity
bed=OB['WS330_Cole_north_bed_east_recess_UNVERIFIED']; assert bed.matrix_world.is_identity
bb=bmesh.new(); bb.from_mesh(bed.data); BT=BVHTree.FromBMesh(bb); bb.free()
def gz(xy):
    r=BT.ray_cast(Vector((xy.x,xy.y,200.0)),Vector((0,0,-1)),200.0)
    return None if r[0] is None else r[0].z
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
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
from collections import Counter
print(TAG,'island sizes',Counter(len(g) for g in isl),flush=True)
big=max(len(g) for g in isl)
plants=[g for g in isl if len(g)==big]; clumps=[g for g in isl if len(g)!=big]
def cen(g):
    vs={v for f in g for v in f.verts}; return vs,sum((v.co for v in vs),Vector())/len(vs)
P=[]
for g in plants:
    vs,c=cen(g); P.append({'vs':vs,'c':c,'zmin':min(v.co.z for v in vs),'cl':[],'f':list(g)})
for g in clumps:
    vs,c=cen(g); k=min(range(len(P)),key=lambda i:(P[i]['c'].xy-c.xy).length_squared); P[k]['cl'].append(vs); P[k]['f']+=g
print(TAG,'plants',len(P),'clumps per plant',Counter(len(p['cl']) for p in P),flush=True)
a=math.radians(-13.55); U=Vector((math.cos(a),math.sin(a))); N=Vector((-U.y,U.x))
pp=sorted(range(len(P)),key=lambda i:P[i]['c'].xy.dot(N)); rows=[]; last=None
for i in pp:
    q=P[i]['c'].xy.dot(N)
    if last is None or q-last>0.18: rows.append([])
    rows[-1].append(i); last=q
nr=len(rows); print(TAG,'rows',nr,flush=True)
us=[p['c'].xy.dot(U) for p in P]; u0,u1=min(us),max(us); A=0.12
dry=bpy.data.materials.get('WS346_Court_low_plants_dry_straw_UNVERIFIED')
if dry is None:
    dry=bpy.data.materials['WS340_Court_low_plants_olive_UNVERIFIED'].copy(); dry.name='WS346_Court_low_plants_dry_straw_UNVERIFIED'
    for n in dry.node_tree.nodes:
        if n.type=='VALTORGB' and n.name=='F340B_ramp':
            E=n.color_ramp.elements; E[0].color=(0.16,0.12,0.06,1); E[-1].color=(0.42,0.33,0.18,1)
        if n.type=='HUE_SAT': n.inputs['Saturation'].default_value=0.75
        if n.type=='BSDF_PRINCIPLED': n.inputs['Roughness'].default_value=0.9
if dry.name not in [m.name for m in me.materials]: me.materials.append(dry)
DI=[m.name for m in me.materials].index(dry.name)
inner=[i for ri,r in enumerate(rows) if 2<=ri<nr-2 for i in r]
thin=set(random.sample(inner,int(0.04*len(P)))); dead=set(random.sample([i for i in inner if i not in thin],12))
mx=0; nfz=0
for ri,r in enumerate(rows):
    w=math.sin(math.pi*(ri+0.5)/nr)**2
    for i in r:
        p=P[i]; c=p['c']; t=(c.xy.dot(U)-u0)/(u1-u0); sh=N*(A*4*t*(1-t)*w); mx=max(mx,sh.length)
        g0=gz(c.xy); g1=gz(c.xy+sh); dz=(g1-g0) if (g0 is not None and g1 is not None) else 0.0
        if g0 is None or g1 is None: nfz+=1
        sx,sz=(random.uniform(0.55,0.7),random.uniform(0.7,0.85)) if (i in thin or i in dead) else (1.0,1.0)
        for vs in [p['vs']]+p['cl']:
            for v in vs:
                d=v.co.xy-c.xy; xy=c.xy+U*(d.dot(U)*(0.85 if sx<1 else 1))+N*(d.dot(N)*sx)+sh
                v.co=Vector((xy.x,xy.y,p['zmin']+dz+(v.co.z-p['zmin'])*sz))
        if i in dead:
            for f in p['f']: f.material_index=DI
bm.to_mesh(me); bm.free(); me.update()
print(TAG,'max bow',round(mx,3),'thinned',len(thin),'dry',len(dead),'no-ground',nfz,'verts',len(me.vertices),'faces',len(me.polygons),flush=True)
