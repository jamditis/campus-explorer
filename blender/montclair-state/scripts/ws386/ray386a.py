# ws386 ray386a (read-only): up-rays under the moved north eave (NE corner, step, NW corner) to check for holes in the soffit.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
def ray(st,d,maxd=6.0):
    for _ in range(8):
        hit,loc,n,i,o,m=sc.ray_cast(dg,st,d,distance=maxd)
        if not hit: return None
        if o.hide_render or o.name.startswith(('Context_skirt','BD_farfield')): st=loc+d*0.005; continue
        me=o.data; mi=me.polygons[i].material_index if i<len(me.polygons) else -1
        return loc,o.name,(me.materials[mi].name if mi>=0 and me.materials and me.materials[mi] else 'None')
for u in (-4.78,-4.7,-4.5,-3.0,0.0,2.9,3.05,3.2,8.0,15.0,17.0,17.5,18.0,18.2):
    for v in (56.7,57.0,57.2,57.4,57.6):
        r=ray(W(u,v,152.6),Z)
        print('RAY386A u %.2f v %.2f -> %s'%(u,v,('%.3f %s %s'%(r[0].z,r[1][:28],r[2][:30]) if r else 'SKY')),flush=True)
for v in (56.0,56.5,57.0,57.5):
    for u in (18.15,18.25,18.32):
        r=ray(W(u,v,152.6),Z)
        print('RAY386A E u %.2f v %.2f -> %s'%(u,v,('%.3f %s %s'%(r[0].z,r[1][:28],r[2][:30]) if r else 'SKY')),flush=True)
