# ws364 insp364d: CCIS north wing east facade (diagonal, normal ~0.91U+0.39V): horizontal ray hits at several heights along it, and top of the skin
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
N=(U*0.9188+V*0.3947).normalized(); S=(U*-0.3947+V*0.9188).normalized()
trees=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<0 or min(v.x for v in bb)>50 or max(v.y for v in bb)<195 or min(v.y for v in bb)>260 or max(v.z for v in bb)<145: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); mi=[f.material_index for f in bm.faces]; trees.append((o,BVHTree.FromBMesh(bm),mi)); bm.free()
def hit(p,d):
    best=None
    for o,t,mi in trees:
        h=t.ray_cast(p,d,60)
        if h[0] is not None and (best is None or h[3]<best[0]): best=(h[3],o,h,mi)
    return best
base=P(13.9,25.6,0)  # facade top-face centroid near the bay
for s in range(-6,34,2):
    q=base+S*s
    out=[]
    for z in (149.5,151.5,152.5,153.2,153.6,154.0,154.4):
        b=hit(q+N*8+Vector((0,0,z)),-N)
        if b: _,o,h,mi=b; out.append('z%.1f:%s@%.2f'%(z,o.name[:18],(h[0]-q).dot(N)))
        else: out.append('z%.1f:-'%z)
    # vertical from above 0.3 m inside the facade
    tb=hit(q-N*0.3+Vector((0,0,175)),Vector((0,0,-1)))
    u,v,_=uvz(q); print('ST s %d uv %.1f %.1f'%(s,u,v),' | '.join(out),'| top',tb and '%s %.2f'%(tb[1].name[:20],tb[2][0].z))
