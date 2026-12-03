# ws309 f309a (merge208 CHAIN, on main ws308b): Kasser ADA ramp re-read from Joe's Dec 3 photos 01/02.
# Facade frame as f306b: P0 (-187.0,-57.87), u (0.9662,-0.2577) east, n (-0.2577,-0.9662) south.
# Finding (ws309): photo 02 looks WEST-north-west at the Kasser EAST stair (the LiDAR mesh's own stair, s 3.4..12.7, d -24..-1.4,
# risers facing east), not north at a south-facing front stair: the sunset glow sits at the left of both photos (sun ~238 deg az
# on Dec 3), and a model view from the east plaza (renders/test/20261203-1444_ws309_test_eye_from_E_*) shows photo 02's
# composition: tower with the tall maroon two-storey window at left, the tile-roofed round-arch porch to its right (north).
# Photo 01 (same direction, further south): the ramp runs E-W, rising WEST away from the camera between two white walls, on
# the south side of the east stair; landing with diagonal guards at its top.
# 2023 LiDAR (las309*.py, 1 m, min/max): at d ~1..2 the floor rises west from 130.2 (s 7) to 130.8 (s 0); landing ~130.8 at
# s -1..2, d -1..1; wall tops ~132.1 at d ~0..1 and ~2..3 over s 0..7; no wall and no south-facing stair at s 0..2, d 4..9
# (flat plaza 130.2) where ws306 put a N-S ramp; terrace 131.9 west of s -1.5.
# Change: remove the ws306/ws307/ws308 south-facing front stair, its rails, the N-S ramp + parapets + grate and the ws307 landing
# guards (built for the N-S reading); cut the Kasser mesh floor/rail/stucco in the ramp lane (s -1.2..8.8, d -1.40..2.75); build
# WS309_Kasser_ADA_ramp_EW_*: run-1 floor (mouth s 8.8 at plaza level -> 130.80 at s 1.5, <= 8.3 %), landing s -1.2..1.5,
# south wall d 2.45..2.75, north wall d 0.35..0.65, cheek wall d -1.40..-1.10 beside the east stair (top level 131.95 to s 8.8,
# then falling with the stair to s 12.7), a cap slab between north wall and cheek wall at 131.90, landing end wall at s -1.5..-1.2,
# maroon pipe handrails on both run-1 wall faces with a hooked return at the mouth, a drain grate at the mouth, diagonal-bar
# guards on the terrace edges round the landing. UNVERIFIED: run 2 up to the terrace (photo 01 shows a narrow run beyond the
# landing; LiDAR shows no slope there), lane widths +-0.3 m, wall heights, mouth position +-0.5 m.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F309A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
def SD(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U), q.dot(NN)
M_STEP=MA['Kasser_step_concrete_cm']; M_WALL=MA['Arcade_stucco_white_ck']; M_RAIL=MA['Arcade_rail_maroon_ck']; M_DARK=MA['Arcade_joint_dark_ck']
# ---------- 1. remove the misread objects
gone=[o for o in list(OB) if o.name.startswith(('WS306_Kasser_front_wide_stair','WS306_Kasser_front_stair_handrail','WS306_Kasser_ADA_ramp','WS308_Kasser_stair_E_wrap','WS307_Kasser_landing_'))]
print(TAG,'remove',len(gone),[o.name[:40] for o in gone])
for o in gone:
    me=o.data; OB.remove(o,do_unlink=True)
    if me and me.users==0: bpy.data.meshes.remove(me)
# ---------- 2. cut the Kasser mesh in the ramp lane
S0,S1,D0,D1=-1.2,8.8,-1.40,2.75
K=OB['Alexander Kasser Theater roof (LiDAR)']; kw=K.matrix_world; ki=kw.inverted()
ms={s.name:i for i,s in enumerate(K.material_slots)}
CUTM={ms[n] for n in ('Arcade_stucco_white_ck','Arcade_rail_maroon_ck','Arcade_concrete_floor_ck','Arcade_joint_dark_ck') if n in ms}
bm=bmesh.new(); bm.from_mesh(K.data)
def zone(f):
    c=kw@f.calc_center_median(); s,d=SD(c)
    return f.material_index in CUTM and S0-1.5<s<S1+1.5 and D0-1.0<d<D1+1.0 and c.z>129.5
