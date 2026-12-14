# ws396 f396a: CCIS high block south wall, planned from the 2017 scan (B17_J5D6; lid396a.out, lid395a.out). Frame: u along the west wall, v north.
# Evidence: no roof returns south of v ~8.0 (only the link roof at 145.8); roof-edge returns at z ~153.1-153.3 start at v 8.0-8.3; link-roof
# returns (incl. second returns) run to v ~8.1-8.5 at u 0..10. So the south face stands at about v 8.3 (+-0.3, eave front ~8.05) and rises
# from the link roof (146.16) to an eave at z ~153.1. The older "cover wall" stood at v 5.7-6.0 (from the 2020 ortho, which leans), and the raw
# LiDAR roof drape between v 6.3 and 8.5 (stucco/eave faces sloping 146 -> 154) showed behind its zigzag top.
# Change: (a) delete the drape faces of "roof (LiDAR)" (mats 1,2,3, u -1..15.4, v 4..8.6, z>146.3); (b) bridge the new south edge of the tile roof
# to a straight eave line (v 8.05, z 153.15) with a tile apron, fascia (z 153.15-152.95) and soffit (v 8.05-8.3); (c) rebuild the QE south cover
# wall object in place at v 8.3 (z 146.1-152.95); (d) move its window object +2.3 m north (same offsets from the wall); (e) walls object: replace
# the west (f50, f104) and east (f49) wedge faces that reached v 6.9 with flat faces ending at v 8.3; (f) the WS323 corner box (v 5.93-8.26) now spans v 8.3-8.26 (south end moved to the new wall).
# (g) the old zigzag coping bars along the old edge (el coping strips / ek coping caps, u 0.8-10.9, v 7.9-9.2) are removed.
# UNVERIFIED: the exact wall line (+-0.3 m), eave height/overhang, no photo of the south face.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Z*z
VW=8.30; VE=8.05; ZE=153.15; ZF=152.95; ZB=146.10; U0=0.03; U1=14.32
# (a)+(b) roof
r=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=r.data; mw=r.matrix_world; inv=mw.inverted(); R=mw.to_3x3()
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kill=[]
for f in bm.faces:
  if f.material_index not in (1,2,3): continue
  P=[uvz(mw@v.co) for v in f.verts]; c=[sum(p[i] for p in P)/len(P) for i in range(3)]
  if -1.0<c[0]<15.4 and 4.0<c[1]<8.6 and c[2]>146.3: kill.append(f)
idx=sorted(f.index for f in kill); print('F396 roof drape faces',len(idx),idx,flush=True)
assert 40<=len(idx)<=110, len(idx)
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
lone=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS'); print('F396 loose verts',len(lone),flush=True)
bm.faces.ensure_lookup_table()
VN=9.0; ZN=154.30   # north row of the apron: straight line, flat (the old edge zigzagged 153.9-154.9)
k2=[]
for f in bm.faces:
  if f.material_index in (4,5): continue
  P=[uvz(mw@v.co) for v in f.verts]; c=[sum(p[i] for p in P)/len(P) for i in range(3)]
  if 0.1<c[0]<14.25 and c[1]<VN and c[2]>150.3 and min(p[2] for p in P)>150.0: k2.append(f)
print('F396 roof faces south of v 9.0 removed and rebuilt',len(k2),sorted(f.index for f in k2),flush=True)
mt={}
for f in k2: mt[f.material_index]=mt.get(f.material_index,0)+1
print('F396 mats removed',mt,flush=True)
tilemat=max((m for m in mt if m in (0,6,8,9)),key=lambda m:mt[m]) if mt else 0
bmesh.ops.delete(bm,geom=k2,context='FACES_ONLY')
lone=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS')
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
bv=set()
for e in bm.edges:
  if len(e.link_faces)!=1: continue
  a,b=[uvz(mw@v.co) for v in e.verts]
  if all(0.05<p[0]<14.3 and 8.3<p[1]<9.7 and p[2]>150.3 for p in (a,b)):
    for v in e.verts: bv.add(v)
