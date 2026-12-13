# ws387 insp387b (read-only): pixel rays from the NE close-up camera (V4) through the dark slot under the NE hip apex
# (image x 360..425, y 112..140 of the 704x396 WIP) to find what the slot is.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
cam=Vector((55.90,241.05,150.5)); tg=Vector((41.05,234.37,153.4))
f=(tg-cam).normalized(); r=f.cross(Vector((0,0,1))).normalized(); up=r.cross(f)
W,H=704,396
for y in range(108,146,4):
    for x in range(355,430,6):
        nx=(x+0.5)/W-0.5; ny=(0.5-(y+0.5)/H)*H/W
        d=(f+r*(nx*36/35)+up*(ny*36/35)).normalized()
        hit,loc,n,i,o,m=sc.ray_cast(dg,cam,d,distance=120)
        if not hit: print('INSP387B x %d y %d SKY'%(x,y),flush=True); continue
        mm=o.data.materials[o.data.polygons[i].material_index].name if o.type=='MESH' and o.data.materials and i<len(o.data.polygons) else '?'
        u,v,z=uvz(loc)
        print('INSP387B x %d y %d u %.2f v %.2f z %.2f %s | %s f%d back %s nz %.2f'%(x,y,u,v,z,o.name[:36],mm[:28],i,n.dot(d)>0,n.z),flush=True)
