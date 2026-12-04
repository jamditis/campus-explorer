# ws314 f314b (merge208 CHAIN, after f314a): Student Center Annex sunken entry from Joe's Dec 3 photos 05-07 (never committed).
# Frame (ws311 scouting): origin (-12,266), s along the sunken walk (ESE, U=(0.913,-0.409)), d to the N-NE (N=(0.409,0.913)).
# Finding (probe3): the sunken floor (QXP paving, 137.0-137.7 for s 6..26, d 1..6) is hidden under a lid: the WS60 terrain edge apron
# sits at the plaza level (138.5-139.3) across the whole channel, so the sunk walk never showed. L0_low's south face runs
# parallel at d ~6.4 (s 8) .. 6.7 (s 25).
# Change (no object is lowered; rule 6): (1) cut the apron lid out over s 1..27, d 0.9..6.4 so the existing floor shows;
# (2) south retaining wall (d 0.4..0.9, s 0.9..27.4; top at plaza level) with coping and reveal joints;
# (3) west and east end risers (the floor is 0.3-0.7 m under the lid at the ends); (4) north return wall d 6.4..6.9 for s 1..8
# where the Annex wing steps back; (5) Annex door in L0_low's south face at s 17.2..19.4: white frame, two dark glass leaves, a grey
# sign plaque with the black lettering STUDENT CENTER ANNEX (text from photos 05/06) and a flat canopy.
# UNVERIFIED: door position along the face, door/sign/canopy sizes, wall thickness, the west ramp/stair profile (floor stays the
# LiDAR-draped paving; photo 07 shows steps), the walk's ends.
import bpy, bmesh, math
from mathutils import Vector
TAG='F314B'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
def mat(n,fallback='Arcade_stucco_white_ck'): return MA.get(n) or MA[fallback]
M_WALL=MA['Arcade_stucco_white_ck']; M_COP=mat('WS23_Annex_coping_white_JoePhoto'); M_DARK=MA['Arcade_joint_dark_ck']
M_GLASS=mat('WS6_Glass_dark_reflective_UNVERIFIED'); M_FRAME=mat('WS161_window_frame_aluminium_clear'); M_BOARD=mat('WS152_Freeman_fascia_white_metal_UNVERIFIED')
M_LET=mat('Sign_letters_black_matte_er','Arcade_joint_dark_ck'); M_CAN=mat('WS169_galvanised_steel')
col=bpy.data.collections.get('WS314_SC_Annex_sunken_entry_JOE20261203')
if col is None:
    col=bpy.data.collections.new('WS314_SC_Annex_sunken_entry_JOE20261203'); bpy.context.scene.collection.children.link(col)
SRC='Joe photos 05-07 2026-12-03 (SC Annex sunken entry) + 2020 ortho channel + model probe; ws314 f314b'
for n in [o.name for o in OB if o.name.startswith('WS314_SC_')]:
    o=OB[n]; me=o.data; OB.remove(o,do_unlink=True); bpy.data.meshes.remove(me)
def mk(name,b,mats):
    assert len(name)<=63,(name,len(name))
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); o['source']=SRC; return o
def box(b,s0,s1,d0,d1,z0,z1,mi=0):
    vs=[b.verts.new(W(s,d,(z0 if k==0 else z1))) for k in (0,1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
# ---- 1. cut the lid
A=OB['WS60_terrain_edge_apron_LiDAR_to_skirt']; aw=A.matrix_world; ai=aw.inverted()
bm=bmesh.new(); bm.from_mesh(A.data)
S0,S1,D0,D1=1.0,27.0,0.9,7.2   # D1 7.2: past the facade (d 6.4..6.7) so no lid sliver is left against it
def SD(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U),q.dot(NN)
def inzone(f):
    s,d=SD(aw@f.calc_center_median()); return S0-3<s<S1+3 and D0-3<d<D1+3
def bis(co,no):
    g=[f for f in bm.faces if inzone(f)]; ge=list({e for f in g for e in f.edges}); gv=list({v for f in g for v in f.verts})
    bmesh.ops.bisect_plane(bm,geom=g+ge+gv,plane_co=ai@co,plane_no=(ai.to_3x3()@no).normalized())
bis(W(S0,0,0),U); bis(W(S1,0,0),U); bis(W(0,D0,0),NN); bis(W(0,D1,0),NN)
dead=[f for f in bm.faces if inzone(f) and (lambda sd: S0+0.005<sd[0]<S1-0.005 and D0+0.005<sd[1]<D1-0.005)(SD(aw@f.calc_center_median()))]
print(TAG,'apron faces cut',len(dead),'of',len(bm.faces))
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(A.data); bm.free(); A.data.update()
# ---- plaza top level along the south wall (probe3 apron/DTM heights at d~0): 139.25 to s 14, falling to 138.55 by s 22
def ztop(s): return 139.25 if s<=14 else (139.25-0.70*(s-14)/8 if s<22 else 138.55)
# ---- 2. south retaining wall + coping + reveals, in 1.5 m segments so the top follows the grade in steps of <=0.09 m
b=bmesh.new(); bc=bmesh.new(); bj=bmesh.new()
n=int((27.4-0.9)/1.5)+1; ss=[0.9+i*(27.4-0.9)/n for i in range(n+1)]
for a,c in zip(ss,ss[1:]):
    zt=ztop((a+c)/2); box(b,a,c,0.4,0.9,136.4,zt); box(bc,a-0.0,c,0.35,0.95,zt,zt+0.07)
    for k in (1,2): box(bj,a,c,0.9,0.905,136.4+ (zt-136.4)*k/3-0.01,136.4+(zt-136.4)*k/3+0.01)
for a in ss[1:-1]: box(bj,a-0.01,a+0.01,0.9,0.905,137.0,ztop(a)-0.02)
mk('WS314_SC_Annex_S_retaining_wall_UNVERIFIED',b,[M_WALL])
mk('WS314_SC_Annex_S_wall_coping_PH07_UNVERIFIED',bc,[M_COP])
mk('WS314_SC_Annex_S_wall_reveal_joints_UNVERIFIED',bj,[M_DARK])
# ---- 3/4 end risers + north return wall (tops at plaza level)
b=bmesh.new()
box(b,0.9,1.15,D0,6.4,136.4,139.25)       # west end riser/step
box(b,27.1,27.4,D0,7.2,136.4,138.55)      # east end riser
box(b,1.0,8.4,6.4,7.3,136.4,139.3)           # north return where the wing steps back (0.9 thick: hides the cut edge)
mk('WS314_SC_Annex_end_risers_N_return_UNVERIFIED',b,[M_WALL])
# facade base plinth: L0_low's wall bottom is at 137.1, the floor 136.9-137.0 -> a 0.2 m gap showed as a dark line; fill with a 3 cm proud plinth
def df0(s): return 6.4+0.0176*(s-8)
b=bmesh.new(); fs=[8.0+i*(27.4-8.0)/12 for i in range(13)]
for a,c in zip(fs,fs[1:]):
    vs=[b.verts.new(W(s,dd,z)) for z in (136.4,137.35) for dd,s in ((df0(a)-0.03,a),(df0(a)+0.2,a),(df0(c)+0.2,c),(df0(c)-0.03,c))]
    for fi in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)): b.faces.new([vs[i] for i in fi])
