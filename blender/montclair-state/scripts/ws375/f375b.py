# ws375 f375b: (1) close the dark slot between the E bay's north end and the WS374 east wall (opened when the QH junction cover panel
# was removed in f375a): the E bay skin face (u 17.23) stops at v 20.47 (full height) / 21.97 (to 150.4); the new east wall starts at
# v 23.30. Adds two wall boxes to the WS374 walls mesh, outer face u 17.245 (2 cm behind the new wall face, just behind the skin face
# where they meet). (2) eave trim on the WS374 east slope and north hip: flat dark-red soffit at 154.20 (the E bay WS356 eave's soffit
# height = 4th-floor head line) from the wall face to a dark-red fascia 154.18..154.60 just inside the tile edge (u 18.10..18.27 /
# v 57.03..57.20), as on the WS356 E bay eave. (3) a stucco cheek wall at u 6.60..6.69 where the new north hip (u >= 6.7) stands up to
# ~1 m above the ws368 hip west of it, so the step reads as a stepped roof instead of an open slab edge.
# UNVERIFIED: no photo of the east or north eave; trim sizes copied from WS356; the step itself is a modelling mismatch (ws368 hip vs
# WS374 hip), not observed.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def W(u,v,z): p=O+U*u+V*v; return Vector((p.x,p.y,z))
def box(bm,u0,u1,v0,v1,z0,z1,mi=0):
    vs=[bm.verts.new(W(u,v,z)) for z in (z0,z1) for (u,v) in ((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        ff=bm.faces.new([vs[i] for i in f]); ff.material_index=mi
# (1) slot closure, added to the WS374 walls object (same own stucco material)
ow=bpy.data.objects['WS374_CCIS_high_block_E_N_walls_LIDAR_UNVERIFIED']; mwi=ow.matrix_world.inverted()
bm=bmesh.new(); bm.from_mesh(ow.data); n0=len(bm.verts)
box(bm,17.05,17.245,21.95,23.35,137.8,154.9)
box(bm,17.05,17.245,20.45,21.97,150.42,154.9)
for v in bm.verts[n0:] if hasattr(bm.verts,'__getitem__') else []: pass
bm.verts.ensure_lookup_table()
for i in range(n0,len(bm.verts)): bm.verts[i].co=mwi@bm.verts[i].co
bm.normal_update(); bm.to_mesh(ow.data); bm.free(); ow.data.update()
# (2)+(3) trim object
def mat_copy(src,new):
    m=bpy.data.materials[src].copy(); m.name=new; m['own_mesh']=1; return m
bm=bmesh.new()
box(bm,17.26,18.10,23.0,57.03,154.18,154.24)      # east soffit
box(bm,18.10,18.27,23.0,57.03,154.18,154.60)      # east fascia
box(bm,6.70,18.10,56.56,57.03,154.18,154.24)      # north soffit
box(bm,6.70,18.27,57.03,57.20,154.18,154.60)      # north fascia (incl. corner)
# cheek: polygon in the (v,z) plane, extruded u 6.60..6.69
def z368(v): return 156.92 if v<=49.5 else max(154.12,156.92-(v-49.5)*0.415)
def ztop(v): return 156.88 if v<=52.0 else 157.0-(v-52.0)*2.4/5.2-0.03
vs_=[49.5,50.5,51.5,52.0,53.0,54.0,55.0,56.0,56.25,57.2]
loop=[(v,z368(v)) for v in vs_]+[(v,ztop(v)) for v in reversed(vs_)]
a=[bm.verts.new(W(6.60,v,z)) for v,z in loop]; b=[bm.verts.new(W(6.69,v,z)) for v,z in loop]
f=bm.faces.new(a); f.material_index=1; f=bm.faces.new(list(reversed(b))); f.material_index=1
n=len(loop)
for i in range(n):
    f=bm.faces.new([a[i],a[(i+1)%n],b[(i+1)%n],b[i]]); f.material_index=1
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED'); bm.normal_update(); bm.to_mesh(me); bm.free()
me.materials.append(mat_copy('QF_CCIS_bracket_darkred_photo','WS375_CCIS_high_block_eave_darkred'))
me.materials.append(mat_copy('WS374_CCIS_high_block_E_wall_stucco','WS375_CCIS_high_block_hip_cheek_stucco'))
o=bpy.data.objects.new(me.name,me)
for c in bpy.data.objects['Center for Computing and Information Science walls'].users_collection: c.objects.link(o)
print('F375B walls verts',len(ow.data.vertices),'trim faces',len(me.polygons),'mats',[m.name for m in me.materials],flush=True)
