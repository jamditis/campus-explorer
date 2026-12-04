# ws315 f315a (merge208 CHAIN on ws314c): SC Annex sunken walk, Joe's Dec 3 photos 05-07 (never committed).
# Same frame as f314b: origin (-12,266), U=(0.913,-0.409) along the walk (ESE), NN=(0.409,0.913) toward L0_low's south face.
# (1) Flat concrete walk slab (photo 07: light poured concrete with sawcut joints, not the dark draped paving). The draped paving
#     falls ~0.5 m across the walk (artifact of the drape, no 2023 LiDAR here). AGENTS rule 6: raise paving only -> the slab top is
#     the running max of the old paving across the walk +3 cm, with a 1 % cross-fall to the facade; never below the old surface.
# (2) West descent stair (photo 07): treads/risers from the plaza (139.25) down to the slab, between the S wall and the N return,
#     granite top step, charcoal nosing strips.
# (3) White cap-rail guards on square posts (photos 05/07): both stair sides (sloped with the nosings) and along the S wall coping.
# (4) ws314 door/glass/sign/lettering/canopy lifted with the slab so the threshold sits on it.
# UNVERIFIED: riser count/height (from model levels), slab level, rail heights/post spacing, that the S-wall guard runs full length.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F315A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-12.0,266.0,0)); U=Vector((0.913,-0.409,0)); NN=Vector((0.409,0.913,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
def mat(n,fb='Arcade_stucco_white_ck'): return MA.get(n) or MA[fb]
M_SLAB=mat('WS248_Paving_concrete_walk_joints_1p524m_UV','Paving_concrete'); M_STEP=mat('WS35_concrete_steps')
M_GRAN=mat('WS35_grey_granite'); M_NOSE=mat('WS119_stair_nosing_charcoal_UNVERIFIED','Arcade_joint_dark_ck')
M_RAIL=mat('WS23_Annex_coping_white_JoePhoto'); M_POST=MA['Arcade_stucco_white_ck']
col=bpy.data.collections['WS314_SC_Annex_sunken_entry_JOE20261203']
SRC='Joe photos 05-07 2026-12-03 (SC Annex sunken walk) + model paving heights; ws315 f315a'
for n in [o.name for o in OB if o.name.startswith('WS315_SC_')]:
    o=OB[n]; me=o.data; OB.remove(o,do_unlink=True); bpy.data.meshes.remove(me)
# old surfaces (base meshes; no modifiers on these)
trees=[]
for n in ('QXP_pedestrian_area_313024781_paving_UNVERIFIED','SA_ground_lower_patch_UNVERIFIED','RZ2_SC_LiDAR_ground_patch_UNVERIFIED','QXP_pedestrian_area_313027423_paving_UNVERIFIED'):
    o=OB.get(n)
    if o is None or o.type!='MESH': print(TAG,'missing',n); continue
    mw=o.matrix_world; trees.append(BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]))
def zold(s,d):
    best=-1e9
    for t in trees:
        r=t.ray_cast(W(s,d,170),Vector((0,0,-1)),80)
        if r[0] is not None: best=max(best,r[0].z)
    return best
def dface(s): return 6.4 if s<8.0 else 6.4+0.0176*(s-8.0)
XF=0.01   # cross-fall toward the facade
ds=[0.95+0.25*k for k in range(23)]
raw={}
for i in range(0,111):
    s=1.0+0.25*i
    raw[round(s,2)]=max(zold(s,d)+XF*(d-0.95) for d in ds if d<=dface(s)+0.25)+0.03
def zc(s):  # running max over +-0.75 m (so the flat-across slab is never under the old surface)
    ks=[k for k in raw if abs(k-s)<=0.76]; return max(raw[k] for k in ks)
