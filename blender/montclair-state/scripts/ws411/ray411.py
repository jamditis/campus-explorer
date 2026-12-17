# ws410 ray probe (no save): from the NW-high top camera, cast rays through chosen pixels to see what draws the zigzag rim
import bpy, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
dg=bpy.context.evaluated_depsgraph_get()
cam=Vector(tuple(float(x) for x in os.environ['CAM'].split(','))); tgt=Vector(tuple(float(x) for x in os.environ['TGT'].split(',')))
lens=float(os.environ.get('LENS','45')); W,H=960,540
fwd=(tgt-cam).normalized(); right=fwd.cross(Vector((0,0,1))).normalized(); up=right.cross(fwd).normalized()
sw=36.0; sh=sw*H/W
hide=set(os.environ.get('HIDE','').split(','))
for px in os.environ['PX'].split(';'):
    x,y=[float(t) for t in px.split(',')]
    d=(fwd*lens + right*((x/W-0.5)*sw) + up*((0.5-y/H)*sh)).normalized()
    o=cam.copy(); hits=[]
    for k in range(6):
        ok,loc,nor,idx,obj,mat=bpy.context.scene.ray_cast(dg,o,d,distance=2000)
        if not ok: break
        import math
        A=math.radians(65.4-90)
        uu=loc.x*math.cos(A)+loc.y*math.sin(A); vv=-loc.x*math.sin(A)+loc.y*math.cos(A)
        me=obj.data if obj.type=='MESH' else None
        mn=(obj.original.data.materials[obj.original.data.polygons[idx].material_index].name if me and obj.original.data.materials and idx<len(obj.original.data.polygons) else '?')
        hits.append('%s%s z%.2f u%.2f v%.2f f%s n%.2f,%.2f,%.2f %s'%(obj.name[:40],'(hidden)' if obj.hide_render else '',loc.z,uu,vv,idx,nor.x,nor.y,nor.z,mn))
        if obj.hide_render or obj.name in hide: o=loc+d*0.01; continue
        break
    print('R411 px',px,'->',' | '.join(hits),flush=True)
