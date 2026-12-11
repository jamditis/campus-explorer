# ws359 f359a: CCIS E face first bay, right part (tall red group, model v 16.43-19.13), from Joe's photo 09 (/tmp/ws356/p09_eave_full.jpg, arch 2.70 m = ~325 px):
# the photo shows TWO eave levels: the left part's soffit sits ~0.25 m over the 4th-floor heads (ws358), but over the tall group the eave is ~0.75 m higher (soffit at the wall
# ~65 px above the arch crown), with curved brackets at both of its ends; the 4th-floor arch crown is ~0.5 m above the left heads (spring ~0.25 m below them, rise 0.75),
# with a thin cream moulding round it. Built: left eave cut back to v 16.15 (its v 19.95 bracket removed); new right eave v 16.15-20.30, soffit 155.20, fascia 0.40;
# stucco band v 16.15-20.30 up to the new soffit with the arched opening cut out (crown 154.72); glass + red intrados strip + 3 mullions in the arch; cream moulding;
# ws355's F4 infill/strip (crown at the old 154.22 head) removed; roof eave and coping behind the right part ramped up into the new slab.
# UNVERIFIED: the 0.75 m step, fascia 0.40, crown 154.72, moulding size, boundary v 16.15 (downpipe/pier line in the photo).
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
ob=bpy.data.objects; M=bpy.data.materials
VB=16.15; DZ2=0.75
# --- 1 left eave: cut at VB
e=ob['WS356_CCIS_E_bay_deep_eave_PH09_UNVERIFIED']; mw=e.matrix_world; mi=mw.inverted()
bm=bmesh.new(); bm.from_mesh(e.data); bm.verts.ensure_lookup_table()
islands=[]; seen=set()
for v in bm.verts:
    if v in seen: continue
    st=[v]; isl=[]; seen.add(v)
    while st:
        x=st.pop(); isl.append(x)
        for ed in x.link_edges:
            o=ed.other_vert(x)
            if o not in seen: seen.add(o); st.append(o)
    islands.append(isl)
kill=[]; moved=0
for isl in islands:
    vs=[uvz(mw@x.co)[1] for x in isl]
    if max(vs)-min(vs)<0.5 and min(vs)>19: kill+=isl            # right bracket
    elif max(vs)-min(vs)>5:
        for x in isl:
            w=mw@x.co; u,v,z=uvz(w)
            if v>20.0: w2=w+V*(VB-v); x.co=mi@w2; moved+=1
bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(e.data); bm.free(); e.data.update()
print('F359A left eave: bracket verts removed',len(kill),'slab verts moved',moved,'islands',len(islands))
# --- 2 left wall band (ws358) cut at VB
b=ob['WS358_CCIS_E_bay_wall_band_above_heads_PH09_UNVERIFIED']; mw=b.matrix_world; mi=mw.inverted(); k=0
for x in b.data.vertices:
    w=mw@x.co; u,v,z=uvz(w)
    if v>20.0: x.co=mi@(w+V*(VB-v)); k+=1
