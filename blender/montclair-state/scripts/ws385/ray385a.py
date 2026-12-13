# ws385 ray385a (read-only): CCIS high block west eave: wall line, fascia, soffit and roof edge along v 20..57
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['FILE'])
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def ray(st,d,maxd=30):
    for _ in range(8):
        hit,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return '-'
        if ob.hide_render or ob.name.startswith(('Context_skirt','BD_farfield')): st=loc+d*0.005; continue
        me=ob.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
        mn=me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else None
        u,v,z=uvz(loc); return '%s|%s (%.2f,%.2f,%.3f)'%(ob.name[:42],(mn or '')[:34],u,v,z)
    return '?'
for v in [x*1.5 for x in range(14,39)]:
    for z in (150.0,153.0,153.8):
        print('R385A v%.1f in z%.1f'%(v,z),ray(W(-12,v,z),U),flush=True)
    for u in (-3.6,-4.0,-4.3,-4.6,-4.9,-5.3):
        print('R385A v%.1f up u%.1f'%(v,u),ray(W(u,v,152.0),Z,6),flush=True)
    for u in (-3.0,-4.0,-4.5,-5.0,-5.5):
        print('R385A v%.1f down u%.1f'%(v,u),ray(W(u,v,162.0),-Z,12),flush=True)
