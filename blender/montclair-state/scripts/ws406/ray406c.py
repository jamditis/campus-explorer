# ws406 ray probe (no save): the dark diagonal band across School of Communication and Media's south and east walls.
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def probe(tag,c,t,lens,pix,W=960,H=540):
    c=Vector(c); t=Vector(t); f=(t-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
    for px,py in pix:
        x=(px/W-0.5)*36; y=(0.5-py/H)*36*H/W
        d=(f*lens+r*x+u*y).normalized()
        hit,loc,n,idx,o,m=sc.ray_cast(dg,c,d)
        print('RAY406C',tag,px,py,o.name[:55] if o else None,idx,tuple(round(a,2) for a in loc) if hit else None,tuple(round(a,2) for a in n) if hit else None,flush=True)
probe('SE',(45,-70,180),(-5,-10,146),35,[(400,325),(420,340),(450,360),(480,380),(510,400),(540,420),(570,440),(585,455),(440,330),(500,370)])
probe('SW',(-60,-60,180),(-5,-10,146),35,[(560,290),(600,285),(620,285),(660,282),(700,278),(740,272),(760,270),(650,290),(650,275)])
