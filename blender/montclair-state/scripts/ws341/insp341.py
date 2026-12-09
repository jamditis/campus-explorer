import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
F='/workspace/nj-scenes/montclair-state/montclair_state.blend'
names=['Susan A. Cole Hall walls','Susan A. Cole Hall roof (LiDAR)','Eave drip / moss streaks on stucco (3g)']
with bpy.data.libraries.load(F) as (a,b): b.objects=[n for n in names if n in a.objects]
O={o.name:o for o in b.objects}
w=O[names[0]]; rf=O[names[1]]
def bvh(o):
    me=o.data; M=o.matrix_world
    return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
RB=bvh(rf); M=w.matrix_world; n3=M.to_3x3()
for p in w.data.polygons:
    c=M@p.center
    if not (-100<c.x<-78 and -95<c.y<-66): continue
    n=(n3@p.normal); n.z=0; n.normalize()
    cov=[]
    for d in (1.5,-1.5):
        q=Vector((c.x+n.x*d,c.y+n.y*d,160)); h=RB.ray_cast(q,Vector((0,0,-1)))
        cov.append(h[0] is not None)
    print('P',p.index,'c',round(c.x,1),round(c.y,1),'n',round(n.x,2),round(n.y,2),'roof+n',cov[0],'roof-n',cov[1],'mi',p.material_index)
d=O.get(names[2])
if d:
    DM=d.matrix_world; k=0
    for p in d.data.polygons:
        c=DM@p.center
        if -87<c.x<-84 and -91<c.y<-80:
            k+=1
            if k<6: print('D',p.index,[tuple(round(x,2) for x in DM@d.data.vertices[i].co) for i in p.vertices])
    print('D count',k,'users',d.data.users,'mods',[m.type for m in d.modifiers])
