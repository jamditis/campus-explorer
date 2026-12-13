# ws373 f373b: tile eave end poking out under the CCIS brick block's NW corner (STATE NEXT 5; ws371 close-up 0052; probe373b).
# The stucco bay's west eave ends at v 22.50 (end face f2606 on that line), but its soffit (Eave_tile_top_soffit_under, salmon) and fascia
# (Eave_fascia_dark_wood) run on south to v 21.63 at u -8.8..-7.8, 0.8 m outside the brick block's west face and under its coping, so a
# salmon blade shows under the corner from the SW (probe373b hits evaluated faces 26571/28833-28847, z ~153.85). Fix: in the roof mesh
# delete only soffit/fascia faces whose vertices all lie at v <= 22.51 inside u -8.95..-7.7, z 153.4..154.0 (the bay's eave stops at its
# end face). Real eave end detail UNVERIFIED (no photo of that corner).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']
me=ro.data; mw=ro.matrix_world
mn=[m.name if m else '' for m in me.materials]
EAVE={'Eave_tile_top_soffit_under','Eave_fascia_dark_wood'}
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill=[]
for f in bm.faces:
    if mn[f.material_index] not in EAVE: continue
    P=[mw@v.co for v in f.verts]; UV=[uv(p) for p in P]
    if all(v<=22.51 for _,v in UV) and all(-8.95<u<-7.7 for u,_ in UV) and all(153.4<p.z<154.0 for p in P): kill.append(f)
info=[(f.index,mn[f.material_index][:12]) for f in kill]
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
bm.to_mesh(me); bm.free(); me.update()
print('F373B eave faces deleted',info,flush=True)
assert 2<=len(info)<=8
