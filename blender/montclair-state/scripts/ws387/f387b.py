# ws387 f387b: CCIS high block north and east soffits sloped like the 2018 photos. The architect's Oct 2018 photos (refs/cch_mallory/
# 181018_404, 181018_437; never committed) show the CCIS soffits rising from the fascia to the wall along the roof pitch, meeting at
# the corners in a diagonal crease, with the brackets' tops following the slope. insp387c.out: the WS375 north (u 3.0..18.10,
# v 56.56..57.48) and east (u 17.26..18.10, v 23.0..57.48) soffits were flat 6 cm slabs at z 154.18, overlapping in the NE corner
# square; tile underside above them 154.80 at the wall, ~154.47-154.49 at the fascia. From below the flat corner square read as a
# black slot (renders/test 20261213-0838, wip 0851, test 1041). Change: the slabs' inner (wall-side) vertices rise R = 0.40 m
# (bottom 154.58, top 154.64, under the tile), outer edge unchanged at the fascia, so each soffit slopes ~0.45 like the roof and the
# two planes cross in a diagonal crease at the NE corner. WS384 bracket tops (z > 154.10, north u > 3.0 and east) follow the same
# slope. A 1 cm stucco strip (WS374 wall material) closes the wall face from 154.10 to 154.62 under the raised inner edge.
# UNVERIFIED: no photo of the north or east eave itself; slope read from photos of other CCIS eaves.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
R=0.40; VN_IN,VN_OUT=56.56,57.48; UE_IN,UE_OUT=17.26,18.10
def riseN(v): return R*min(max((VN_OUT-v)/(VN_OUT-VN_IN),0),1)
def riseE(u): return R*min(max((UE_OUT-u)/(UE_OUT-UE_IN),0),1)
ob=bpy.data.objects['WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED']; mw=ob.matrix_world; mi=mw.inverted(); me=ob.data
n=0
for vt in me.vertices:
    u,v,z=uvz(mw@vt.co)
    if not (154.17<z<154.25): continue
    if abs(u-UE_IN)<0.02 and 22.9<v<57.5: vt.co=mi@W(u,v,z+R); n+=1          # east slab inner edge (incl. its north end at v 57.48)
    elif abs(v-VN_IN)<0.02 and 2.95<u<18.15: vt.co=mi@W(u,v,z+R); n+=1       # north slab inner edge
me.update(); print('F387B WS375 inner soffit verts raised %d'%n,flush=True)
ob=bpy.data.objects['WS384_CCIS_high_block_eave_brackets_UNVERIFIED']; mw=ob.matrix_world; mi=mw.inverted(); me=ob.data
nn=ne=0
for vt in me.vertices:
    u,v,z=uvz(mw@vt.co)
    if z<=154.10 or z>154.30: continue
    if 3.0<u<17.2 and 56.4<v<57.6: vt.co=mi@W(u,v,z+riseN(v)); nn+=1
    elif 17.1<u<18.2 and 23.0<v<56.6: vt.co=mi@W(u,v,z+riseE(u)); ne+=1
me.update(); print('F387B WS384 bracket top verts north %d east %d'%(nn,ne),flush=True)
# wall strip
wall=next(o for o in bpy.data.objects if o.name.startswith('WS374_CCIS_high_block_E_N_walls'))
wm=None
for s in wall.material_slots:
    if s.material and 'wall' in s.material.name.lower(): wm=s.material; break
print('F387B wall material',wm.name if wm else None,flush=True)
mesh=bpy.data.meshes.new('WS387_CCIS_high_block_soffit_wall_strip_UNVERIFIED')
bm=bmesh.new()
def box(c0,c1,c2,c3,z0,z1):
    vs=[bm.verts.new(W(*c,z0)) for c in (c0,c1,c2,c3)]+[bm.verts.new(W(*c,z1)) for c in (c0,c1,c2,c3)]
    for f in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)): bm.faces.new([vs[i] for i in f])
box((3.0,56.555),(17.255,56.555),(17.255,56.565),(3.0,56.565),154.10,154.62)    # north wall face (v ~56.55)
box((17.255,23.0),(17.265,23.0),(17.265,56.565),(17.255,56.565),154.10,154.62)  # east wall face (u ~17.25)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(mesh); bm.free()
st=bpy.data.objects.new(mesh.name,mesh); mesh.materials.append(wm)
for c in wall.users_collection: c.objects.link(st)
print('F387B strip object',st.name,len(mesh.polygons),'coll',[c.name for c in st.users_collection],flush=True)
