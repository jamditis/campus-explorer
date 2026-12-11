# ws360 f360a: CCIS E face first bay, tall red group: photo 09 (/tmp/ws356/p09_eave_full.jpg) shows a tiled hipped cross-roof over the raised ws359 eave
# (tiles with a snow-guard rail rising behind the upper fascia, and the roof's dark-red side triangle showing over the left eave). ws359 left a flat slab there.
# Built: closed hipped cross-roof over v 16.155-20.295: eaves at the upper fascia top (155.60), pitch 0.5 (= the main LiDAR roof's, ~27 deg), front hip from u 18.545,
# ridge 156.64 running back to u 12.6 where the main roof reaches the same height; bottom 155.21 (1 cm above the ws359 soffit), front face 5 mm behind the ws359 fascia.
# UNVERIFIED: pitch (matched to the main roof), hip vs gable front (photo: the fascia and rail run straight across the front -> hip), ridge length.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
M=bpy.data.materials
UF,UB,VA,VZ,ZB,E,PITCH=18.545,12.6,16.155,20.295,155.21,155.60,0.5
VC=(VA+VZ)/2; RZ=E+PITCH*(VZ-VA)/2; URF=UF-(VZ-VA)/2
me=bpy.data.meshes.new('WS360_CCIS_E_bay_tall_group_hip_cross_roof_PH09_UNVERIFIED')
me.materials.append(M['Roof_tile_or_membrane']); me.materials.append(M['QF_CCIS_bracket_darkred_photo'])
bm=bmesh.new(); uvl=bm.loops.layers.uv.verify(); nv=lambda u,v,z: bm.verts.new(P(u,v,z))
b0,b1,b2,b3=nv(UF,VA,ZB),nv(UF,VZ,ZB),nv(UB,VZ,ZB),nv(UB,VA,ZB)
e0,e1,e2,e3=nv(UF,VA,E),nv(UF,VZ,E),nv(UB,VZ,E),nv(UB,VA,E)
rF,rB=nv(URF,VC,RZ),nv(UB,VC,RZ)
side=[bm.faces.new(q) for q in ((b0,b3,b2,b1),(b0,b1,e1,e0),(b1,b2,e2,e1),(b2,b3,e3,rB,e2),(b3,b0,e0,e3))]
roof=[bm.faces.new(q) for q in ((e0,e1,rF),(e1,e2,rB,rF),(e3,e0,rF,rB))]
for f in side: f.material_index=1
for f in roof: f.material_index=0
fs=side+roof
for f in fs:
    for l in f.loops:
        u,v,z=uvz(l.vert.co); l[uvl].uv=((v+u)*0.5,z*0.5)
bmesh.ops.recalc_face_normals(bm,faces=fs); bmesh.ops.triangulate(bm,faces=[f for f in fs if len(f.verts)>4])
nb=sum(1 for e in bm.edges if not e.is_manifold); bm.to_mesh(me); bm.free(); me.update()
ob=bpy.data.objects.new(me.name,me); bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0].objects.link(ob)
print('F360A hip roof faces',len(me.polygons),'nonmanifold',nb,'ridge %.2f from u %.2f'%(RZ,URF))
assert nb==0
