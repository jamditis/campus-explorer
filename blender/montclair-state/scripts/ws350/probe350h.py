# ws350 read-only: per-object first hit along camera rays (VA, SE eye) to find the see-through slot behind the island
import bpy, numpy as np, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
X0,X1,Y0,Y1=-232,-222,-258,-252
T={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or not o.data.vertices or o.name.startswith(('T_','BD_','Context')): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<X0 or min(v.x for v in bb)>X1 or max(v.y for v in bb)<Y0 or min(v.y for v in bb)>Y1: continue
    if len(o.data.vertices)>3e5: continue
    fl=[]
    for m in o.modifiers:
        if not m.show_viewport and m.show_render: m.show_viewport=True; fl.append(m)
    dg.update(); me=o.evaluated_get(dg).to_mesh(); mw=o.matrix_world
    T[o.name[:44]]=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons])
    o.evaluated_get(dg).to_mesh_clear()
    for m in fl: m.show_viewport=False
print('OBJS',len(T),list(T))
cx,cy,cz,tx,ty,tz,fl_=[float(a) for a in os.environ['CAM'].split(',')]
q=(Vector((tx,ty,tz))-Vector((cx,cy,cz))).to_track_quat('-Z','Y'); O=Vector((cx,cy,cz)); W,H=704,396; k=18/fl_/(W/2)
for py in [int(v) for v in os.environ['PYS'].split()]:
  for px in [int(v) for v in os.environ['PXS'].split()]:
    d=q@Vector(((px+0.5-W/2)*k,(H/2-py-0.5)*k,-1)); d.normalize()
    hs=[]
    for n,t in T.items():
        h=t.ray_cast(O,d)
        if h[0]: hs.append((round(h[3],2),n[:30],tuple(round(c,2) for c in h[0]),round(h[1].z,2)))
    hs.sort()
    print('RAYH',px,py,hs[:4],flush=True)
