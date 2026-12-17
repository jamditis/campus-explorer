# ws409 probe b (no save): Dickson low block north edge (y~149) wall tops vs roof edge; wing NE corner sliver
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if min(v.x for v in bb)<-128 and max(v.x for v in bb)>-160 and min(v.y for v in bb)<152 and max(v.y for v in bb)>146 and min(v.z for v in bb)<147 and max(v.z for v in bb)>143 and (max(v.x for v in bb)-min(v.x for v in bb))<400:
        print('B409',o.name,'x %.1f..%.1f y %.1f..%.1f z %.2f..%.2f'%(min(v.x for v in bb),max(v.x for v in bb),min(v.y for v in bb),max(v.y for v in bb),min(v.z for v in bb),max(v.z for v in bb)),flush=True)
def hit(o,d):
    h=sc.ray_cast(dg,Vector(o),Vector(d).normalized())
    return ('%s@(%.2f,%.2f,%.2f)'%(h[4].name[:22],h[1].x,h[1].y,h[1].z)) if h[0] else '-'
for z in [144.0,144.6,145.0,145.2,145.5,145.9,146.2]:
    print('S409 z',z,' | '.join('%d:%s'%(x,hit((x,156,z),(0,-1,0))) for x in range(-157,-128,3)),flush=True)
# east face, rays toward west
for z in [144.6,145.0,145.2,145.5,145.9]:
    print('E409 z',z,' | '.join('%d:%s'%(y,hit((-124,y,z),(-1,0.07,0))) for y in range(132,152,2)),flush=True)
# wing NE corner: rays west at step line north end
for z in [146,148,150,152,152.4]:
    print('W409 z',z,' | '.join('%.1f:%s'%(y,hit((-150,y,z),(-0.9976,0.0698,0))) for y in [150,154,156,157,157.5,158,158.3,158.8,159.5]),flush=True)
for z in [146,148,150,152,152.4]:
    print('N409 z',z,' | '.join('%d:%s'%(x,hit((x,166,z),(0,-1,0))) for x in range(-170,-150,2)),flush=True)
