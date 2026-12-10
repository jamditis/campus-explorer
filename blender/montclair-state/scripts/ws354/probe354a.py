import bpy
from mathutils import Vector
print('P objs in lot box')
for o in bpy.data.objects:
    if o.type!='MESH': continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    x0=min(b.x for b in bb);x1=max(b.x for b in bb);y0=min(b.y for b in bb);y1=max(b.y for b in bb)
    if x1>-255 and x0<-175 and y1>-275 and y0<-225 and (x1-x0)<120 and (y1-y0)<60:
        print('P',o.name[:60],'x %.1f..%.1f y %.1f..%.1f'%(x0,x1,y0,y1),'zb %.2f..%.2f'%(min(b.z for b in bb),max(b.z for b in bb)),len(o.data.vertices),[m.name for m in o.modifiers][:2])