mk('WS314_SC_Annex_facade_base_plinth_UNVERIFIED',b,[M_WALL])
# ---- 5. Annex door in L0_low's south face (d_face(s) = 6.4 + 0.0176 (s-8))
def df(s): return 6.4+0.0176*(s-8)
SD0,SD1=17.2,19.4; sc=(SD0+SD1)/2; DF=df(sc); ZF=137.1   # floor ~137.0-137.1 there (probe3: 137.0..137.1 at s 14..22)
b=bmesh.new(); zb=ZF+0.02; zt=ZF+2.35
box(b,SD0,SD1,DF-0.14,DF+0.02,zt-0.18,zt)                     # head
box(b,SD0,SD0+0.14,DF-0.14,DF+0.02,zb,zt); box(b,SD1-0.14,SD1,DF-0.14,DF+0.02,zb,zt)   # jambs
box(b,sc-0.04,sc+0.04,DF-0.12,DF+0.02,zb,zt-0.18)             # centre mullion
box(b,SD0,SD1,DF-0.18,DF+0.02,zb,zb+0.05)                     # threshold
mk('WS314_SC_Annex_door_frame_PH05_UNVERIFIED',b,[M_FRAME])
b=bmesh.new(); box(b,SD0+0.14,sc-0.04,DF-0.06,DF-0.03,zb+0.05,zt-0.18); box(b,sc+0.04,SD1-0.14,DF-0.06,DF-0.03,zb+0.05,zt-0.18)
mk('WS314_SC_Annex_door_glass_PH05_UNVERIFIED',b,[M_GLASS])
# sign plaque + canopy
b=bmesh.new(); zs0=zt+0.12; box(b,SD0-0.2,SD1+0.2,DF-0.06,DF+0.02,zs0,zs0+0.42)
mk('WS314_SC_Annex_sign_plaque_PH06_UNVERIFIED',b,[M_BOARD])
b=bmesh.new(); box(b,SD0-0.35,SD1+0.35,DF-0.95,DF+0.02,zs0+0.50,zs0+0.58); box(b,SD0-0.35,SD1+0.35,DF-0.95,DF-0.91,zs0+0.38,zs0+0.50)
mk('WS314_SC_Annex_entry_canopy_PH06_UNVERIFIED',b,[M_CAN])
# lettering (flat text, black), centred on the plaque, facing the channel (-d)
cu=bpy.data.curves.new('ws314_txt','FONT'); cu.body='STUDENT CENTER ANNEX'; cu.size=0.2; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=0.004
to=bpy.data.objects.new('ws314_txt',cu); bpy.context.scene.collection.objects.link(to)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(to.evaluated_get(dg)); 
bpy.data.objects.remove(to); bpy.data.curves.remove(cu)
bw=bmesh.new(); bw.from_mesh(me); bpy.data.meshes.remove(me)
# text lies in XY facing +Z, x = reading direction. Map: x -> +U (a viewer facing +d has +U on the right), y -> up, z (normal) -> -NN
from mathutils import Matrix
Mx=Matrix(((U.x,0,-NN.x),(U.y,0,-NN.y),(0,1,0))).to_4x4()
bmesh.ops.transform(bw,matrix=Mx,verts=bw.verts)
bmesh.ops.translate(bw,vec=W(sc,DF-0.07,zs0+0.21),verts=bw.verts)
lt=mk('WS314_SC_Annex_sign_lettering_PH06_UNVERIFIED',bw,[M_LET])
print(TAG,'lettering verts',len(lt.data.vertices))
print(TAG,'objects',sorted(o.name for o in OB if o.name.startswith('WS314_SC_')))
