# ws306 f306b (merge208 CHAIN, on main ws305b; replaces the axis-aligned f306a try): Kasser front wide stair + ADA ramp from Joe's
# photos 01/02 (Dec 3 2026, refs/joe/0[12]_*_joe_20261203.jpg), built in the facade frame (Kasser is turned ~14.9 deg):
#   P0 = (-187.0, -57.87) on the terrace front face, u = (0.9662, -0.2577) along the facade (east), n = (-0.2577, -0.9662) out (south).
# Photos: a wide flight of white stairs (~9-10 risers) rises straight from the brick-banded plaza to the arcade terrace under the
# ALEXANDER lettering, maroon pipe handrails (pairs splitting the run + an end rail); at its west end a straight ramp between tall
# white parapet walls, a maroon handrail on each wall, a drain grate at its mouth, a landing part-way up beside the stair.
# Model before: no stair there; a 1 m-deep, 3.7 m-tall stucco block (d 2.7..3.8) with a guard rail on top stood 2.5-3.8 m in
# front of the terrace face, and the terrace floor ran out over it to d 2.5. LiDAR 2023 (las306.py): the rise 130.3 -> 131.8 is at
# d ~0..3.3 (no 132 m wall at d 2.7..3.8), and a ~130.8 plateau at s ~0..2, d ~1..2.5 (the ramp landing).
# So over s 0.0..7.14: block, its coping, the guard rail and the floor beyond d = 0 are cut away; stair d 0 -> 3.33 (10 risers
# 130.24 -> 131.87); ramp s 0.0..2.2 (1.7 m clear) from its mouth at d 9.3 (130.25) at 8.3 % to a landing at 130.82 (d 2.4..0).
# The east wall opens beside tread 4 (d 1.95..2.45) so the landing steps ~7 cm onto the stair.
# UNVERIFIED: stair width (4.9 m here; the photos read wider, but the narrow LiDAR-fitted flight and the terrace's east flight bound
# it in the model), rail spacing, wall height (1.0-1.6 m), the ramp's second run from the landing up to the terrace (not modelled:
# the model's terrace is only ~1.5 m deep there; needs a plan view), the landing opening onto tread 4.
import bpy, bmesh, math
from mathutils import Vector
TAG='F306B'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
def SD(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U), q.dot(NN)
def mat(n):
    m=MA.get(n); assert m is not None, n; return m
M_STEP=mat('Kasser_step_concrete_cm'); M_NOSE=mat('Kasser_step_nosing_cm'); M_WALL=mat('Arcade_stucco_white_ck')
M_RAIL=mat('Arcade_rail_maroon_ck'); M_DARK=mat('Arcade_joint_dark_ck')
SW,SE=0.0,7.14
# ---------- 1. cut the Kasser roof mesh over s SW..SE: block + coping + guard rail (d > -0.5) and floor/coping beyond d = 0
K=OB['Alexander Kasser Theater roof (LiDAR)']; km=K.data; kw=K.matrix_world; ki=kw.inverted()
ms={s.name:i for i,s in enumerate(K.material_slots)}
CUTM={ms['Arcade_stucco_white_ck'],ms['Arcade_rail_maroon_ck'],ms['Arcade_concrete_floor_ck']}
bm=bmesh.new(); bm.from_mesh(km)
def zone(f):
    c=kw@f.calc_center_median(); s,d=SD(c)
    return f.material_index in CUTM and -3.5<s<9.5 and -0.6<d<4.0 and c.z>127.5
def bis(co,no):
    g=[f for f in bm.faces if zone(f)]; ge=list({e for f in g for e in f.edges}); gv=list({v for f in g for v in f.verts})
    pl=ki@co; nl=(ki.to_3x3()@no).normalized()
    bmesh.ops.bisect_plane(bm,geom=g+ge+gv,plane_co=pl,plane_no=nl)
bis(W(SW,0,130),U); bis(W(SE,0,130),U); bis(W(SW,0,130),NN)
dead=[]
for f in bm.faces:
    if not zone(f): continue
    c=kw@f.calc_center_median(); s,d=SD(c)
    if not(SW+0.005<s<SE-0.005): continue
    if f.material_index==ms['Arcade_concrete_floor_ck'] and d>0.005: dead.append(f)
    elif f.material_index==ms['Arcade_rail_maroon_ck'] and d>-0.5: dead.append(f)
    elif f.material_index==ms['Arcade_stucco_white_ck'] and d>0.02 and c.z>128.0 and not (abs(f.normal.z)<0.2 and d<0.3): dead.append(f)
