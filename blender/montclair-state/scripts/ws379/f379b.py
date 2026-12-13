# ws379 f379b: old scan roof mesh poking through the north hip west part. 'Center for Computing and Information Science roof (LiDAR)'
# stands up to 0.5 m above the WS368 hip tile at u -3..-0.5, v 54..56 (insp379b.out, cells marked E) although the 2017 points there
# are 154.2-154.9 (lid379a.out). It also fills holes in the WS368 tile (deleting it opened them: insp379c.out, first f379b try), so
# instead its vertices inside u -4.4..1.2, v 49.6..56.7 (floor 153.98, under the 154.3-154.7 wall tops) (z > 153.9) are clamped to 3 cm under the refit roof surface.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
zW=lambda u: 156.21+0.45*u if u<0.3 else 1e9
zN=lambda v: min(156.90,156.6-0.67*(v-52.5))
z68=lambda v: 156.92-0.42*(v-49.5)
surf=lambda u,v: max(153.98,max(min(zW(u),z68(v)),min(zW(u),zN(v))))
o=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=o.matrix_world; mwi=mw.inverted()
n=0; mx=0
for v in o.data.vertices:
    p=mw@v.co; u,vv,z=uvz(p)
    if -4.4<u<1.2 and 49.6<vv<56.7 and z>153.9:
        s=surf(u,vv)-0.03
        if z>s: v.co=mwi@Vector((p.x,p.y,s)); n+=1; mx=max(mx,z-s)
o.data.update()
print('F379B old scan roof verts lowered',n,'max %.3f'%mx,flush=True)
