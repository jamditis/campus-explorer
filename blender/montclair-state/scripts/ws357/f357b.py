# ws357 f357b: after f357a removed the old strip, the CCIS LiDAR roof eave showed a sag under the new soffit (insp357b: eave edge at u 17.83 dips to 153.55/153.23 around v 14.2,
# a pale wedge + dark fascia line in the close-up). Photo 09 shows one straight soffit. Lift the roof's base-mesh verts in u 16.9..17.95, v 8.45..20.25 below 154.21 into the
# ws356 slab (soffit 154.20, top 154.54-154.70): z' = 154.22 + (z-153.20)*0.05 (keeps order, no zero-area faces). Hidden inside the slab or the building.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
ob=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=ob.matrix_world; mi=mw.inverted()
n=0; lo=99
for vt in ob.data.vertices:
    w=mw@vt.co; d=Vector((w.x,w.y,0))-O; u=d.dot(U); v=d.dot(V)
    if 16.9<u<17.95 and 8.45<v<20.25 and w.z<154.21:
        lo=min(lo,w.z); w2=Vector((w.x,w.y,154.22+(w.z-153.20)*0.05)); vt.co=mi@w2; n+=1
ob.data.update()
print('F357B lifted',n)
assert 0<n<60, n
