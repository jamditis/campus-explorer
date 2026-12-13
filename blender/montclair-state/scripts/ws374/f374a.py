# ws374 f374a: CCIS high block east rebuild, steps 2+3 first cut (PLAN.md ws370/ws373). Evidence: 2017 LiDAR rows (ws373 lid373b.out):
# deck parapet ~157.0 at u ~12-13, east slope falls to ~155.2 at u 17 and the eave edge at u ~18-18.5, ground from u 19.5; the roof falls
# north from v ~52 (157.0) to an eave at v ~58 (153-154.5). The model's base walls already stand at u 17.0 (E bay line) but stop at 141.1.
# Builds: (1) east wall u 17.05..17.25, v 23.3..56.55, and north wall v 56.35..56.55, u 3.0..17.25, both z 137.4..154.9 (own stucco copy);
# (2) roof: east slope u 12.6 (157.0) -> eave u 18.3 (154.6), v 23.0..52; north hip v 52 (157.0) -> eave v 57.2 (154.6) for u 6.7..12.6,
# hip corner triangles; flat deck fill u 6.7..12.6, v 31..52 at 156.90 (under the existing deck). Slabs 0.2 thick (solidify applied).
# UNVERIFIED: wall line (u 17 from the base walls + E bay, not surveyed), eave height (E bay eave), no windows on the new wall yet,
# the sunken deck strip not modelled, seam with the ws368 hip at u 6.7 not matched.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def mat_copy(src,new):
    m=bpy.data.materials[src].copy(); m.name=new; m['own_mesh']=1; return m
def box(bm,u0,u1,v0,v1,z0,z1):
    vs=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([vs[i] for i in f])
def mk(name,bm,mats):
    me=bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
# walls
bm=bmesh.new()
box(bm,17.05,17.25,23.3,56.55,137.4,154.9)
box(bm,3.0,17.05,56.35,56.55,137.4,154.9)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
ow=mk('WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED',bm,[mat_copy('QE_CCIS_stucco_no_shader_windows_UNVERIFIED','WS374_CCIS_high_block_E_wall_stucco')])
# roof
bm=bmesh.new()
def face(pts,mi):
    f=bm.faces.new([bm.verts.new(W(*p)) for p in pts]); f.material_index=mi
face([(12.6,23.0,157.0),(18.3,23.0,154.6),(18.3,52.0,154.6),(12.6,52.0,157.0)],0)   # east slope
face([(12.6,52.0,157.0),(18.3,52.0,154.6),(18.3,57.2,154.6)],0)                      # east hip corner
face([(12.6,52.0,157.0),(18.3,57.2,154.6),(12.6,57.2,154.6)],0)                      # north hip corner
face([(6.7,52.0,157.0),(12.6,52.0,157.0),(12.6,57.2,154.6),(6.7,57.2,154.6)],0)     # north hip
face([(6.7,31.0,156.90),(12.6,31.0,156.90),(12.6,52.0,156.90),(6.7,52.0,156.90)],1) # deck fill
for f in bm.faces:
    if f.normal.z<0: f.normal_flip()
ret=bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.001)
o=mk('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED',bm,[mat_copy('WS363_CCIS_roof_tile_ring','WS374_CCIS_high_block_E_roof_tile'),mat_copy('WS365_CCIS_deck_membrane_light_ORTHO','WS374_CCIS_high_block_E_deck_membrane')])
s=o.modifiers.new('sol','SOLIDIFY'); s.thickness=0.2; s.offset=-1
bpy.context.view_layer.objects.active=o
dg=bpy.context.evaluated_depsgraph_get(); me2=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old=o.data; o.data=me2; me2.name=o.name; bpy.data.meshes.remove(old)
# put both in the collection of the CCIS walls object
ref=bpy.data.objects['Center for Computing and Information Science walls']
for ob in (ow,o):
    for c in ref.users_collection: c.objects.link(ob)
    bpy.context.scene.collection.objects.unlink(ob)
print('F374A walls',len(ow.data.polygons),'roof',len(o.data.polygons),'mats',[m.name for m in o.data.materials],flush=True)
