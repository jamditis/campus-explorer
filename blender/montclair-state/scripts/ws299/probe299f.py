# ws299 probe (no save): ray-cast from the closeup camera to the SW deck edge to name the white zigzag wall
import bpy
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
cam=Vector((-201.5,-81.0,130.0)); seen={}
for i in range(41):
    x=-199.2+i*0.12
    for dzz in (0.0,0.15,0.3,0.45):
        for off in (-0.3,0.0,0.3):
            y=-73.5-2*(x+198.5)+off; p=Vector((x,y,128.35+dzz))
            ok,loc,nor,idx,ob,mx=sc.ray_cast(dg,cam,(p-cam).normalized(),distance=60)
            if ok:
                k=ob.name; s=seen.setdefault(k,[0,[]]); s[0]+=1
                if len(s[1])<6: s[1].append((round(loc.x,2),round(loc.y,2),round(loc.z,2),round(nor.z,2)))
for k,v in sorted(seen.items(),key=lambda t:-t[1][0]): print('HIT',k,v[0],v[1])
