# ws347 f347b: Cole east block gravel strip cobbles (130, WS345_Cobble_grey_UNVERIFIED in WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED):
# vary their sizes: ~15% shrunk to 0.55-0.7, ~60% 0.85-1.15, ~25% grown to 1.3-1.7 (capped at ~19 cm across), each scaled about its centre at
# the gravel surface (so it stays as deeply sunk, relatively). Growth capped so no cobble reaches a render-visible wall,
# the plinth/panel, or the steel edging (horizontal nearest distance - 5 mm), nor overlaps a neighbour by more than 30% of
# its radius. UNVERIFIED (no photo at grade).
import bpy, bmesh, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F347B'; random.seed(3472); OB=bpy.data.objects
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; assert pb.matrix_world.is_identity; me=pb.data
MN=[m.name for m in me.materials]; CI=MN.index('WS345_Cobble_grey_UNVERIFIED'); EI=MN.index('WS344_Steel_edging_dark_UNVERIFIED')
trees=[]
for n in ['WS339_Cole_addition_E_service_panel_UNVERIFIED','Susan A. Cole Hall walls','TZ_Cole_north_addition_UNVERIFIED','WS339_Cole_addition_E_plinth_UNVERIFIED',[x.name for x in OB if x.name.startswith('Cole Hall 2020 north addition')][0]]:
    ob=OB[n]
    if ob.hide_render: continue
    bmw=bmesh.new(); bmw.from_mesh(ob.data); bmw.transform(ob.matrix_world); trees.append(BVHTree.FromBMesh(bmw)); bmw.free()
eb=bmesh.new(); eb.from_mesh(me); bmesh.ops.delete(eb,geom=[f for f in eb.faces if f.material_index!=EI],context='FACES')
if len(eb.faces): trees.append(BVHTree.FromBMesh(eb))
eb.free()
gb=bmesh.new(); gb.from_mesh(me); bmesh.ops.delete(gb,geom=[f for f in gb.faces if f.material_index!=0],context='FACES'); GT=BVHTree.FromBMesh(gb); gb.free()
def wd(p):
    best=1e9
    for t in trees:
        r=t.find_nearest(p,1.0)
        if r[0] is not None: best=min(best,(r[0].xy-p.xy).length)
    return best
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); isl=[]
for f in bm.faces:
    if f.index in seen or f.material_index!=CI: continue
    s=[f]; g=[]; seen.add(f.index)
    while s:
        x=s.pop(); g.append(x)
        for e in x.edges:
            for h in e.link_faces:
                if h.index not in seen and h.material_index==CI: seen.add(h.index); s.append(h)
    isl.append(g)
C=[]
for g in isl:
    vs={v for f in g for v in f.verts}; c=sum((v.co for v in vs),Vector())/len(vs)
    C.append({'vs':vs,'c':c,'r':max((v.co-c).xy.length for v in vs)})
print(TAG,'cobbles',len(C),flush=True)
order=list(range(len(C))); random.shuffle(order); cnt={'small':0,'mid':0,'big':0,'capped':0}; ss=[]
for k,i in enumerate(order):
    q=C[i]; u=random.random()
    if u<0.15: s=random.uniform(0.55,0.7); cnt['small']+=1
    elif u<0.75: s=random.uniform(0.85,1.15); cnt['mid']+=1
    else: s=random.uniform(1.3,1.7); cnt['big']+=1
    if s>1: s=min(s,max(1.0,0.095/q['r']))  # keep cobbles under ~19 cm across
    if s>1:
        lim=(wd(q['c'])-0.005)/q['r']
        for j,o in enumerate(C):
            if j==i: continue
            d=(o['c'].xy-q['c'].xy).length
            if d<0.5: lim=min(lim,(d-0.7*o['r'])/q['r'])
        if s>lim: s=max(1.0,lim) if lim>1 else 1.0; cnt['capped']+=1
    r=GT.ray_cast(Vector((q['c'].x,q['c'].y,q['c'].z+0.3)),Vector((0,0,-1)),0.6)
    gz=r[0].z if r[0] is not None else q['c'].z
    A=Vector((q['c'].x,q['c'].y,gz))
    for v in q['vs']: v.co=A+(v.co-A)*s
    q['r']*=s; ss.append(s)
bm.to_mesh(me); bm.free(); me.update()
ds=sorted(2*q['r'] for q in C)
print(TAG,cnt,'scale min/max',round(min(ss),2),round(max(ss),2),'diam min/med/max',round(ds[0],3),round(ds[len(ds)//2],3),round(ds[-1],3),flush=True)
