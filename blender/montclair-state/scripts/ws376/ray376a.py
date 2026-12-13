# ws376: downward ray-cast grid over the CCIS high block (u -2..14, v 20..60), first two hits (z, object) on the evaluated main scene.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get()
names={}
def tag(n):
    if n not in names: names[n]=chr(65+len(names)) if len(names)<26 else chr(97+len(names)-26)
    return names[n]
import sys
us=[x*0.5 for x in range(-4,29)]
print('RAY v\\u '+''.join('%10.1f'%u for u in us))
for vv in [x*1.0 for x in range(60,19,-1)]:
    row=''
    for uu in us:
        hit,loc,nrm,idx,ob,mx=sc.ray_cast(dg,W(uu,vv,175),Vector((0,0,-1)))
        row+=('%7.2f:%s '%(loc.z,tag(ob.name)) if hit and loc.z>135 else '     -    ')
    print('RAY %5.1f '%vv+row,flush=True)
for n,t in names.items(): print('KEY',t,n)
