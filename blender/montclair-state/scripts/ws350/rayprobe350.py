# ws350 read-only: cutrend189 setup, then ray-cast pixel grid (704x396 frame, sensor 36) instead of rendering
import bpy, os
from mathutils import Vector
sc=bpy.context.scene
cx0,cx1,cy0,cy1=map(float,os.environ['CULL'].split(','))
HIDE=os.environ.get('HIDE','Context_skirt|BD_farfield').split('|')
for o in sc.objects:
    if o.type in ('CAMERA','LIGHT'): continue
    if any(h and o.name.startswith(h) for h in HIDE): o.hide_render=True; o.hide_viewport=True; continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]; xs=[v.x for v in bb]; ys=[v.y for v in bb]
    if max(xs)<cx0 or min(xs)>cx1 or max(ys)<cy0 or min(ys)>cy1: o.hide_render=True; o.hide_viewport=True
    if o.hide_render: o.hide_viewport=True
cx,cy,cz,tx,ty,tz,fl=[float(a) for a in os.environ['CAM'].split(',')]
q=(Vector((tx,ty,tz))-Vector((cx,cy,cz))).to_track_quat('-Z','Y'); O=Vector((cx,cy,cz))
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
W,H=704,396; k=18.0/fl/(W/2)
for py in [int(v) for v in os.environ.get('PYS','130 140 145 150 155 160 170').split()]:
    for px in [int(v) for v in os.environ.get('PXS','300 360 420 480 540 600').split()]:
        d=q@Vector(((px+0.5-W/2)*k,(H/2-py-0.5)*k,-1)); d.normalize()
        ok,loc,nor,idx,ob,mx=sc.ray_cast(dg,O,d)
        print('RAY',px,py,(ob.name[:48] if ok else None),tuple(round(c,3) for c in loc) if ok else '',round(nor.z,2) if ok else '',flush=True)
