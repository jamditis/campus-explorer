# ws306 f306a (merge208 CHAIN): Kasser front, from Joe's photos 01/02 (Dec 3 2026, refs/joe/0[12]_*_joe_20261203.jpg).
# Photos: a WIDE flight of white stairs (~9-10 risers) rises straight up to the arcade porch under the ALEXANDER lettering,
# with maroon pipe handrails (rails splitting the run + end rails), and a straight white-walled ADA ramp at its WEST end,
# parallel to the stair, between tall white parapet walls with a maroon handrail on each, a drain grate at its foot and a
# landing part-way up beside the stair. The model had no stair along the arcade's south edge (a 1.65 m drop behind a guard rail,
# from upper plaza ~130.22 to arcade floor 131.87) and no ramp. LiDAR 2023 (las306.py) shows a 130.3 -> 131.8 rise over ~3.5 m
# at x -184..-177, y -61..-57.5 (a stair) and a ~130.8 plateau at x -189..-185, y -60..-58 (the ramp landing).
# UNVERIFIED: the model's arcade edge sits at y -60.7 (LiDAR suggests ~y -58), so the stair foot is ~2.5 m south of LiDAR;
# the ramp's run 2 (landing -> arcade) is not modelled; widths, rail spacing, wall heights from the photos by eye.
import bpy, bmesh
from mathutils import Vector
TAG='F306A'; OB=bpy.data.objects; MA=bpy.data.materials
def mat(n):
    m=MA.get(n); assert m is not None, n; return m
