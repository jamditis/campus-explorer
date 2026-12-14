# ws395 f395a: clean up the CCIS W9 corner (high block west wall u 0.03 / brick block south-end coping, v 6.3..9.6).
# Evidence (insp395a/b/c .out, lid395a.out, before tests renders/test/20261214-0435/0437/0438):
# (a) a faceted salmon flap of the raw LiDAR roof mesh ("roof (LiDAR)", Eave_tile_top_soffit_under faces 1425, 1426, 1520, 1521 plus
#     Eave_fascia_dark_wood skirts 1614-1616, 1706-1708) sticks out 0.87 m west of the wall face over free air (u -0.87..0, v 6.88..9.6,
#     z 153.98..154.67); down rays find nothing under it, and the 2017 scan (B17_J5D6) has no roof returns at all south of v ~8.0 there
#     (only the link roof at 145.8 and ground at 138.5), so the flap's south half is interpolation, not roof. Its north half lies on top
#     of the coping corner and its brown skirts show as a band under the coping. This is not the "west-slope shelf" (that is u -4..-1.5,
#     v 23..30). All 10 faces removed.
# (b) a 12 x 26 cm stucco bar in QF_CCIS_windows_red_frames_spandrels_brackets_photo (faces 2042-2047, u -0.37..-0.24, v 6.34..9.41,
#     z 154.03..154.29) floats 0.27 m off the wall over free air south of the brick block, hidden until now under the flap. Removed.
# (c) the brick block south-end coping stopped 0.24-0.65 m short of the high block wall (east side f68 from u -0.626 v 8.139 to
#     u -0.215 v 9.268), which the flap had covered. The coping now runs into the wall (to u 0.06, 3 cm inside the wall face): f68 is
#     replaced by a closed extension built on its 4 verts, same object and material.
# UNVERIFIED: no photo of this corner; the coping end is a construction choice (a parapet coping meets the wall it abuts).
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Z*z
# (a)
r=next(o for o in bpy.data.objects if o.name=='Center for Computing and Information Science roof (LiDAR)')
me=r.data; mw=r.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill=[]
for f in bm.faces:
  if f.material_index not in (1,2): continue
  P=[uvz(mw@v.co) for v in f.verts]; c=[sum(p[i] for p in P)/len(P) for i in range(3)]
  if c[0]<0.0 and 6.8<c[1]<9.65 and 153.9<c[2]<154.75 and min(p[0] for p in P)>-1.9: kill.append(f)
idx=sorted(f.index for f in kill); print('F395A roof faces',idx,flush=True)
assert idx==[1425,1426,1520,1521,1614,1615,1616,1706,1707,1708], idx
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
lone=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS')
print('F395A roof loose verts removed',len(lone),flush=True)
bm.to_mesh(me); bm.free(); me.update()
# (b)
q=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=q.data; mw=q.matrix_world
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill=[]
for f in bm.faces:
  P=[uvz(mw@v.co) for v in f.verts]
  if all(-0.375<p[0]<-0.236 and 6.33<p[1]<9.41 and 154.02<p[2]<154.30 for p in P): kill.append(f)
idx=sorted(f.index for f in kill); print('F395A QF bar faces',idx,flush=True)
assert idx==[2042,2043,2044,2045,2046,2047], idx
vk=set(v for f in kill for v in f.verts)
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
lone=[v for v in vk if v.is_valid and not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS')
print('F395A QF loose verts removed',len(lone),flush=True)
bm.to_mesh(me); bm.free(); me.update()
# (c)
cp=next(o for o in bpy.data.objects if o.name.startswith('el coping strips Center for Computing'))
me=cp.data; mw=cp.matrix_world; inv=mw.inverted(); R=mw.to_3x3()
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
f68=bm.faces[68]
P={tuple(round(x,3) for x in uvz(mw@v.co)):v for v in f68.verts}
print('F395A f68',sorted(P),flush=True)
def g(u,v,z): return P[(u,v,z)]
At=g(-0.626,8.139,154.352); Ab=g(-0.626,8.139,154.262); Bt=g(-0.215,9.268,154.352); Bb=g(-0.215,9.268,154.262)
mi=f68.material_index
zt=(mw@At.co).z; zb=(mw@Ab.co).z
def nv(u,v,z): return bm.verts.new(inv@W(u,v,z))
Et_A=nv(0.06,8.139,zt); Eb_A=nv(0.06,8.139,zb); Et_B=nv(0.06,9.268,zt); Eb_B=nv(0.06,9.268,zb)
bm.faces.remove(f68)
new=[]
for vs,out in (((At,Bt,Et_B,Et_A),Z),((Ab,Eb_A,Eb_B,Bb),-Z),((Ab,At,Et_A,Eb_A),-V),((Bb,Eb_B,Et_B,Bt),V),((Eb_A,Et_A,Et_B,Eb_B),U)):
  f=bm.faces.new(vs); f.material_index=mi; f.normal_update()
  if (R@f.normal).dot(out)<0: f.normal_flip()
  new.append(f)
print('F395A coping ext normals',[round((R@f.normal).normalized().dot(o),2) for f,o in zip(new,(Z,-Z,-V,V,U))],flush=True)
# closed check on the coping piece
bad=[e for e in set(e for f in new for e in f.edges) if len(e.link_faces)!=2]
print('F395A coping non-manifold edges on the extension',len(bad),flush=True)
assert not bad
bm.to_mesh(me); bm.free(); me.update()
print('F395A done',flush=True)
