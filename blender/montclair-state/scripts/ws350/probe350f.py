# ws350 read-only: top-surface map (vertical rays) of ground/paving objects over the island N half; NONE = hole
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
dg=bpy.context.evaluated_depsgraph_get()
X0,X1,Y0,Y1=-233,-226,-258,-253.0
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
ab={n:i for i,n in enumerate(T)}
for n,i in ab.items(): print('KEY',chr(65+i),n)
for y in np.arange(-253.2,-258.01,-0.3):
    s='';zz=''
    for x in np.arange(-233,-226.4,0.3):
        best=None
        for n,t in T.items():
            h=t.ray_cast(Vector((x,y,200)),Vector((0,0,-1)))
            if h[0] and h[1].z>0.2 and (best is None or h[0].z>best[0]): best=(h[0].z,n)
        s+= chr(65+ab[best[1]]) if best else '.'; zz+=' %3d'%round((best[0]-120)*100) if best else ' ---'
    print('MAP %.1f %s %s'%(y,s,zz))