M_STEP=mat('Kasser_step_concrete_cm'); M_NOSE=mat('Kasser_step_nosing_cm'); M_WALL=mat('Arcade_stucco_white_ck')
M_RAIL=mat('Arcade_rail_maroon_ck'); M_DARK=mat('Arcade_joint_dark_ck')
col=bpy.data.collections.new('WS306_Kasser_front_stair_ramp_JOE20261203'); bpy.context.scene.collection.children.link(col)
def boxes(name, bx, mats):
    bm=bmesh.new()
    for (x0,x1,y0,y1,z0,z1,mi) in bx:
        vs=[bm.verts.new((x,y,z)) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)]
        for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
            bm.faces.new([vs[i] for i in f]).material_index=mi
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def tube(name, pts, r=0.021, seg=8):
    # pipe along a polyline (round section), maroon
    import math
    bm=bmesh.new(); rings=[]
    for i,p in enumerate(pts):
        p=Vector(p); d=(Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)])).normalized()
        a=Vector((0,0,1)) if abs(d.z)<0.9 else Vector((1,0,0)); u=d.cross(a).normalized(); v=d.cross(u).normalized()
        rings.append([bm.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for a,b in zip(rings,rings[1:]):
        for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M_RAIL)
    o=bpy.data.objects.new(name,me); col.objects.link(o); return o
# --- wide stair: 10 risers, 130.22 -> 131.87 (arcade floor), top edge y -60.7, treads 0.333, x -186.05 .. -178.45
Z0,ZT,YT,TD,N=130.22,131.87,-60.70,0.333,10; H=(ZT-Z0)/N; XW,XE=-186.05,-178.45
st=[]; no=[]
for i in range(1,N):
    yf=YT-(N-i)*TD; zt=Z0+i*H
    st.append((XW,XE,yf,YT+0.02,129.85,zt-0.03,0)); no.append((XW,XE,yf,yf+0.05,zt-0.03,zt,1)); no.append((XW,XE,yf+0.05,YT+0.02,zt-0.03,zt,0))
S=boxes('WS306_Kasser_front_wide_stair_10risers_PHOTO_JOE20261203_UNVERIFIED_y',st+no,[M_STEP,M_NOSE])
def nose(x):  # nosing line (x,y,z) pairs for a rail
    return [(x,YT-(N-i)*TD+0.15,Z0+i*H) for i in range(1,N)]
rails=[]
for k,x in enumerate((-183.5,-180.9,-178.75)):
    n=nose(x); a=n[0]; b=n[-1]; up=0.90
    pts=[(x,a[1]-0.35,a[2]+0.05),(x,a[1]-0.30,a[2]+up),(x,b[1]+0.10,b[2]+up),(x,b[1]+0.40,b[2]+up),(x,b[1]+0.45,b[2]+0.05)]
    rails.append(tube('WS306_Kasser_front_stair_handrail_%d_maroon_PHOTO_JOE20261203'%k,pts))
    for (yy,zz) in ((a[1]-0.30,a[2]),(n[4][1],n[4][2]),(b[1]+0.40,b[2])):
        rails.append(tube('WS306_Kasser_front_stair_handrail_%d_post_%d'%(k,len(rails)),[(x,yy,zz-0.05),(x,yy,zz+up)]))
    if k<2:  # center rails are doubled (two pipes 0.25 m apart in the photos)
        pts2=[(x+0.25,p[1],p[2]) for p in pts]; rails.append(tube('WS306_Kasser_front_stair_handrail_%db_maroon_PHOTO_JOE20261203'%k,pts2))
# --- ramp west of the stair: clear x -188.00 .. -186.30, foot y -67.90 (130.25) -> y -61.60 (130.77, 8.3 %), landing to y -60.70
RX0,RX1,YF,YL,ZF,ZL=-188.00,-186.30,-67.90,-61.60,130.25,130.77
bm=bmesh.new()
v=[bm.verts.new(c) for c in ((RX0,YF,ZF),(RX1,YF,ZF),(RX1,YL,ZL),(RX0,YL,ZL),(RX0,YT,ZL),(RX1,YT,ZL),
                              (RX0,YF,129.85),(RX1,YF,129.85),(RX1,YT,129.85),(RX0,YT,129.85))]
for f in ((0,1,2,3),(3,2,5,4),(6,9,8,7),(0,6,7,1),(1,7,8,5,2),(0,3,4,9,6),(4,5,8,9)): bm.faces.new([v[i] for i in f])
me=bpy.data.meshes.new('WS306_Kasser_ADA_ramp_floor'); bm.to_mesh(me); bm.free(); me.materials.append(M_STEP)
R=bpy.data.objects.new('WS306_Kasser_ADA_ramp_floor_concrete_PHOTO_JOE20261203_UNVERIFIED_slope',me); col.objects.link(R)
WT=131.55
W=boxes('WS306_Kasser_ADA_ramp_parapet_walls_white_PHOTO_JOE20261203_UNVERIFIED_height',
        [(RX0-0.25,RX0,YF-0.25,YT,129.85,WT,0),(RX1,RX1+0.25,YF-0.25,YL,129.85,WT,0),(RX0-0.25,RX1+0.25,YF-0.25,YF,129.85,ZF+0.02,0)][:2],[M_WALL])
G=boxes('WS306_Kasser_ADA_ramp_foot_drain_grate_PHOTO_JOE20261203',[(RX0+0.05,RX1-0.05,YF-0.60,YF-0.05,ZF-0.03,ZF+0.012,0)],[M_DARK])
for k,x in enumerate((RX0+0.06,RX1-0.06)):
    pts=[(x,YF+0.3,ZF+0.05),(x,YF+0.30,ZF+0.86),(x,YL,ZL+0.86),(x,YL+0.30,ZL+0.86),(x,YL+0.32,ZL+0.70)]
    rails.append(tube('WS306_Kasser_ADA_ramp_wall_handrail_%d_maroon_PHOTO_JOE20261203'%k,pts))
print(TAG,'stair',S.name,'treads',N-1,'H',round(H,3),'foot y',round(YT-(N-1)*TD,2),'ramp',R.name,'rails',len(rails))
# --- the arcade-edge guard rail over the new stair's width goes (the photos show the stair rising straight into the porch)
K=OB['Alexander Kasser Theater roof (LiDAR)']; km=K.data; kw=K.matrix_world
ri=[i for i,s in enumerate(K.material_slots) if s.name=='Arcade_rail_maroon_ck'][0]
bmk=bmesh.new(); bmk.from_mesh(km); bmk.faces.ensure_lookup_table()
dead=[f for f in bmk.faces if f.material_index==ri and (lambda c:(XW-0.05<c.x<XE+0.05 and -61.6<c.y<-57.0 and c.z>131.0))(kw@f.calc_center_median())]
print(TAG,'arcade edge rail faces removed',len(dead))
bmesh.ops.delete(bmk,geom=dead,context='FACES'); bmk.to_mesh(km); bmk.free(); km.update()
for o in col.objects:
    o['source']='Joe photos 01/02 2026-12-03 (Kasser front stairs + ADA ramp); ws306 f306a'
bpy.context.view_layer.update()
print(TAG,'objects',len(col.objects))