def zf(s,d): return zc(s)-XF*(d-0.95)
# ---- stair: the old drape slopes 139.2 -> 137.5 over s 0..7 (an interpolated stair, no 2023 LiDAR); photo 07 shows a stair
# straight down to a flat floor. Floor level = the old surface's flat middle (s 8..12) -> 12 risers, T 0.34 from s 1.15.
ZT=139.25; T=0.34; S0=1.15
ZFL=round(min(zc(s) for s in (8,9,10,11,12)),3)
NR=12; H=(ZT-ZFL)/NR; SF=S0+(NR-1)*T
print(TAG,'stair risers',NR,'h',round(H,3),'foot s',round(SF,2),'floor',ZFL)
# level past the door (s 17.2..19.4), then one straight ramp up to the E end's old grade (Codex P2 on #369: the first version
# jumped from ZFL to the old profile at s 19, a 14 cm ridge across the door); slope ~10 %, UNVERIFIED (photo 07 shows the walk rising at its E end)
SR0=19.6; ZE=zc(27.1)
def zf(s,d): return (ZFL if s<=SR0 else ZFL+(ZE-ZFL)*(min(s,27.1)-SR0)/(27.1-SR0))-XF*(d-0.95)
print(TAG,'E ramp',SR0,'->27.1',ZFL,'->',round(ZE,3),'slope %',round(100*(ZE-ZFL)/(27.1-SR0),1))
# cut the old draped surfaces inside the walk footprint (s S0..27.1, d 0.9..facade): they slope through the stair and floor
def SDw(w): q=Vector((w.x,w.y,0))-P0; return q.dot(U),q.dot(NN)
for n in ('QXP_pedestrian_area_313024781_paving_UNVERIFIED','SA_ground_lower_patch_UNVERIFIED','RZ2_SC_LiDAR_ground_patch_UNVERIFIED'):
    o=OB[n]; aw=o.matrix_world; ai=aw.inverted(); bm=bmesh.new(); bm.from_mesh(o.data)
    def inz(f):
        s,d=SDw(aw@f.calc_center_median()); return S0-2<s<29.1 and -1<d<9
    def bis(co,no):
        g=[f for f in bm.faces if inz(f)]; ge=list({e for f in g for e in f.edges}); gv=list({v for f in g for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=g+ge+gv,plane_co=ai@co,plane_no=(ai.to_3x3()@no).normalized())
    bis(W(S0,0,0),U); bis(W(27.1,0,0),U); bis(W(0,0.9,0),NN)
    dead=[]
    for f in bm.faces:
        s,d=SDw(aw@f.calc_center_median())
        if S0+0.003<s<27.1-0.003 and 0.903<d<dface(s)+0.3: dead.append(f)
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print(TAG,'cut',n,len(dead))
DS0,DS1=0.9,6.4
b=bmesh.new(); bg=bmesh.new(); bn=bmesh.new()
def box(bb,s0,s1,d0,d1,z0,z1):
    vs=[bb.verts.new(W(s,d,(z0 if k==0 else z1))) for k in (0,1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): bb.faces.new([vs[i] for i in fi])
lowest_gap=9
for k in range(1,NR):
    s0=S0+(k-1)*T; s1=s0+T; z=ZT-k*H
    box(bg if k==1 else b,s0,s1,DS0,DS1,136.4,z)
    box(bn,s0,s0+0.04,DS0+0.02,DS1-0.02,z,z+0.006)      # nosing strip
print(TAG,'stair tread clearance over old surface min',round(lowest_gap,3))
# ---- slab: 0.5 m strips from the stair foot to the E riser, d 0.9 .. facade
sl=bmesh.new(); uv=sl.loops.layers.uv.new('UVMap')
ss=[SF+0.5*i for i in range(int((27.1-SF)/0.5)+1)]+[27.1,SR0]; ss=sorted(set(round(x,3) for x in ss if x<=27.1))
dd=[0.9+0.5*j for j in range(12)]
grid={}
for s in ss:
    df=dface(s)
    grid[s]=[0.9+(df+0.12-0.9)*j/11 for j in range(12)]
mind=9
for a,c in zip(ss,ss[1:]):
    ra,rc=grid[a],grid[c]; m=min(len(ra),len(rc))
    for j in range(m-1):
        q=[(a,ra[j]),(c,rc[j]),(c,rc[j+1]),(a,ra[j+1])]
        vs=[sl.verts.new(W(s,d,zf(s,d))) for s,d in q]
        f=sl.faces.new(vs)
        for lp,(s,d) in zip(f.loops,q): lp[uv].uv=(s,d)
    for s,d in ((a,ra[0]),(a,2.5),(a,4.5),(a,6.0)):
        if d<dface(s): mind=min(mind,zf(s,d)-zold(s,d))
print(TAG,'slab clearance over old surface min',round(mind,3))
bmesh.ops.remove_doubles(sl,verts=sl.verts,dist=0.001)
def mk(name,bb,mats):
    assert len(name)<=63,(name,len(name))
    bmesh.ops.recalc_face_normals(bb,faces=bb.faces); me=bpy.data.meshes.new(name); bb.to_mesh(me); bb.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); o['source']=SRC; return o
so=mk('WS315_SC_Annex_walk_slab_concrete_sawcut_PH07_UNVERIFIED',sl,[M_SLAB])
dn=sum(1 for p in so.data.polygons if p.normal.z<0.5); print(TAG,'slab faces',len(so.data.polygons),'non-up',dn)
mk('WS315_SC_Annex_W_stair_treads_PH07_UNVERIFIED',b,[M_STEP])
mk('WS315_SC_Annex_W_stair_top_step_granite_PH07_UNVERIFIED',bg,[M_GRAN])
mk('WS315_SC_Annex_W_stair_nosings_UNVERIFIED',bn,[M_NOSE])
# ---- rails: white cap rail 0.16 x 0.07 on 0.07 posts
def rail(bb,pts,step=1.4):
    # pts: list of (s,d,zbase) polyline; posts at ends + every ~step; cap at zbase+0.95
    import math
    for (s0,d0,z0),(s1,d1,z1) in zip(pts,pts[1:]):
        L=abs(s1-s0); n=max(1,round(L/step))
        for i in range(n+1):
            t=i/n; s=s0+(s1-s0)*t; d=d0+(d1-d0)*t; z=z0+(z1-z0)*t
            box(bb,s-0.035,s+0.035,d-0.035,d+0.035,z-0.02,z+0.88)
        # cap: sloped prism
        hw=0.08; vs=[]
        for (s,d,z) in ((s0,d0,z0),(s1,d1,z1)):
            for dd_,zz in ((d-hw,z+0.88),(d+hw,z+0.88),(d+hw,z+0.95),(d-hw,z+0.95)):
                vs.append(bb.verts.new(W(s,dd_,zz)))
        for fi in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)): bb.faces.new([vs[i] for i in fi])
