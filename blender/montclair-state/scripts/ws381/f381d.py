# ws381 f381d: corner tile lapping past the north cap's west end (NW corner check renders/test 2044: the WS379 west slope patch runs
# to u -4.6 at v 55.9..56.2 while the WS380 cap stops at u -4.25). Move the cap's west end verts (u -4.25) to u -4.62 so the cap
# covers the tile end at the corner (tile there 154.14-154.30, cap 154.18-154.365).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
o=bpy.data.objects['WS380_CCIS_N_eave_coping_cap_W_of_step_UNVERIFIED']; mw=o.matrix_world; mwi=mw.inverted(); n=0
for v in o.data.vertices:
    u,vv,z=uvz(mw@v.co)
    if abs(u+4.25)<0.02: v.co=mwi@W(-4.62,vv,z); n+=1
o.data.update(); print('F381D cap west end verts moved',n,flush=True)
