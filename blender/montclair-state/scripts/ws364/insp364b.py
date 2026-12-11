# ws364 insp364b: picks from the far-ridge close-up camera (V4 of wip364) on all nearby meshes
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
cam=Vector((45.5,222,170)); tgt=Vector((22.5,222.5,154.5)); fl=32; W,H=704,396
R=(tgt-cam).to_track_quat('-Z','Y').to_matrix()
trees=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if max(v.x for v in bb)<0 or min(v.x for v in bb)>50 or max(v.y for v in bb)<195 or min(v.y for v in bb)>250 or max(v.z for v in bb)<148: continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); mi=[f.material_index for f in bm.faces]; trees.append((o,BVHTree.FromBMesh(bm),mi)); bm.free()
print('objs',len(trees))
for px,py in ((350,300),(100,300),(600,300),(350,285),(320,95),(340,110),(300,140),(500,140),(300,220),(150,90),(450,100),(60,100),(250,75),(650,165),(600,150)):
    x=(px+0.5-W/2)/W*36; y=-(py+0.5-H/2)/W*36
    d=(R@Vector((x,y,-fl))).normalized(); best=None
    for o,t,mi in trees:
        h=t.ray_cast(cam,d)
        if h[0] is not None and (best is None or h[3]<best[0]): best=(h[3],o,h,mi)
    if best:
        _,o,h,mi=best; m=o.data.materials[mi[h[2]]] if o.data.materials else None
        a=o.data.attributes.get('roofc'); al=None
        if a and a.domain=='POINT': al=min(a.data[i].color[3] for i in o.data.polygons[h[2]].vertices)
        print('PICK',px,py,o.name[:55],'|',m and m.name,'| nz %.3f uvz %.2f %.2f %.2f'%((h[1].z,)+uvz(h[0])),'amin',al)
