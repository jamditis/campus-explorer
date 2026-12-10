# ws347 f347c (#245): the 10 shrubs in the two walk beds east of the round plaza (WS13_* Cole_SW_bed + WS346_* walk_bed) are
# linked duplicates of two icosphere meshes with the same 'lumps' displace (LOCAL coords) and the same leaf scatter seed, so
# they share one lump shape, only turned. Each gets its own mesh copy reshaped by 3-4 soft random lobes (+/- 12-22% radius),
# its own squash (0.8-1.2 per axis) and a slight lean, base ring kept; displace sampled in GLOBAL coords (each shrub
# reads a different part of the cloud texture); leaf scatter seed per shrub. Other WS13 shrubs untouched. UNVERIFIED.
import bpy, random, math
from mathutils import Vector
TAG='F347C'; random.seed(3473); OB=bpy.data.objects
a=math.radians(-13.55); U=Vector((math.cos(a),math.sin(a))); N=Vector((-U.y,U.x))
T=[]
for side in 'NS':
    bed=OB['WS330_Cole_walk_bed_%s_under_shrubs_UNVERIFIED'%side]
    ns=[v.co.xy.dot(N) for v in bed.data.vertices]; us=[v.co.xy.dot(U) for v in bed.data.vertices]
    for o in OB:
        if o.name.startswith(('WS13_','WS346_')) and ('Cole_SW_bed' in o.name or 'Cole_walk_bed' in o.name) and min(ns)-0.2<o.location.xy.dot(N)<max(ns)+0.2 and min(us)-0.2<o.location.xy.dot(U)<max(us)+0.2:
            T.append(o)
print(TAG,'shrubs',len(T),[o.name for o in T],flush=True)
assert len(T)==10
for o in T:
    src=o.data; me=src.copy(); me.name=o.name.replace('_UNVERIFIED','')+'_mesh_WS347'; o.data=me
    vs=me.vertices; z0=min(v.co.z for v in vs); z1=max(v.co.z for v in vs); zc=z0+0.45*(z1-z0); C=Vector((0,0,zc))
    lobes=[]
    for k in range(random.randint(3,4)):
        th=random.uniform(0,2*math.pi); el=random.uniform(-0.1,0.9)
        lobes.append((Vector((math.cos(th)*math.cos(el),math.sin(th)*math.cos(el),math.sin(el))),random.choice((-1,1))*random.uniform(0.12,0.22),random.uniform(1.5,3)))
    sq=Vector((random.uniform(0.8,1.2),random.uniform(0.8,1.2),random.uniform(0.8,1.15)))
    lean=Vector((random.uniform(-0.1,0.1),random.uniform(-0.1,0.1)))
    for v in vs:
        d=v.co-C; dn=d.normalized() if d.length>1e-6 else Vector((0,0,1))
        w=min(1.0,max(0.0,(v.co.z-z0)/(0.25*(z1-z0))))  # 0 at the base ring
        f=1.0+sum(amp*max(0.0,dn.dot(L))**p for (L,amp,p) in lobes)
        nd=Vector((d.x*sq.x,d.y*sq.y,d.z*sq.z))*f
        h=(v.co.z-z0)/(z1-z0)
        new=C+nd; new.x+=lean.x*h*(z1-z0); new.y+=lean.y*h*(z1-z0)
        v.co=v.co.lerp(new,w)
    me.update()
    for m in o.modifiers:
        if m.type=='DISPLACE': m.texture_coords='GLOBAL'
        if m.type=='NODES' and 'Socket_3' in m.keys(): m['Socket_3']=random.randint(1,9999)
    print(TAG,o.name,'mesh',me.name,'lobes',len(lobes),'squash',[round(x,2) for x in sq],'zmin',round(min(v.co.z for v in vs),3),'was',round(z0,3),flush=True)
