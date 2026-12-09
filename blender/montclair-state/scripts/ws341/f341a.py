# ws341 f341a (merge208 CHAIN, on ws340c): the eave drip / moss streak decal strips on the Cole east block's east end wall (court side,
# 1 cm proud) were placed under the OLD stepped wall tops (140.95 / 139.72), so after f340a levelled the tops to 142.93 they hung as
# dark jagged shards mid-wall in the north-lawn view. Each strip on that wall now spans 140.82-141.72, like the full-height strips.
import bpy
TAG='F341A'; d=bpy.data.objects['Eave drip / moss streaks on stucco (3g)']; me=d.data; M=d.matrix_world; Mi=M.inverted()
assert me.users==1
n=0; seen=set()
for p in me.polygons:
    c=M@p.center
    if not (-87<c.x<-84.2 and -91<c.y<-80.9): continue
    zs=[(M@me.vertices[i].co).z for i in p.vertices]; z0,z1=min(zs),max(zs)
    if abs(z1-z0-0.9)>0.05: print(TAG,'skip odd strip',p.index,round(z0,2),round(z1,2)); continue
    for i in p.vertices:
        if i in seen: continue
        q=M@me.vertices[i].co; q.z=141.72 if q.z>(z0+z1)/2 else 140.82; me.vertices[i].co=Mi@q; seen.add(i)
    n+=1; print(TAG,'strip',p.index,'was',round(z0,2),round(z1,2),flush=True)
me.update(); print(TAG,'strips set',n,flush=True); assert 5<=n<=9
