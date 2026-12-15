# ws399 insp399d (read-only): which object is under a pixel of the eye N walk view (cam 36,152,140 -> 58,105,146, 26 mm)
import bpy, os, math
from mathutils import Vector
exec(open('/workspace/nj-scenes/montclair-state/scripts/ws399/f399e.py').read())
cam=Vector((36,152,140)); tgt=Vector((58,105,146)); f=26/36.0
fw=(tgt-cam).normalized(); rt=fw.cross(Vector((0,0,1))).normalized(); up=rt.cross(fw)
dg=bpy.context.evaluated_depsgraph_get()
for px,py in [(330,285),(310,270),(350,300),(500,170),(560,180),(420,180)]:
    x=(px/960-0.5); y=(0.5-py/540)*540/960
    d=(fw*f+rt*x+up*y).normalized()
    hit,loc,nor,idx,ob,mx=bpy.context.scene.ray_cast(dg,cam,d)
    mat=None
    if hit and ob.type=='MESH':
        p=ob.data.polygons[idx] if idx<len(ob.data.polygons) else None
        mat=ob.material_slots[p.material_index].material.name if p and ob.material_slots else None
    print('INSP399D px',px,py,hit and ob.name,mat,tuple(round(c,2) for c in loc) if hit else None,flush=True)
import sys; sys.stdout.flush(); os._exit(0)
