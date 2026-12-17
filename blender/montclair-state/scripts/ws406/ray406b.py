# ws406 ray probe (no save): which building carries the wavy red tile band behind Morehead in the SW oblique.
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
c=Vector((-85,-95,185)); t=Vector((-24,-44,146)); lens=35; W,H=960,540
f=(t-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for px,py in [(400,135),(440,140),(480,145),(520,140),(560,135),(470,165),(520,160),(300,150),(250,140),(200,120),(150,85),(120,40)]:
    x=(px/W-0.5)*36; y=(0.5-py/H)*36*H/W
    d=(f*lens+r*x+u*y).normalized()
    hit,loc,n,idx,o,m=sc.ray_cast(dg,c,d)
    print('RAY406B',px,py,o.name[:50] if o else None,idx,tuple(round(a,2) for a in loc) if hit else None,tuple(round(a,2) for a in n) if hit else None,flush=True)
