# ws348 read-only: WS129 lot S curb / island curb / lawn apron profiles, modifiers
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
for o in bpy.data.objects:
    if o.name.startswith(('WS129','WS110_ground_patch','WS129f')):
        print('OBJ',o.name,len(o.data.vertices),[ (m.name,m.type) for m in o.modifiers], o.hide_render, tuple(round(v,2) for v in o.location))
def bvh(o):
    mw=o.matrix_world; return BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],[p.vertices for p in o.data.polygons if p.normal.z>0.3])
ob=lambda p: next(o for o in bpy.data.objects if o.name.startswith(p))
cS=ob('WS129_Chapin_S_lot_S_curb'); lot=ob('WS129_Chapin_S_lot_asphalt'); ap=ob('WS129f_lot_S_curb_lawn_apron'); gp=ob('WS110_ground_patch_S_of_y-238')
T={k:bvh(o) for k,o in (('curb',cS),('lot',lot),('apron',ap),('ground',gp))}
yS=lambda x:-255.5-0.233*(x+218.0)
def top(t,x,y):
    h=T[t].ray_cast(Vector((x,y,300)),Vector((0,0,-1)))[0]; return round(h.z,3) if h else None
print('x | lot(yS+0.3) | curbtop(yS-0.07) | apron(yS-0.4) | ground(yS-0.4) | ground(yS-1.5)')
for x in np.arange(-228.4,-201.9,1.0):
    y=yS(x); print(round(x,1), top('lot',x,y+0.3), top('curb',x,y-0.07), top('apron',x,y-0.4), top('ground',x,y-0.4), top('ground',x,y-1.5))
# curb top ring: verts with max z per x
mw=cS.matrix_world; V=np.array([tuple(mw@v.co) for v in cS.data.vertices]); print('curb verts',len(V))
