# ws372 probe (read-only, copy of probe371): subset-append like subrend305, then ray-cast camera pixels and print the hit object / material / point.
import bpy, os, json
from mathutils import Vector
S='/workspace/nj-scenes/montclair-state/scripts/'
src=open(S+'ws305/subrend305.py').read().split("for f in os.environ.get('CHAIN'")[0]
exec(src)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
cx,cy,cz,tx,ty,tz,fl=[float(a) for a in os.environ['CAM'].split(',')]
c=Vector((cx,cy,cz)); f=(Vector((tx,ty,tz))-c).normalized(); r=f.cross(Vector((0,0,1))).normalized(); up=r.cross(f)
W,H=float(os.environ.get('IW','704')),float(os.environ.get('IH','396'))
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
for pp in os.environ['PIX'].split(';'):
    px,py=map(float,pp.split(','))
    sx=(px/W-0.5)*36; sy=(0.5-py/H)*36*H/W
    d=(f*fl+r*sx+up*sy).normalized()
    ok,loc,nor,idx,ob,mx=bpy.context.scene.ray_cast(dg,c,d)
    if ok:
        mat='?'
        try:
            me=ob.evaluated_get(dg).data; mi=me.polygons[idx].material_index; mat=me.materials[mi].name if me.materials else '-'
        except Exception as e: mat='err'
        dd=loc-O; print('HIT %s px(%g,%g) obj=%s face=%d mat=%s loc=(%.2f,%.2f,%.2f) u=%.2f v=%.2f n=(%.2f,%.2f,%.2f) dist=%.1f'%(pp,px,py,ob.name,idx,mat,loc.x,loc.y,loc.z,dd.dot(U),dd.dot(V),nor.x,nor.y,nor.z,(loc-c).length),flush=True)
    else: print('HIT %s none'%pp,flush=True)
