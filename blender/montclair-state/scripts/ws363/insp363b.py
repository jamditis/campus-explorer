# ws363 insp363b: which object/face makes the grey saw-tooth in the ws363a close-up (base meshes, as the subset render)
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
cam=Vector((33.67,191.83,159.5)); tgt=Vector((27.88,198.13,155.3)); fl=35; W,H=704,396
q=(tgt-cam).to_track_quat('-Z','Y'); R=q.to_matrix()
trees=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<-5 or min(v.x for v in bb)>40 or max(v.y for v in bb)<185 or min(v.y for v in bb)>225 or max(v.z for v in bb)<150: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); mi=[f.material_index for f in bm.faces]; trees.append((o,BVHTree.FromBMesh(bm),mi)); bm.free()
print('objs',len(trees))
for px,py in ((20,60),(60,40),(100,20),(40,90),(80,70),(150,45),(200,30),(300,15),(450,20),(600,40),(10,30)):
    x=(px+0.5-W/2)/W*36; y=-(py+0.5-H/2)/W*36
    d=(R@Vector((x,y,-fl))).normalized(); best=None
    for o,t,mi in trees:
        h=t.ray_cast(cam,d)
        if h[0] is not None and (best is None or h[3]<best[0]): best=(h[3],o,h,mi)
    if best:
        _,o,h,mi=best; m=o.data.materials[mi[h[2]]] if o.data.materials else None
        a=o.data.attributes.get('roofc'); ra=None
        if a and a.domain=='FACE': ra=tuple(round(x,2) for x in a.data[h[2]].color)
        elif a and a.domain=='POINT': ra=tuple(round(x,2) for x in a.data[o.data.polygons[h[2]].vertices[0]].color)
        print('PICK',px,py,o.name[:60],m and m.name,'nz %.3f'%h[1].z,'uvz %.2f %.2f %.2f'%uvz(h[0]),'roofc',ra, a and a.domain)
