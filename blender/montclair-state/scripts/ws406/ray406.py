# ws406 ray probe (no save): what the Morehead west-walk eye camera sees along the dashed line across the entrance pavilion face.
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
c=Vector((-50,-35,137.25)); t=Vector((-34,-52,141.5)); lens=24; W,H=960,540
f=(t-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for px,py in [(160,62),(190,68),(220,73),(250,78),(280,83),(310,88),(340,93),(370,98),(400,103),(255,70),(255,90),(300,75),(300,95)]:
    x=(px/W-0.5)*36; y=(0.5-py/H)*36*H/W
    d=(f*lens+r*x+u*y).normalized()
    hit,loc,n,idx,o,m=sc.ray_cast(dg,c,d)
    print('RAY406',px,py,o.name[:50] if o else None,idx,tuple(round(a,2) for a in loc) if hit else None,tuple(round(a,2) for a in n) if hit else None,flush=True)
