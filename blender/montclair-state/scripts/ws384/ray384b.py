# ws384 ray384b (read-only): faint white fleck at the foot of the step cheek near the north eave (test 0438, ws383 test 0251)
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['FILE'])
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
cx,cy,cz,tx,ty,tz,fl=31.2,257.1,158.0,26.62,243.83,154.3,40
C=Vector((cx,cy,cz)); q=(Vector((tx,ty,tz))-C).to_track_quat('-Z','Y')
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
for y in range(168,190,2):
    for x in range(142,156,2):
        d=q@Vector((((x+0.5)/704-0.5)*36/fl, (0.5-(y+0.5)/396)*36*396/704/fl, -1)).normalized()
        st=C; out='-'
        for _ in range(6):
            hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d)
            if not hit: break
            if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield')): st=loc+d*0.01; continue
            u,v,z=uvz(loc); me=ob.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
            mn=me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else None
            out='%s f%d %s (%.2f,%.2f,%.3f)'%(ob.name[:40],i,mn,u,v,z); break
        print('R384B x%d y%d %s'%(x,y,out),flush=True)
