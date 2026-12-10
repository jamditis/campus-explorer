import bpy
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
c=Vector((33.9,176.5,140.4))
for tgt in ((21.3,192.5,138.8),(21.6,193.2,139.0),(21.9,193.8,139.2),(21.5,193.0,139.35)):
    d=(Vector(tgt)-c).normalized(); org=c.copy(); hs=[]
    for k in range(5):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,org,d)
        if not ok: break
        me=ob.data; mat=me.materials[me.polygons[i].material_index].name if me.materials else None
        hs.append('%s|%s|(%.2f,%.2f,%.2f)|n(%.2f,%.2f,%.2f)'%(ob.name[:40],mat,loc.x,loc.y,loc.z,n.x,n.y,n.z)); org=loc+d*0.003
    print('E',tgt,hs)