b.data.update(); print('F359A left band verts moved',k)
# --- 3 ws355 F4 arch pieces out
a=ob['WS355_CCIS_E_bay_arched_window_heads_PH09_UNVERIFIED']; mw=a.matrix_world
bm=bmesh.new(); bm.from_mesh(a.data)
kv=[x for x in bm.verts if uvz(mw@x.co)[1]>15.8]
bmesh.ops.delete(bm,geom=kv,context='VERTS'); bm.to_mesh(a.data); bm.free(); a.data.update(); print('F359A ws355 F4 verts removed',len(kv))
# --- 3b the window object's proud head band (insp359d: one box face v 9.67-20.52, z 154.03-154.29, u 17.31-17.34) crossed the new arch as a light bar:
# end it at VB (move its v ~20.5 verts back), so it stops at the step like the left eave
wo=ob['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=wo.matrix_world; mi=mw.inverted(); kh=0
for x in wo.data.vertices:
    w=mw@x.co; u,v,z=uvz(w)
    if 17.2<u<17.45 and 20.4<v<20.6 and 154.0<z<154.32: x.co=mi@(w+V*(VB-v)); kh+=1
wo.data.update(); print('F359A head band verts moved',kh)
assert 2<=kh<=16
# --- arch geometry
v0a,v1a,crown,rise=16.43,19.13,154.72,0.75; half=(v1a-v0a)/2; vc=(v0a+v1a)/2; R=(half*half+rise*rise)/(2*rise); zc=crown-R
def arcz(v,r=R): return zc+math.sqrt(max(0,r*r-(v-vc)**2))
Z0=154.215; ZS=154.45+DZ2  # band bottom; new soffit 155.20
vcut=math.sqrt(R*R-(Z0-zc)**2)
NA=24
arcpts=[(vc-vcut+2*vcut*i/NA, arcz(vc-vcut+2*vcut*i/NA)) for i in range(NA+1)]
# glass material / depth from the existing window object in the opening
wo=ob['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; mw=wo.matrix_world; gm={}; 
for p in wo.data.polygons:
    u,v,z=uvz(mw@p.center)
    if v0a+0.1<v<v1a-0.1 and 153.4<z<154.15 and abs((mw.to_3x3()@p.normal).normalized().z)<0.2:
        mn=wo.data.materials[p.material_index].name; gm.setdefault(mn,[]).append(u)
print('F359A window mats in F4 row',{k:(len(x),round(min(x),3),round(max(x),3)) for k,x in gm.items()})
gname='QG_CCIS_glass_pale_reflective_photo'; gu=17.029  # insp359a: the opening's glass plane
stucco=M['QE_CCIS_stucco_no_shader_windows_UNVERIFIED']; red=M['QF_CCIS_red_frame_photo.002']; cream=M['QE_CCIS_trim_cream_UNVERIFIED']; dred=M['QF_CCIS_bracket_darkred_photo']; tile=M['Eave_tile_top_soffit_under']
me=bpy.data.meshes.new('WS359_CCIS_E_bay_tall_group_raised_eave_arch_PH09_UNVERIFIED')
for m in (stucco,M[gname],red,cream,dred,tile): me.materials.append(m)
bm=bmesh.new(); uvl=bm.loops.layers.uv.verify(); allf=[]
def prism(outline,ua,ub,mi_=0,mi_side=None):
    # outline: list of (v,z) closed; extruded in u from ua(v) to ub(v) (callables)
    A=[bm.verts.new(P(ua(v),v,z)) for v,z in outline]; B=[bm.verts.new(P(ub(v),v,z)) for v,z in outline]
    fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]
    for i in range(len(outline)):
        j=(i+1)%len(outline); fs.append(bm.faces.new([A[i],A[j],B[j],B[i]]))
    for f in fs: f.material_index=mi_
    if mi_side is not None:
        for f in fs[2:]: f.material_index=mi_side
    allf.extend(fs); return fs
# 4 right band with arched notch
ub_=16.93; wf=lambda v: wallu(v)+0.004
AF=[(v0a+(v1a-v0a)*i/32, arcz(v0a+(v1a-v0a)*i/32)) for i in range(33)]  # full arch, spring to spring (spandrel corners below Z0 filled)
outline=[(VB,Z0),(v0a-0.005,Z0),(v0a-0.005,zc+math.sqrt(R*R-half*half))]+AF[1:-1]+[(v1a+0.005,zc+math.sqrt(R*R-half*half)),(v1a+0.005,Z0),(20.30,Z0),(20.30,ZS+0.02),(VB,ZS+0.02)]
prism(outline,lambda v:ub_,wf,0)
# 5 glass in the arch above the old head (plane-ish thin slab at the glass depth)
# glass down to the spring line (the old top glass stops below the old head: insp359b found only mullions there, so the gap showed the inner wall)
zsp=zc+math.sqrt(R*R-half*half)
gl=[(v0a,zsp-0.02)]+[(v,z-0.005) for v,z in AF[1:-1]]+[(v1a,zsp-0.02)]
prism(gl,lambda v:gu+0.006,lambda v:gu+0.014,1)
# stucco cheek at the step between the two eaves (hides the roof ramp shear between v 16.0 and 16.2)
ch=[(17.20,154.30),(17.20,ZS+0.40),(15.2,155.45),(15.2,154.30)]
A=[bm.verts.new(P(u,VB+0.005,z)) for u,z in ch]; B=[bm.verts.new(P(u,VB+0.20,z)) for u,z in ch]
fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]+[bm.faces.new([A[i],A[(i+1)%4],B[(i+1)%4],B[i]]) for i in range(4)]
allf+=fs
# 6 red intrados strip (frame) along the arch, 6 cm, from the glass to 2 cm behind the face
strip=[(v,z) for v,z in AF]+[(v,arcz(v,R-0.06)) for v,z in reversed(AF[1:-1])]  # intrados frame, full arch
prism(strip,lambda v:gu-0.01,lambda v:wf(v)-0.02,2)
# 7 mullions up into the arch
for k_ in (1,2,3):
    vm=v0a+(v1a-v0a)*k_/4; zt=arcz(vm)-0.03
    prism([(vm-0.03,Z0-0.03),(vm+0.03,Z0-0.03),(vm+0.03,zt),(vm-0.03,zt)],lambda v:gu+0.005,lambda v:gu+0.06,2)
