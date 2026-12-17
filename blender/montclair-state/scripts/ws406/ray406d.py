# ws406 ray probe (no save): what the dark line along Life Hall's N pavilion west eave is (W eave close-up camera).
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
c=Vector((5.84,106.91,150.50)); t=Vector((12.73,98.52,145.4)); lens=40; W,H=960,540
f=(t-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
for px,py in [(100,458),(100,462),(300,392),(300,396),(300,400),(500,326),(500,330),(500,334),(700,258),(700,262),(700,266)]:
    x=(px/W-0.5)*36; y=(0.5-py/H)*36*H/W
    d=(f*lens+r*x+u*y).normalized()
    hit,loc,n,idx,o,m=sc.ray_cast(dg,c,d)
    mat=o.data.materials[o.data.polygons[idx].material_index].name if (hit and o.type=='MESH' and idx<len(o.data.polygons) and o.data.materials) else ''
    print('RAY406D',px,py,o.name[:50] if o else None,idx,mat[:30],tuple(round(a,2) for a in loc) if hit else None,tuple(round(a,2) for a in n) if hit else None,flush=True)

c=Vector((-4,124,163)); t=Vector((19,96,146)); lens=35
f=(t-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
for px,py in [(220,300),(225,300),(230,300),(280,345),(285,345),(290,345),(340,390),(345,390),(350,390)]:
    x=(px/W-0.5)*36; y=(0.5-py/H)*36*H/W
    d=(f*lens+r*x+u*y).normalized()
    hit,loc,n,idx,o,m=sc.ray_cast(dg,c,d)
    print('RAY406D2',px,py,o.name[:50] if o else None,idx,tuple(round(a,2) for a in loc) if hit else None,tuple(round(a,2) for a in n) if hit else None,flush=True)
