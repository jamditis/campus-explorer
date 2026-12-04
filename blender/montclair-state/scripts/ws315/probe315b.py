import bpy, os
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
BX=(-12,8,258,272)
@persistent
def cull(*a):
    n=0
    for o in bpy.data.objects:
        if o.type not in ('MESH','CURVE','POINTCLOUD'): continue
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        xs=[v.x for v in bb]; ys=[v.y for v in bb]
        if max(xs)<BX[0] or min(xs)>BX[1] or max(ys)<BX[2] or min(ys)>BX[3]:
            o.hide_viewport=True
        else: n+=1
    print('KEEP',n,flush=True)
bpy.app.handlers.load_post.append(cull)
bpy.ops.wm.open_mainfile(filepath=os.environ['F'])
dg=bpy.context.evaluated_depsgraph_get()
pts=[(s,d) for s in (float(x) for x in os.environ.get("PS","1.6,2.5,3.5,4.5,5.5,6.5,8,12").split(",")) for d in (1.0,1.5,2.5,4,6)]
res={}
for o in bpy.data.objects:
    if o.hide_viewport or o.type!='MESH': continue
    oe=o.evaluated_get(dg)
    try: me=oe.to_mesh()
    except Exception: continue
    if not me or len(me.polygons)==0: oe.to_mesh_clear(); continue
    mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear()
    for s,d in pts:
        r=t.ray_cast(W(s,d,145),Vector((0,0,-1)),12)
        if r[0] is not None and r[0].z>136.3: res.setdefault((s,d),[]).append((round(r[0].z,2),o.name[:40]))
for k in pts:
    print('P',k,sorted(res.get(k,[]),reverse=True)[:4])