# 8 cream moulding outside the arch (r R+0.10..R+0.18, 3 cm proud), only where it is in the wall (z > 153.95)
mo=[]; NM=32; th0=math.asin(min(1,(half+0.18)/(R+0.18)))
outer=[(vc+(R+0.18)*math.sin(t),zc+(R+0.18)*math.cos(t)) for t in [-th0+2*th0*i/NM for i in range(NM+1)]]
inner=[(vc+(R+0.10)*math.sin(t),zc+(R+0.10)*math.cos(t)) for t in [th0-2*th0*i/NM for i in range(NM+1)]]
mo=[(v,max(z,153.95)) for v,z in outer+inner]
prism(mo,lambda v:wf(v)-0.005,lambda v:wf(v)+0.03,3)
# 9 right eave slab + brackets (as f356b, raised): soffit ZS, fascia 0.40, top at wall ZS+0.55
uo=18.55; zs,zf,zi=ZS,ZS+0.40,ZS+0.56
for (vv0,vv1) in ((VB,20.30),):
    sec=[(0,zs),(1,zs),(1,zf),(0,zi)]
    def U_(v,s): return (wallu(v)+0.01) if s==0 else uo
    A=[bm.verts.new(P(U_(vv0,s),vv0,z)) for s,z in sec]; B=[bm.verts.new(P(U_(vv1,s),vv1,z)) for s,z in sec]
    fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]
    for i in range(4):
        j=(i+1)%4; f=bm.faces.new([A[i],A[j],B[j],B[i]]); f.material_index=5 if i==2 else 4; fs.append(f)
    fs[0].material_index=fs[1].material_index=4; allf+=fs
for vb in (16.40,19.95):
    w=wallu(vb)-0.02
    sec=[(w,zs+0.09),(w,zs-0.795)]+[(w+1.10*math.sin(k*math.pi/12), zs+0.005-0.80*math.cos(k*math.pi/12)**1.6) for k in range(1,7)]+[(w+1.10,zs+0.09)]
    A=[bm.verts.new(P(u,vb-0.11,z)) for u,z in sec]; B=[bm.verts.new(P(u,vb+0.11,z)) for u,z in sec]
    fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]+[bm.faces.new([A[i],A[(i+1)%len(sec)],B[(i+1)%len(sec)],B[i]]) for i in range(len(sec))]
    for f in fs: f.material_index=4
    allf+=fs
for f in allf:
    for l in f.loops:
        u,v,z=uvz(l.vert.co); l[uvl].uv=((v+u)*0.5,z*0.5)
bmesh.ops.recalc_face_normals(bm,faces=allf)
bmesh.ops.triangulate(bm,faces=[f for f in allf if len(f.verts)>4])
bm.to_mesh(me); nb=sum(1 for e_ in bm.edges if not e_.is_manifold); bm.free(); me.update()
nob=bpy.data.objects.new(me.name,me); ob['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0].objects.link(nob)
print('F359A new obj faces',len(me.polygons),'nonmanifold',nb,'glass',gname,'gu %.3f'%gu,'R %.3f vcut %.3f'%(R,vcut))
# 10 roof + coping behind the right part
r=ob['Center for Computing and Information Science roof (LiDAR)']; mw=r.matrix_world; mi=mw.inverted(); n=0
for x in r.data.vertices:
    w=mw@x.co; u,v,z=uvz(w)
    if not (VB+0.05<v<20.25 and 15.2<u<17.95): continue
    if u>17.24 and z<ZS+0.01: z2=ZS+0.02+(z-153.20)*0.05
    else: t=min(1,(u-15.2)/2.0); z2=z+DZ2*(3*t*t-2*t*t*t)
    x.co=mi@Vector((w.x,w.y,z2)); n+=1
r.data.update()
nc=0
for nm in ('ek coping caps Center for Computing','el coping strips Center for Computing'):
    c=[o for o in ob if o.name.startswith(nm)][0]; mw=c.matrix_world; mi=mw.inverted()
    for x in c.data.vertices:
        w=mw@x.co; u,v,z=uvz(w)
        pass
    bm2=bmesh.new(); bm2.from_mesh(c.data)
    kv=[x for x in bm2.verts if (lambda q:q[0]>17.25 and VB<q[1]<20.3 and 154.0<q[2]<ZS)(uvz(mw@x.co))]
    nc+=len(kv); bmesh.ops.delete(bm2,geom=kv,context='VERTS'); bm2.to_mesh(c.data); bm2.free(); c.data.update()  # under the right slab: removed, not lifted (lifting left sheared faces under the soffit)
print('F359A roof verts',n,'coping verts removed',nc)
assert nb==0 or nb<8