print('F396 boundary verts',len(bv),flush=True)
chain=sorted(((uvz(mw@v.co),v) for v in bv),key=lambda t:t[0][0])
# snap the chain to the straight line v = 9.0 (z kept) and build a ruled apron down to the eave line
for p,v in chain:
  v.co=inv@W(p[0],VN,ZN)
chain=[(uvz(mw@v.co),v) for p,v in chain]
print('F396 chain u',[round(p[0],2) for p,v in chain],'z',[round(p[2],2) for p,v in chain],flush=True)
eave={}
def ev(u,v,z):
  k=(round(u,3),round(v,3),round(z,3))
  if k not in eave: eave[k]=bm.verts.new(inv@W(u,v,z))
  return eave[k]
newf=[]
def addf(vs,mat,up):
  try: f=bm.faces.new(vs)
  except ValueError as ex: print('F396 addf fail',ex); return None
  f.material_index=mat; f.normal_update()
  if (R@f.normal).dot(up)<0: f.normal_flip()
  newf.append(f); return f
# north row = chain verts plus the two end points on the wall lines (interpolated z); mid row halfway
def zat(u):
  us=[p[0] for p,v in chain]; zs=[p[2] for p,v in chain]
  if u<=us[0]: return zs[0]
  if u>=us[-1]: return zs[-1]
  for k in range(len(us)-1):
    if us[k]<=u<=us[k+1]: t=(u-us[k])/max(us[k+1]-us[k],1e-6); return zs[k]*(1-t)+zs[k+1]*t
north=[(U0,ev(U0,VN,zat(U0)))]+[(p[0],v) for p,v in chain]+[(U1,ev(U1,VN,zat(U1)))]
rows=[]
for u,vN in north:
  zN=uvz(mw@vN.co)[2]
  rows.append((u,vN,ev(u,8.55,ZE+(zN-ZE)*0.55),ev(u,VE,ZE)))
for (u0,n0,m0,e0),(u1,n1,m1,e1) in zip(rows,rows[1:]):
  if u1-u0<1e-4: continue
  addf((m0,m1,n1,n0),tilemat,Z); addf((e0,e1,m1,m0),tilemat,Z)
nodes=sorted(set([U0,U1]+[round(u,3) for u,_ in north]+[float(k) for k in range(1,14)]))
for u0,u1 in zip(nodes,nodes[1:]):
  addf((ev(u0,VE,ZE),ev(u1,VE,ZE),ev(u1,VE,ZF),ev(u0,VE,ZF)),2,-V)      # fascia (faces south)
  addf((ev(u0,VE,ZF),ev(u1,VE,ZF),ev(u1,VW,ZF),ev(u0,VW,ZF)),1,-Z)     # soffit (faces down)
print('F396 new roof faces',len(newf),flush=True)
bm.to_mesh(me); bm.free(); me.update()
# (c) cover wall object rebuilt in place
cw=bpy.data.objects['QE_CCIS_drape_cover_wall_south_UNVERIFIED']; me=cw.data; mw2=cw.matrix_world; inv2=mw2.inverted(); R2=mw2.to_3x3()
mat=me.polygons[0].material_index
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=list(bm.faces),context='FACES_ONLY'); bmesh.ops.delete(bm,geom=list(bm.verts),context='VERTS')
vv={}
def wv(u,z):
  k=(round(u,3),round(z,3))
  if k not in vv: vv[k]=bm.verts.new(inv2@W(u,VW,z))
  return vv[k]
wn=[U0+(U1-U0)*i/14 for i in range(15)]
for u0,u1 in zip(wn,wn[1:]):
  f=bm.faces.new((wv(u0,ZB),wv(u0,ZF),wv(u1,ZF),wv(u1,ZB))); f.material_index=mat; f.normal_update()
  if (R2@f.normal).dot(-V)<0: f.normal_flip()
bm.to_mesh(me); bm.free(); me.update(); print('F396 cover wall faces',len(me.polygons),flush=True)
# (d) windows
wo=bpy.data.objects['QF_qe_cover_wall_windows_kept_red_UNVERIFIED']; mw3=wo.matrix_world; inv3=mw3.inverted()
for v in wo.data.vertices:
  p=mw3@v.co; u,vv_,z=uvz(p); dv=VW-(5.99-0.0198*(u-0.29))
  v.co=inv3@(p+V*dv)
