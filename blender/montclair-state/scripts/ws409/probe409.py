# ws409 probe (no save): rays from the ws408 NE-lawn eye camera through chosen pixels; report hit stacks
import bpy, os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def cam_rays(c,t,lens,pix,W=960,H=540):
    c=Vector(c); f=(Vector(t)-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); u=r.cross(f)
    out=[]
    for px,py in pix:
        sx=(px/W-.5)*36/lens; sy=(.5-py/H)*36*H/W/lens
        out.append(((px,py),c,(f+r*sx+u*sy).normalized()))
    return out
def stack(o,d,n=4):
    res=[]; o=Vector(o)
    for i in range(n):
        h=sc.ray_cast(dg,o,d)
        if not h[0]: break
        ob=h[4]; mi=h[3]
        try: mat=ob.material_slots[ob.data.polygons[mi].material_index].name if ob.type=='MESH' and mi<len(ob.data.polygons) else '?'
        except Exception: mat='?'
        res.append('%s|%s @(%.2f,%.2f,%.2f) n(%.2f,%.2f,%.2f)'%(ob.name[:45],mat[:25],h[1].x,h[1].y,h[1].z,h[2].x,h[2].y,h[2].z))
        o=h[1]+d*0.005
    return res
SETS={'NE':((-112,166,139),(-140,130,144),26,[(100,430),(300,400),(400,420),(520,425),(650,455),(800,480),(800,400),(150,372),(620,185),(650,180),(700,176),(600,178),(560,200)])}
for k,(c,t,l,pix) in SETS.items():
    for p,o,d in cam_rays(c,t,l,pix):
        print('P409',k,p,' || '.join(stack(o,d,3)),flush=True)