rb=bmesh.new()
nose=lambda s: ZT-max(0,min(NR-1,(s-S0)/T))*H   # approx nosing line
for d in (1.12,6.18):
    pts=[(S0-0.25,d,ZT),(SF,d,ZFL+H),(SF+0.6,d,ZFL)]
    rail(rb,pts,1.2)
mk('WS315_SC_Annex_W_stair_cap_rails_white_PH07_UNVERIFIED',rb,[M_RAIL])
# S wall guard on the ws314 coping (top = ztop(s)+0.07), d 0.65
def ztop(s): return 139.25 if s<=14 else (139.25-0.70*(s-14)/8 if s<22 else 138.55)
gb=bmesh.new()
rail(gb,[(1.2,0.65,ztop(1.2)+0.07),(14.0,0.65,ztop(14)+0.07),(22.0,0.65,ztop(22)+0.07),(27.2,0.65,ztop(27.2)+0.07)],1.6)
mk('WS315_SC_Annex_S_wall_guard_cap_rail_PH05_UNVERIFIED',gb,[M_RAIL])
# ---- lift the ws314 door kit so the threshold sits on the slab (old threshold 137.12)
sd=(17.2+19.4)/2; DFc=6.4+0.0176*(sd-8); znew=zf(sd,DFc-0.1)
dz=round(znew-137.10,3); print(TAG,'door kit lift',dz)
for n in ('WS314_SC_Annex_door_frame_PH05_UNVERIFIED','WS314_SC_Annex_door_glass_PH05_UNVERIFIED','WS314_SC_Annex_sign_plaque_PH06_UNVERIFIED',
          'WS314_SC_Annex_sign_lettering_PH06_UNVERIFIED','WS314_SC_Annex_entry_canopy_PH06_UNVERIFIED'):
    o=OB[n]
    if o.get('ws315_lift') is None and dz>0:
        o.data.transform(__import__('mathutils').Matrix.Translation((0,0,dz))); o['ws315_lift']=dz
print(TAG,'profile',[(k,round(zc(k),2)) for k in (2,4,5,6,8,10,14,18,22,25,27)])
