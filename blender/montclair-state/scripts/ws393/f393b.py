# ws393 f393b (replaces f393a; built from ws392a): as f393a, but where the wall below the pipe is recessed (the NE pipe at v 55.85 dropped
# through free air in front of the recessed ground-floor alcove at the NE corner, test renders/test/20261214-0058), the pipe stops 0.30 m
# above the underside of the overhang and turns into the wall with an elbow (no shoe). f393a text follows.
# red downpipes on the CCIS high block east face (u ~17.24, v 20.45..56.55), which had none along its 36 m eave.
# Evidence: architect's Oct 2018 photo 181018_437 shows the CCIS high block eaves drained by dark red round downpipes that leave the
# soffit near the fascia, run back to the wall in a straight diagonal gooseneck, then drop down the wall with straps; one sits at a
# corner pier. Positions here are UNVERIFIED (no photo of this face): one near each end of the east face, shifted along v until
# clear of windows and eave brackets. Style copied from the existing QG_CCIS_red_downpipes object (11 cm octagonal pipe, strap
# boxes at 142.6/146.5/150.5, a shoe at the foot, material QF_CCIS_red_frame_photo). Geometry is added into the existing QG object
# (no new object, so the web chunk plan is unchanged).
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
qg=bpy.data.objects['QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ray(p,d,dist=10,skip=('QG_CCIS_red_downpipes',)):
  for _ in range(6):
    h,loc,n,i,ob,m=sc.ray_cast(dg,p,d,distance=dist)
    if not h: return None
    if not any(ob.name.startswith(s) for s in skip): return loc,ob.name
    p=loc+d*0.002
  return None
R=0.055; OFF=0.10
def clear(v):
  # wall face, window/bracket clash test along the drop and under the eave
  hw=ray(W(25,v,150.0),-U)
  if not hw: return None,'no wall'
  uw=uvz(hw[0])[0]
  if not hw[1].startswith('WS374') and 'walls' not in hw[1] and 'skin' not in hw[1]: return None,'wall hit %s'%hw[1]
  for z in [139.5+0.5*k for k in range(29)]:
    for dv in (-0.12,0,0.12):
      h=ray(W(uw+1.0,v+dv,z),-U,dist=2)
      if h and any(k in h[1].lower() for k in ('window','frame','glass','spandrel')) and uvz(h[0])[0]>uw-0.30: return None,'window at z%.1f (%s)'%(z,h[1][:30])
  for du in (0.2,0.5,0.8,1.1,1.3):
    for dv in (-0.25,0,0.25):
      h=ray(W(uw+du,v+dv,150.0),Z)
      if h and 'bracket' in h[1].lower() and h[0].z<154.2: return None,'bracket du%.1f (%s z%.2f)'%(du,h[1][:30],h[0].z)
  for du in (0.3,1.1):
    h=ray(W(uw+du,v,150.0),Z,dist=8)
    if not h or not (153.9<h[0].z<154.8): return None,'no eave soffit at du%.1f (%s)'%(du,'none' if not h else '%s z%.2f'%(h[1][:30],h[0].z))
  return uw,'ok'
def cyl(bm,a,b,r,mi,nseg=8):
  ax=(b-a).normalized(); t=ax.cross(Z) if abs(ax.z)<0.99 else Vector((1,0,0)); t.normalize(); s=ax.cross(t)
  ra=[bm.verts.new(a+(t*math.cos(2*math.pi*k/nseg)+s*math.sin(2*math.pi*k/nseg))*r) for k in range(nseg)]
  rb=[bm.verts.new(b+(t*math.cos(2*math.pi*k/nseg)+s*math.sin(2*math.pi*k/nseg))*r) for k in range(nseg)]
  fs=[bm.faces.new((ra[k],ra[(k+1)%nseg],rb[(k+1)%nseg],rb[k])) for k in range(nseg)]
  fs.append(bm.faces.new(ra[::-1])); fs.append(bm.faces.new(rb))
  for f in fs: f.material_index=mi
  return fs
def box(bm,c,du,dv,dz,mi,uw):
  # box centred on c (world) in u/v/z extents
  cu,cv,cz=uvz(c)
  vs=[bm.verts.new(W(cu+x*du/2,cv+y*dv/2,cz+zz*dz/2)) for x in (-1,1) for y in (-1,1) for zz in (-1,1)]
  idx=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
  fs=[bm.faces.new([vs[i] for i in q]) for q in idx]
  for f in fs: f.material_index=mi
  return fs
mats=[s.material.name if s.material else None for s in qg.material_slots]
mi=mats.index('QF_CCIS_red_frame_photo') if 'QF_CCIS_red_frame_photo' in mats else 0
print('F393B qg mats',mats,'mi',mi,flush=True)
inv=qg.matrix_world.inverted()
bm=bmesh.new(); bm.from_mesh(qg.data)
newf=[]
for want,step in ((55.85,-1),(21.60,1)):
  v=want; uw=None
  for k in range(16):
    vv=want+step*0.15*k
    uw,why=clear(vv)
    print('F393B try v%.2f: %s %s'%(vv,why,'' if uw is None else 'uw %.3f'%uw),flush=True)
    if uw is not None: v=vv; break
  if uw is None: print('F393B SKIP pipe near v%.2f'%want,flush=True); continue
  uc=uw+OFF
  # soffit above: at the wall and near the fascia
  sz=[]
  for du in [0.15+0.1*k for k in range(16)]:
    h=ray(W(uw+du,v,150.0),Z,dist=8)
    sz.append((uw+du,h[0].z if h else None,h[1][:34] if h else None))
  print('F393B soffit profile',[(round(a,2),None if b is None else round(b,3),c) for a,b,c in sz],flush=True)
  eave=[(a,b) for a,b,c in sz if b is not None and b<155.2]
  uo,zo=eave[-1]; uo-=0.15   # entry point 15 cm inside the last soffit hit (fascia back)
  zo_in=[b for a,b in eave if abs(a-uo)<0.06]; zo=(zo_in[0] if zo_in else zo)+0.04
  zi=[b for a,b in eave][0]
  hg=ray(W(uc,v,146.0),-Z,dist=12,skip=('QG_CCIS_red_downpipes','Context_skirt'))
  zg=hg[0].z if (hg and 137.5<hg[0].z<140.0) else 138.75
  print('F393B pipe v%.2f uw %.3f uc %.3f ground %.2f (%s) soffit wall %.3f entry u %.2f z %.3f'%(v,uw,uc,zg,hg[1][:30] if hg else None,zi,uo,zo),flush=True)
  zk=min(zi,zo)-0.35-(uo-uc)*0.9   # knee: gooseneck ~45-50 deg
  # recess test: horizontal rays toward the wall at 5 cm steps; a recess = no hit or a hit more than 0.30 m behind the wall face
  zr=None
  for k in range(0,140):
    z=139.3+0.05*k
    h=ray(W(uc+1.0,v,z),-U,dist=1.8)
    if h is None or uvz(h[0])[0]<uw-0.30: zr=z
  rec=zr is not None
  print('F393B recess top: %s'%('none' if zr is None else '%.2f'%zr),flush=True)
  if rec: hh=(None,None)
  if rec:
    zb=zr+0.35
    bot=W(uc,v,zb); knee=W(uc,v,zk); top=W(uo,v,zo)
    newf+=cyl(bm,inv@bot,inv@knee,R,mi)
    newf+=cyl(bm,inv@W(uc,v,zb+0.055),inv@W(uw-0.06,v,zb+0.055),R,mi)   # elbow into the wall
    print('F393B recess below: pipe stops at %.2f and turns into the wall'%zb,flush=True)
  else:
    bot=W(uc,v,zg+0.15); knee=W(uc,v,zk); top=W(uo,v,zo)
    newf+=cyl(bm,inv@bot,inv@knee,R,mi)
  newf+=cyl(bm,inv@(knee-((top-knee).normalized())*0.03),inv@top,R,mi)
  # shoe (kicks out 14 cm at the foot), straps
  if not rec: newf+=cyl(bm,inv@W(uc,v,zg+0.22),inv@W(uc+0.16,v,zg+0.06),R,mi)
  for zs in (142.60,146.53,150.47):
    if zs<zk-0.1 and (not rec or zs>zb+0.2):
      cu=uw+0.10
      vs_=[bm.verts.new(inv@W(cu+x*0.10,v+y*0.10,zs+zz*0.02)) for x in (-1,1) for y in (-1,1) for zz in (-1,1)]
      for q in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
        f=bm.faces.new([vs_[i] for i in q]); f.material_index=mi; newf.append(f)
  print('F393B built pipe v%.2f: foot %.2f knee %.2f -> entry u %.2f z %.2f'%(v,zg+0.15,zk,uo,zo),flush=True)
bmesh.ops.recalc_face_normals(bm,faces=newf)
bm.to_mesh(qg.data); bm.free(); qg.data.update()
print('F393B added faces',len(newf),flush=True)
