# ws370 insp370c (read-only): height grid of the CCIS roof surfaces (LiDAR roof, ws368 hip, deck, brick block) for u -10..4, v 16..36
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FILE='/workspace/nj-scenes/montclair-state/montclair_state_ws370b.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v): return O+U*u+V*v
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=['Center for Computing and Information Science roof (LiDAR)']+[n for n in a.objects if n.startswith(('WS36','WS35','WS32','WS33')) and 'CCIS' in n]
bv=[]
for o in b.objects:
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); mats=[o.data.materials[f.material_index].name[:3] if o.data.materials else '-' for f in bm.faces]
    bv.append((o.name,BVHTree.FromBMesh(bm),mats)); bm.free()
print('OBJS',[x[0] for x in bv])
for v in range(16,37):
    row=[]
    for k in range(-20,9):
        u=k*0.5; p=W(u,v); best=None
        for nm,t,mats in bv:
            h=t.ray_cast(Vector((p.x,p.y,175)),Vector((0,0,-1)),40)
            if h[0] is not None and (best is None or h[0].z>best[0]): best=(h[0].z,nm[:4] if not nm.startswith('Center') else 'L'+mats[h[2]][0])
        row.append('%5.1f:%s'%(u,'  -   ' if best is None else '%.2f%s'%(best[0],best[1][-1])))
    print('ROW v %d '%v+' '.join(row))
