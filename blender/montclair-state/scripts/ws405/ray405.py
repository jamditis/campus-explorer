# ws405 ray probe (no save): from the NW close-up camera, what is hit along the N pavilion west eave strip (between barrel course and tile).
import bpy, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
cam=Vector((-4,124,163))
names=[o.name for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('Life Hall','Roof_'))]
T={}
dg=bpy.context.evaluated_depsgraph_get()
for nm in names:
    o=bpy.data.objects[nm]; me=o.data
    T[nm]=(BVHTree.FromPolygons([o.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons]),o)
for v in [90,92,94,96,98,100,102,104]:
    for u in [-8.3,-8.45,-8.6,-8.75,-8.9]:
        tgt=U*u+V*v; tgt.z=145.37-0.705*(-8.18-u)
        d=(tgt-cam).normalized(); best=None
        for nm,(t,o) in T.items():
            h=t.ray_cast(cam,d)
            if h[0] is not None and (best is None or h[3]<best[0]):
                mi=o.data.polygons[h[2]].material_index; best=(h[3],nm,mi,h[0].z)
        print('RAY405 v %d u %.2f'%(v,u),best[1][:40] if best else None,best[2] if best else '', '%.2f'%best[3] if best else '')
