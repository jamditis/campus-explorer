import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy.app.handlers import persistent
@persistent
def _off(*a):
    for o in bpy.data.objects:
        for m in o.modifiers: m.show_viewport=False
bpy.app.handlers.load_post.append(_off)
bpy.ops.wm.open_mainfile(filepath='/workspace/nj-scenes/montclair-state/montclair_state_ws310a.blend')
dg=bpy.context.evaluated_depsgraph_get()
S=bpy.data.objects['WS310_Kasser_E_plaza_paving_over_lawn_PH02_ORTHO_UNVERIFIED']; B=bpy.data.objects['WS310_Kasser_E_stair_foot_brick_band_PH02_UNVERIFIED']
K=bpy.data.objects['Alexander Kasser Theater roof (LiDAR)']
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
bs=BVHTree.FromObject(S,dg); bk=BVHTree.FromObject(K,dg)
for v in list(B.data.vertices)[::6]:
    p=B.matrix_world@v.co; h=bs.ray_cast(p+Vector((0,0,2)),Vector((0,0,-1))); hk=bk.ray_cast(p+Vector((0,0,5)),Vector((0,0,-1)))
    r=p-P0
    print('CHK s%.2f d%.2f band %.3f slab %s kas %s'%(r.dot(U),r.dot(NN),p.z, h[0] and round(h[0].z,3), hk[0] and round(hk[0].z,3)))
