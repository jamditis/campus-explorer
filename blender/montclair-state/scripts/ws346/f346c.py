# ws346 f346c (#245): the two walk beds east of the round plaza (WS330_Cole_walk_bed_N/S_under_shrubs_UNVERIFIED) carry four
# WS13 shrubs each, spaced ~2.6 m, with 1.6-2.4 m of bare mulch at the bed ends (the S bed's east end reads bare at eye level).
# Joe's aerial A (refs/joe/joe_20261109_cole_plaza_aerial_A.png, Google 3D, date unknown) shows both strips lined with small
# shrubs over their full length, so: one linked-duplicate shrub (alternating boxwood/azalea, scale 0.7-0.8, random turn) on
# the bed centre line at each bed end where the end gap is > 1.5 m, 0.9 m in from the end; base set like the existing shrubs
# (same offset below the bed top); then all shrubs in each bed re-spaced evenly along the bed (0.9 m in from each end),
# keeping their order and cross-bed offset, base re-set on the bed top (a first try that only added the end shrubs left
# them 1.1-1.5 m from the next one against ~2.6 m elsewhere). Positions UNVERIFIED (aerial is warped and not countable shrub by shrub).
import bpy, bmesh, random, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F346C'; random.seed(3463); OB=bpy.data.objects
SH=[o for o in OB if o.name.startswith('WS13_') and 'Cole_SW_bed_' in o.name and (o.name.startswith('WS13_Azalea') or o.name.startswith('WS13_Boxwood'))]
col=bpy.data.collections['WS13_Cole_SW_bed_shrubs_20261109']
a=math.radians(-13.55); U=Vector((math.cos(a),math.sin(a))); N=Vector((-U.y,U.x))
new=[]
for side in ('N','S'):
    bed=OB['WS330_Cole_walk_bed_%s_under_shrubs_UNVERIFIED'%side]; assert bed.matrix_world.is_identity
    b=bmesh.new(); b.from_mesh(bed.data); T=BVHTree.FromBMesh(b)
    us=[v.co.xy.dot(U) for v in b.verts]; ns=[v.co.xy.dot(N) for v in b.verts]; b.free()
    u0,u1=min(us),max(us); nc=(min(ns)+max(ns))/2
    def top(xy):
        r=T.ray_cast(Vector((xy.x,xy.y,200.0)),Vector((0,0,-1)),200.0); return None if r[0] is None else r[0].z
    mine=[o for o in SH if min(ns)-0.2<o.location.xy.dot(N)<max(ns)+0.2 and u0-0.2<o.location.xy.dot(U)<u1+0.2]
    su=sorted(o.location.xy.dot(U) for o in mine)
    off=[o.location.z-top(o.location.xy) for o in mine]; off=sum(off)/len(off)
    print(TAG,side,'bed u',round(u0,2),round(u1,2),'shrubs u',[round(x,2) for x in su],'z off',round(off,3),flush=True)
    for end,gap,uu in (('W',su[0]-u0,u0+0.9),('E',u1-su[-1],u1-0.9)):
        if gap<1.5: continue
        nn=sum(o.location.xy.dot(N) for o in mine)/len(mine)
        xy=U*uu+N*(0.5*nn+0.5*nc); z=top(xy)
        if z is None: print(TAG,'no bed at',side,end); continue
        kind='Boxwood' if (len(new)%2==0) else 'Azalea'
        src=[o for o in mine if kind in o.name][0]
        ob=src.copy(); ob.name='WS346_%s_Cole_walk_bed_%s_%s_end_UNVERIFIED'%(kind,side,end); col.objects.link(ob)
        s=random.uniform(0.7,0.8); ob.scale=(s,s,s*random.uniform(0.85,0.95))
        ob.location=Vector((xy.x,xy.y,z+off)); ob.rotation_euler=(0,0,random.uniform(0,2*math.pi))
        try:
            for m in ob.modifiers:
                if (src.name,m.name) in _OFF: _OFF.append((ob.name,m.name))
        except NameError: pass
        new.append(ob.name); print(TAG,'added',ob.name,'from',src.name,'gap',round(gap,2),'at',[round(v,2) for v in ob.location],flush=True)
    allb=sorted([o for o in SH if o in mine]+[OB[n] for n in new if n.startswith('WS346_') and '_%s_'%side in n and OB[n].name.find('walk_bed_%s'%side)>0],key=lambda o:o.location.xy.dot(U))
    k=len(allb); ua,ub=u0+0.9,u1-0.9
    for j,o in enumerate(allb):
        uo=o.location.xy.dot(U); no=o.location.xy.dot(N); un=ua+(ub-ua)*j/(k-1)
        oz=o.location.z-top(o.location.xy); xy=U*un+N*no; z=top(xy)
        o.location=Vector((xy.x,xy.y,z+oz)); print(TAG,side,'respaced',o.name,'u',round(uo,2),'->',round(un,2),flush=True)
print(TAG,'new',new,flush=True)
