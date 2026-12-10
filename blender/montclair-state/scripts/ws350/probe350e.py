# ws350 read-only: top-surface map (vertical rays) of ground/paving objects over the island N half; NONE = hole
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
X0,X1,Y0,Y1=-238,-227,-252,-245.5
T={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or not o.data.vertices or o.name.startswith(('T_','BD_','Context','MID_','Roads_OSM','Footpaths_OSM')): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<X0 or min(v.x for v in bb)>X1 or max(v.y for v in bb)<Y0 or min(v.y for v in bb)>Y1: continue
    fl=[]
    for m in o.modifiers:
        if not m.show_viewport and m.show_render: m.show_viewport=True; fl.append(m)
    dg.update(); me=o.evaluated_get(dg).to_mesh(); mw=o.matrix_world
    T[o.name]=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons])
    o.evaluated_get(dg).to_mesh_clear()
    for m in fl: m.show_viewport=False
O=Vector((-223.5,-258.0,121.7)); P=Vector((-234.67,-245.64,119.65))
for t in np.arange(0.6,1.001,0.02):
    p=O.lerp(P,t); out=[]
    for n,tt in T.items():
        zs=[]; org=Vector((p.x,p.y,200))
        for _ in range(4):
            h=tt.ray_cast(org,Vector((0,0,-1)))
            if not h[0]: break
            zs.append(round(h[0].z,3)); org=h[0]-Vector((0,0,0.002))
        if zs: out.append((n[:12],zs))
    print('PATH %.2f x %.2f y %.2f rayz %.3f'%(t,p.x,p.y,p.z),out)
