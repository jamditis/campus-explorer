# ws359 insp359c: ray casts toward the facade (-U) through the arch at the old head line, on ws359a: first hit object/material per height
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for v in (17.0,17.78):
    for z in (153.90,154.00,154.10,154.15,154.20,154.25,154.35,154.5,154.65):
        org=P(19.5,v,z); hit,loc,nor,idx,o,mx=sc.ray_cast(dg,org,-U)
        if hit:
            d=loc-O; u=d.dot(U); m=o.data.materials[o.data.polygons[idx].material_index].name if o.type=='MESH' and o.data.materials else '-'
            print('R v %.2f z %.2f -> %s | %s u %.3f'%(v,z,o.name[:55],m,u))
        else: print('R v %.2f z %.2f miss'%(v,z))