cnt={}
for f in dead: cnt[K.material_slots[f.material_index].name]=cnt.get(K.material_slots[f.material_index].name,0)+1
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(km); bm.free(); km.update()
print(TAG,'cut faces',cnt)
# ---------- 2. new objects
col=bpy.data.collections.new('WS306_Kasser_front_stair_ramp_JOE20261203'); bpy.context.scene.collection.children.link(col)
def boxes(name,bx,mats):
    b=bmesh.new()
    for (s0,s1,d0,d1,z0,z1,mi) in bx:
        vs=[b.verts.new(W(s,d,z)) for z in (z0,z1) for d in (d0,d1) for s in (s0,s1)]
        for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
    bmesh.ops.recalc_face_normals(b,faces=b.faces)
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def tube(name,pts,r=0.021,seg=8):
    b=bmesh.new(); rings=[]
    P=[Vector(p) for p in pts]
    for i,p in enumerate(P):
        dv=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(dv.z)<0.9 else Vector((1,0,0)); u=dv.cross(a).normalized(); v=dv.cross(u).normalized()
        rings.append([b.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for ra,rb in zip(rings,rings[1:]):
        for k in range(seg): b.faces.new((ra[k],ra[(k+1)%seg],rb[(k+1)%seg],rb[k]))
    b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(M_RAIL)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
Z0,ZT,N,TD=130.24,131.87,10,0.333; H=(ZT-Z0)/N; S0,S1=2.2,SE
st=[]
for i in range(1,N+1):
    df=(N-i)*TD+TD if i<N else 0.0  # tread i front edge (d); the 10th = terrace level, fills d -0.02..0 lip only
    if i==N: continue
    zt=Z0+i*H
    st.append((S0,S1,-0.02,df,129.80,zt-0.03,0)); st.append((S0,S1,df-0.05,df,zt-0.03,zt,1)); st.append((S0,S1,-0.02,df-0.05,zt-0.03,zt,0))
# top slab: terrace level over d -0.02..0.0 is the floor's own cut edge; add a 0.33 m top tread at 131.87 to close the floor edge
st.append((S0,S1,-0.05,TD,131.84,ZT,1)); st.append((S0,S1,-0.05,TD,129.80,131.84,0))
S=boxes('WS306_Kasser_front_wide_stair_10r_PHOTO_JOE20261203_UNVERIFIED_width',st,[M_STEP,M_NOSE])
print(TAG,'stair H',round(H,3),'foot d',round(N*TD,2),'s',S0,S1)
def nose(s): return [W(s,(N-i)*TD+TD-0.12,Z0+i*H) for i in range(1,N)]
nr=0
for k,s in enumerate((3.75,3.95,5.45,5.65,S1-0.25)):
    n=nose(s); a=n[0]; b=n[-1]; up=0.90; dA=(NN*0.35); dB=(NN*-0.45)
    pts=[a+dA+Vector((0,0,0.0)),a+dA+Vector((0,0,up)),b+Vector((0,0,up)),b+dB+Vector((0,0,0.05+H)),b+dB+Vector((0,0,0.05+H-0.0))]
    foot=a+dA; foot=Vector((foot.x,foot.y,Z0-0.02))  # bottom extension post reaches the plaza (Codex P2 on #363)
    pts=[foot,Vector((foot.x,foot.y,a.z+up)),b+Vector((0,0,up)),b+dB+Vector((0,0,up)),b+dB+Vector((0,0,H))]
    tube('WS306_Kasser_front_stair_handrail_%d_maroon_PHOTO_JOE20261203'%k,pts); nr+=1
    for q in (n[4],):
        tube('WS306_Kasser_front_stair_handrail_%d_midpost'%k,[q-Vector((0,0,0.05)),q+Vector((0,0,up))]); nr+=1
# ramp
RW0,RC0,RC1,RW1=0.0,0.25,1.95,2.2; DM,DL,ZM,ZL=9.30,2.40,130.25,130.82
b=bmesh.new()
co=[W(RC0,DM,ZM),W(RC1,DM,ZM),W(RC1,DL,ZL),W(RC0,DL,ZL),W(RC0,0.0,ZL),W(RC1,0.0,ZL),W(RC0,DM,129.85),W(RC1,DM,129.85),W(RC1,0.0,129.85),W(RC0,0.0,129.85)]
v=[b.verts.new(c) for c in co]
for fi in ((0,1,2,3),(3,2,5,4),(6,9,8,7),(0,6,7,1),(1,7,8,5,2),(0,3,4,9,6),(4,5,8,9)): b.faces.new([v[i] for i in fi])
bmesh.ops.recalc_face_normals(b,faces=b.faces)
me=bpy.data.meshes.new('WS306_ramp'); b.to_mesh(me); b.free(); me.materials.append(M_STEP)
R=bpy.data.objects.new('WS306_Kasser_ADA_ramp_run1_landing_PHOTO_JOE20261203_UNVERIFIED',me); col.objects.link(R)
WT=131.95
# east-wall opening from the landing onto tread 4 (130.89, ~7 cm above the landing), d 1.95..2.45 (Codex P2 on #363)
OP0,OP1=1.95,2.45
boxes('WS306_Kasser_ADA_ramp_parapet_walls_PHOTO_JOE20261203_UNVERIFIED_ht',
      [(RW0,RC0,-0.02,DM,129.85,WT,0),(RC1,RW1,OP1,DM,129.85,WT,0),(RC1,RW1,-0.02,OP0,129.85,WT,0)],[M_WALL])
boxes('WS306_Kasser_ADA_ramp_mouth_drain_grate_PHOTO_JOE20261203',[(RC0+0.03,RC1-0.03,DM-0.45,DM-0.05,ZM+0.01,ZM+0.045,0)],[M_DARK])
for k,s in enumerate((RC0+0.07,RC1-0.07)):
    zr=lambda d: (ZM+(ZL-ZM)*(DM-d)/(DM-DL) if d>DL else ZL)+0.86
    if k==0: pts=[W(s,DM-0.15,ZM+0.10),W(s,DM-0.15,zr(DM-0.15)),W(s,DL,zr(DL)),W(s,0.3,zr(0.3)),W(s,0.3,ZL+0.10)]
    else:    pts=[W(s,DM-0.15,ZM+0.10),W(s,DM-0.15,zr(DM-0.15)),W(s,OP1+0.1,zr(OP1+0.1)),W(s,OP1+0.1,zr(OP1+0.1)-0.76)]  # ends at the opening
    tube('WS306_Kasser_ADA_ramp_wall_handrail_%d_maroon_PHOTO_JOE20261203'%k,pts); nr+=1
for o in col.objects: o['source']='Joe photos 01/02 2026-12-03 (Kasser front stairs + ADA ramp); ws306 f306b'
bpy.context.view_layer.update()
print(TAG,'objects',len(col.objects),'rails',nr,'ramp slope %',round(100*(ZL-ZM)/(DM-DL),2))
