# ws401 f401c (run after f401a, f401b): 'WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED' carries 2,793 Roof_tile_or_membrane
# faces on the SE roof band (u 25..37, v 12..38) that sit on the 'Life Hall roof (LiDAR)' surface (median dz 0.00 m,
# insp401m/n). While both were red tile the overlap was invisible; once the pale band was restored the duplicate red
# faces z-fought through as red blotches at eye level. Remove those duplicate tile faces (walls/cornice kept).
import bpy, bmesh, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
# Detection: every vertex of those tile faces coincides with a vertex of 'Life Hall roof (LiDAR)' (< 1 cm).
from mathutils.kdtree import KDTree
r=bpy.data.objects['Life Hall roof (LiDAR)']; rw=r.matrix_world
kd=KDTree(len(r.data.vertices))
for i,v in enumerate(r.data.vertices): kd.insert(rw@v.co,i)
kd.balance()
w=bpy.data.objects['WS281_LifeHall_hip_step_walls_cornice_UNVERIFIED']; wm=w.data; ww=w.matrix_world
assert wm.users==1
onroof=[(lambda d: d is not None and d<0.01)(kd.find(ww@v.co)[2]) for v in wm.vertices]
bm=bmesh.new(); bm.from_mesh(wm); bm.faces.ensure_lookup_table()
drop=[]; kept=0
for f in bm.faces:
    if f.material_index>=len(wm.materials) or wm.materials[f.material_index].name!='Roof_tile_or_membrane': continue
    if all(onroof[v.index] for v in f.verts): drop.append(f)
    else: kept+=1
nd=len(drop)
bmesh.ops.delete(bm,geom=drop,context='FACES')
loose=[v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm,geom=loose,context='VERTS')
bm.to_mesh(wm); bm.free(); wm.update()
print('F401C WS281 duplicate tile faces removed',nd,'tile faces kept',kept,'faces left',len(wm.polygons),flush=True)
