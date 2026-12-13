# ws384 ray384a (read-only): dark notch in the soffit at the CCIS high block NE corner (tests 0433/0434)
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['FILE'])
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
cx,cy,cz,tx,ty,tz,fl=55.90,241.05,150.5,41.05,234.37,153.4,35
C=Vector((cx,cy,cz)); q=(Vector((tx,ty,tz))-C).to_track_quat('-Z','Y')
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
for y in range(116,142,3):
    for x in range(362,412,6):
        d=q@Vector((((x+0.5)/704-0.5)*36/fl, (0.5-(y+0.5)/396)*36*396/704/fl, -1)).normalized()
        st=C; out='-'
        for _ in range(6):
            hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d)
            if not hit: break
            if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield')): st=loc+d*0.01; continue
            u,v,z=uvz(loc); me=ob.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
            mn=me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else None
            out='%s f%d %s (%.2f,%.2f,%.3f)'%(ob.name[:40],i,mn,u,v,z); break
        print('R384A x%d y%d %s'%(x,y,out),flush=True)
