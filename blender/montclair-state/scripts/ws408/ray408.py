# ws408 probe (no save): what the down rays hit across the Dickson wing's east line
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for y in range(84,158,6):
    row=[]
    for ds in [-2.5,-2.0,-1.5,-1.0,-0.6,-0.3,-0.1,0.1,0.4,0.8]:
        x=-169.37+0.07*y+ds
        r=sc.ray_cast(dg,Vector((x,y,170)),Vector((0,0,-1)))
        row.append('%+.1f:%s@%.2f'%(ds,(r[4].name[:22] if r[0] else '-'),r[1].z if r[0] else 0))
    print('R408 y',y,' | '.join(row),flush=True)