wo.data.update(); print('F396 windows moved',len(wo.data.vertices),flush=True)
# (e) walls object
wl=bpy.data.objects['Center for Computing and Information Science walls']; me=wl.data; mw4=wl.matrix_world; inv4=mw4.inverted(); R4=mw4.to_3x3()
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
want={}
for i in (49,50,104):
  f=bm.faces[i]; P=[uvz(mw4@v.co) for v in f.verts]
  print('F396 walls f%d'%i,[tuple(round(x,2) for x in p) for p in P],flush=True)
assert abs(uvz(mw4@bm.faces[50].verts[0].co)[0]-0.03)<0.02 and abs(uvz(mw4@bm.faces[49].verts[0].co)[0]-14.32)<0.02
bmesh.ops.delete(bm,geom=[bm.faces[49],bm.faces[50],bm.faces[104]],context='FACES_ONLY')
def nv(u,v,z): return bm.verts.new(inv4@W(u,v,z))
for (u,v0,v1,z0,out) in ((0.03,6.88,8.26,141.0,-U),(14.32,6.94,8.33,138.04,U)):   # link side walls up to the link roof (they were wedge faces)
  vs=(nv(u,v0,z0),nv(u,v1,z0),nv(u,v1,146.17),nv(u,v0,146.17))
  f=bm.faces.new(vs); f.material_index=0; f.normal_update()
  if (R4@f.normal).dot(out)<0: f.normal_flip()
lone=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=lone,context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
# (f) WS323 box: remove (it spanned v 5.93-8.26 over the old wedge)
ws=bpy.data.objects['WS323_CCIS_SW_corner_wall_patch_above_link_UNVERIFIED']; mw5=ws.matrix_world
for v in ws.data.vertices:
  p=mw5@v.co; u,vv_,z=uvz(p)
  if vv_<6.5: v.co=mw5.inverted()@(p+V*(VW-vv_))
ws.data.update()
for nm in ('WS324_Schmitt_CCIS_link_roof_membrane_white_ORTHO','WS322_Schmitt_CCIS_link_roof_fascia_red_PH10_UNVERIFIED'):
  o=bpy.data.objects[nm]; m6=o.matrix_world; n=0
  for v in o.data.vertices:
    p=m6@v.co; u,vv_,z=uvz(p)
    if abs(vv_-6.92)<0.02: v.co=m6.inverted()@(p+V*(VW-vv_)); n+=1
  o.data.update(); print('F396 extended',nm[:6],n,flush=True)
# (g) the old coping bars that followed the zigzag LiDAR roof edge (u 0.8-10.9, v 7.9-9.2, z 153.9-154.0) now float on the new roof apron: removed
tot=0
for pref in ('el coping strips Center for Computing','ek coping caps Center for Computing'):
  oo=next(x for x in bpy.data.objects if x.name.startswith(pref)); mw7=oo.matrix_world
  bmc=bmesh.new(); bmc.from_mesh(oo.data); bmc.faces.ensure_lookup_table(); kl=[]
  for f in bmc.faces:
    P=[uvz(mw7@v.co) for v in f.verts]; c=[sum(p[i] for p in P)/len(P) for i in range(3)]
    if 0.5<c[0]<11.2 and 7.8<c[1]<9.3 and 153.8<c[2]<154.05 and min(p[0] for p in P)>0.4 and max(p[0] for p in P)<11.2: kl.append(f)
  print('F396 coping faces removed',oo.name[:8],len(kl),flush=True); tot+=len(kl)
  bmesh.ops.delete(bmc,geom=kl,context='FACES_ONLY'); lone=[v for v in bmc.verts if not v.link_faces]; bmesh.ops.delete(bmc,geom=lone,context='VERTS')
  bmc.to_mesh(oo.data); bmc.free(); oo.data.update()
print('F396 done',flush=True)