def bis(co,no):
    g=[f for f in bm.faces if zone(f)]; ge=list({e for f in g for e in f.edges}); gv=list({v for f in g for v in f.verts})
    bmesh.ops.bisect_plane(bm,geom=g+ge+gv,plane_co=ki@co,plane_no=(ki.to_3x3()@no).normalized())
bis(W(S0,0,130),U); bis(W(S1,0,130),U); bis(W(0,D0,130),NN); bis(W(0,D1,130),NN)
dead=[]
for f in bm.faces:
    if not zone(f): continue
    c=kw@f.calc_center_median(); s,d=SD(c)
    if S0+0.005<s<S1-0.005 and D0+0.005<d<D1-0.005: dead.append(f)
cnt={}
for f in dead: n=K.material_slots[f.material_index].name; cnt[n]=cnt.get(n,0)+1
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(K.data); bm.free(); K.data.update()
print(TAG,'cut',cnt)
# ---------- 3. deck height at the mouth
DK=OB['COLE_plaza_deck_bs']; dg=bpy.context.evaluated_depsgraph_get()
bv=BVHTree.FromObject(DK,dg); dwi=DK.matrix_world.inverted()
def zdeck(s,d):
    w=W(s,d,140); h=bv.ray_cast(dwi@w,(dwi.to_3x3()@Vector((0,0,-1))).normalized())
    return (DK.matrix_world@h[0]).z if h[0] else None
