# ws408 probe (no save): horizontal rays toward the Dickson wing's east wall at several heights; first hit object and its offset ds
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
K=0.07; S0=-169.37; d=Vector((-0.9976,0.0698,0)).normalized()
for z in [152.7,152.3,151.8,151.2,150.5,149.0,147.0]:
    row=[]
    for y in range(82,158,5):
        x=S0+K*y+4
        r=sc.ray_cast(dg,Vector((x,y,z)),d)
        row.append('%d:%s%+.2f'%(y,(r[4].name[:12] if r[0] else '-'),(r[1].x-K*r[1].y-S0) if r[0] else 0))
    print('R408B z',z,' '.join(row),flush=True)
