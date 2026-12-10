# ws344 f344d: the steel edging from f344a is joined into the pebble strip object (second material) so the export keeps the
# same object list (no chunks.json change).
import bpy
TAG='F344D'; OB=bpy.data.objects
pb=OB['WS330_Cole_east_block_wall_pebble_strip_UNVERIFIED']; ed=OB['WS344_Cole_east_block_pebble_strip_steel_edging_UNVERIFIED']
assert pb.matrix_world.is_identity and ed.matrix_world.is_identity
import bmesh
bm=bmesh.new(); bm.from_mesh(pb.data)
ME=bpy.data.materials['WS344_Steel_edging_dark_UNVERIFIED']
if ME.name not in [m.name for m in pb.data.materials if m]: pb.data.materials.append(ME)
mi=[m.name for m in pb.data.materials].index(ME.name)
vm={}
for v in ed.data.vertices: vm[v.index]=bm.verts.new(v.co)
for p in ed.data.polygons:
    f=bm.faces.new([vm[i] for i in p.vertices]); f.material_index=mi
bm.to_mesh(pb.data); bm.free(); pb.data.update()
me=ed.data; bpy.data.objects.remove(ed); bpy.data.meshes.remove(me)
print(TAG,'edging joined, strip faces',len(pb.data.polygons),'mats',[m.name for m in pb.data.materials],flush=True)
