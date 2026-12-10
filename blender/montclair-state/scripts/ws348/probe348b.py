# ws348 read-only: stack of surfaces across the WS128 drive N curb / WS129b mulch strip at x -227.5..-224.5 (dark gap in the eye render)
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
objs=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name.startswith(('WS128','WS129b','WS113_terrain','Terrain_LiDAR_DTM_1m','WS110_ground','WS129_'))]
T={}
for o in objs:
    ev=o.name.startswith(('WS113_terrain','Terrain_LiDAR','WS110_ground'))
    if ev:
        for m in o.modifiers: m.show_viewport=True
        dg.update(); me=o.evaluated_get(dg).to_mesh()
    else: me=o.data
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<-229 or min(v.x for v in bb)>-223 or max(v.y for v in bb)<-242 or min(v.y for v in bb)>-238: 
        continue
    mw=o.matrix_world; T[o.name[:44]]=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[p.vertices for p in me.polygons])
print('P348B objs',list(T))
for x in (-227.0,-226.5,-226.0,-225.5,-225.0):
    for y in np.arange(-240.8,-238.9,0.1):
        hits=[]
        for n,t in T.items():
            h=t.ray_cast(Vector((x,y,300)),Vector((0,0,-1)))
            if h[0]: hits.append((round(h[0].z,3),n[:22]))
        hits.sort(reverse=True); print('P348B',x,round(y,2),hits[:4])