zm=[zdeck(S1+0.3,dd) for dd in (0.8,1.5,2.3)]; print(TAG,'deck at mouth',zm)
ZM=max(z for z in zm if z is not None)+0.01; ZL=130.80; SL=1.5
print(TAG,'mouth z',round(ZM,3),'slope %',round(100*(ZL-ZM)/(S1-SL),2))
col=bpy.data.collections.new('WS309_Kasser_ADA_ramp_EW_JOE20261203'); bpy.context.scene.collection.children.link(col)
def mk(name,b,mats,src):
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); o['source']=src; return o
def box(b,s0,s1,d0,d1,z0,z1,mi=0,z1e=None):
    # z1e: top z at s1 (sloped top) ; default level
    z1e=z1 if z1e is None else z1e
    vs=[b.verts.new(W(s,d,(z0 if k==0 else (z1 if s==s0 else z1e)))) for k in (0,1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
SRC='Joe photos 01/02 2026-12-03 read as views WNW (sunset left) + 2023 LiDAR min/max 1 m (las309); ws309 f309a'
# floor: landing + run 1 (one slab, sloped top) ; run-1 lane d 0.65..2.45, landing lane d -1.10..2.45
b=bmesh.new()
box(b,S0,SL,-1.10,2.45,129.95,ZL)
box(b,SL,S1,0.65,2.45,129.95,ZL,0,ZM)
mk('WS309_Kasser_ADA_ramp_EW_run1_landing_floor_PH01_LIDAR_UNVERIFIED_w',b,[M_STEP],SRC)
# walls
b=bmesh.new()
box(b,S0-0.3,S1,2.45,2.75,129.95,131.95)            # south wall (outer face onto the plaza)
box(b,SL,S1,0.35,0.65,129.95,131.95)                 # north wall of run 1
box(b,S0-0.3,S0,-1.40,2.45,129.95,131.95)            # landing west end wall (terrace beyond)
box(b,SL,S1,-1.40,-1.10,129.95,131.95)               # cheek wall beside the east stair (level part)
box(b,S1,12.7,-1.40,-1.10,129.95,131.95,0,130.45)    # cheek wall falling with the east stair
box(b,SL,S1,-1.10,0.35,129.95,131.90)                # cap between north wall and cheek wall
mk('WS309_Kasser_ADA_ramp_EW_walls_PH01_LIDAR_UNVERIFIED_ht',b,[M_WALL],SRC)
# drain grate at the mouth
b=bmesh.new(); box(b,S1+0.05,S1+0.65,0.70,2.40,ZM-0.03,ZM+0.012)
mk('WS309_Kasser_ADA_ramp_EW_mouth_drain_grate_PH01',b,[M_DARK],SRC)
# handrails (maroon pipe, 0.9 m above floor, 0.06 m off the wall face)
def tube(name,pts,r=0.021,seg=8):
    b=bmesh.new(); rings=[]; P=[Vector(p) for p in pts]
    for i,p in enumerate(P):
        dv=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(dv.z)<0.9 else Vector((1,0,0)); u=dv.cross(a).normalized(); v=dv.cross(u).normalized()
        rings.append([b.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for ra,rb in zip(rings,rings[1:]):
        for k in range(seg): b.faces.new((ra[k],ra[(k+1)%seg],rb[(k+1)%seg],rb[k]))
    b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    return mk(name,b,[M_RAIL],SRC)
def zf(s): return ZL if s<=SL else ZL+(ZM-ZL)*(s-SL)/(S1-SL)
for k,dd in enumerate((0.71,2.39)):
    se=S1-0.15; sw=SL-0.3 if k==0 else S0+0.2
    pts=[W(se+0.0,dd,zf(se)+0.35),W(se+0.12,dd,zf(se)+0.75),W(se,dd,zf(se)+0.9)]
    for i in range(9): s=se-(se-SL)*(i+1)/9; pts.append(W(s,dd,zf(s)+0.9))
    if sw<SL: pts.append(W(sw,dd,ZL+0.9))
    tube('WS309_Kasser_ADA_ramp_EW_handrail_%d_maroon_PH01'%k,pts)
    for s in (se-0.05,(se+SL)/2,SL+0.1):
        tube('WS309_Kasser_ADA_ramp_EW_handrail_%d_post_%d'%(k,int(s*10)),[W(s,dd,zf(s)-0.02),W(s,dd,zf(s)+0.9)],r=0.018)
# diagonal-bar guards on the terrace edges round the landing (top 1.07 m above 131.90)
def guard(name,a,bb,zb=131.90,h=1.07,n=8):
    b=bmesh.new(); A=Vector(a); B=Vector(bb); L=(B-A).length
    def bar(p,q,r=0.016):
        P=[Vector(p),Vector(q)]; dv=(P[1]-P[0]).normalized()
        ax=Vector((0,0,1)) if abs(dv.z)<0.9 else Vector((1,0,0)); u=dv.cross(ax).normalized(); v=dv.cross(u).normalized()
        R=[[b.verts.new(pp+(u*math.cos(2*math.pi*k/6)+v*math.sin(2*math.pi*k/6))*r) for k in range(6)] for pp in P]
        for k in range(6): b.faces.new((R[0][k],R[0][(k+1)%6],R[1][(k+1)%6],R[1][k]))
        b.faces.new(R[0][::-1]); b.faces.new(R[1])
    Z=Vector((0,0,1))
    bar(A+Z*zb,A+Z*(zb+h),0.025); bar(B+Z*zb,B+Z*(zb+h),0.025)
    bar(A+Z*(zb+h),B+Z*(zb+h),0.022); bar(A+Z*(zb+0.1),B+Z*(zb+0.1),0.016)
    for i in range(n):
        t0=i/n; t1=(i+1)/n
        bar(A.lerp(B,t0)+Z*(zb+0.1),A.lerp(B,t1)+Z*(zb+h),0.014)
    return mk(name,b,[M_RAIL],SRC)
ga=W(S0-0.15,-1.25,0); gb=W(SL,-1.25,0); gc=W(S0-0.15,2.6,0)
guard('WS309_Kasser_landing_N_guard_diag_maroon_PH01_UNVERIFIED',(ga.x,ga.y,0),(gb.x,gb.y,0),131.95,1.0,6)
guard('WS309_Kasser_landing_W_guard_diag_maroon_PH01_UNVERIFIED',(gc.x,gc.y,0),(ga.x,ga.y,0),131.95,1.0,8)
bpy.context.view_layer.update()
# ---------- 4. checks: terrain / deck / Kasser over the ramp floor
T=OB['Terrain_LiDAR_DTM_1m']
bad={}
for nm in ('Terrain_LiDAR_DTM_1m','COLE_plaza_deck_bs','COLE_plaza_edge_bs','Alexander Kasser Theater roof (LiDAR)'):
    o=OB[nm]; t=BVHTree.FromObject(o,dg); wi=o.matrix_world.inverted(); c=0
    for i in range(40):
        s=S0+0.1+(S1-0.2-S0)*i/39
        for dd in ((0.8,1.5,2.3) if s>SL else (-0.9,0.5,2.3)):
            w=W(s,dd,zf(s)+0.02); h=t.ray_cast(wi@w,(wi.to_3x3()@Vector((0,0,1))).normalized(),3.0)
            if h[0] is not None and (o.matrix_world@h[0]).z<zf(s)+0.9: c+=1
    bad[nm]=c
print(TAG,'pokes into ramp lane (hits within 0.9 m above floor)',bad)
print(TAG,'objects',len(col.objects))
