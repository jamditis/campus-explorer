# ws307 f307a (merge208 CHAIN, on main ws306c): Kasser front ramp landing + Cole arcade cafe tables, from Joe's Dec 3 photos.
# 1. Codex P2 on #363: the landing's side opening onto the stair was 0.50 m (< 0.60 m walking capsule). Rebuild the ramp parapet
#    walls with the east-wall opening at d 1.70..2.60 (0.90 m clear): treads beside it 130.73 / 130.89 / 131.06 vs landing 130.82
#    (-9..+24 cm, under the 0.5 m step limit). East wall handrail re-cut to end at the opening.
# 2. Photo 01: tall maroon guard railings with diagonal infill bars on the walls around the upper landing (left: along the higher
#    terrace edge beside the landing; right: on the white wall between the landing and the stair's upper treads). Modelled as
#    1.0 m guard panels (top rail, bottom rail, posts ~1.2 m, diagonal bars ~0.15 m) on the west parapet top (d -0.0..2.45, where
#    the terrace floor 131.87 stands 1.05 m over the landing) and on the east wall top (d 0..1.70). Spacing/height UNVERIFIED.
# 3. Photo 03: black cafe tables with chairs to the right of the statue groups, just in front of the arches. Four round black
#    tables (0.8 m) with three chairs each, along the arc at f 0.40..0.31 (north of the f 0.445 group), 1.6-2.6 m inside the wall,
#    seated on COLE_plaza_deck_bs by BVH ray. Count/spots UNVERIFIED (photo shows ~5-6 tables).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F307A'; OB=bpy.data.objects; MA=bpy.data.materials
P0=Vector((-187.0,-57.87,0)); U=Vector((0.9662,-0.2577,0)); NN=Vector((-0.2577,-0.9662,0))
def W(s,d,z): return P0+U*s+NN*d+Vector((0,0,z))
def mat(n):
    m=MA.get(n); assert m is not None, n; return m
M_WALL=mat('Arcade_stucco_white_ck'); M_RAIL=mat('Arcade_rail_maroon_ck'); M_BLK=mat('PowderCoat_Black')
col=bpy.data.collections.get('WS306_Kasser_front_stair_ramp_JOE20261203'); assert col
def mkobj(name,b,mats,c=col):
    me=bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); c.objects.link(o); return o
def addbox(b,corners_fn,bx,mi=0):
    s0,s1,d0,d1,z0,z1=bx
    vs=[b.verts.new(corners_fn(s,d,z)) for z in (z0,z1) for d in (d0,d1) for s in (s0,s1)]
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
def addtube(b,pts,r=0.021,seg=8,mi=0):
    rings=[]; P=[Vector(p) for p in pts]
    for i,p in enumerate(P):
        dv=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(dv.z)<0.9 else Vector((1,0,0)); u=dv.cross(a).normalized(); v=dv.cross(u).normalized()
        rings.append([b.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*r) for k in range(seg)])
    for ra,rb in zip(rings,rings[1:]):
        for k in range(seg): b.faces.new((ra[k],ra[(k+1)%seg],rb[(k+1)%seg],rb[k])).material_index=mi
    b.faces.new(rings[0][::-1]).material_index=mi; b.faces.new(rings[-1]).material_index=mi
# ---------- 1. walls with a wider opening
RW0,RC0,RC1,RW1=0.0,0.25,1.95,2.2; DM,DL,ZM,ZL=9.30,2.40,130.25,130.82; WT=131.95; OP0,OP1=1.70,2.60
wo=[o for o in col.objects if o.name.startswith('WS306_Kasser_ADA_ramp_parapet_walls')][0]
b=bmesh.new()
for bx in ((RW0,RC0,-0.02,DM,129.85,WT),(RC1,RW1,OP1,DM,129.85,WT),(RC1,RW1,-0.02,OP0,129.85,WT)): addbox(b,W,bx)
bmesh.ops.recalc_face_normals(b,faces=b.faces); old=wo.data; b.to_mesh(old); b.free(); old.update()
hr=[o for o in col.objects if o.name.startswith('WS306_Kasser_ADA_ramp_wall_handrail_1')][0]
s=RC1-0.07; zr=lambda d: (ZM+(ZL-ZM)*(DM-d)/(DM-DL) if d>DL else ZL)+0.86
b=bmesh.new(); addtube(b,[W(s,DM-0.15,ZM+0.10),W(s,DM-0.15,zr(DM-0.15)),W(s,OP1+0.1,zr(OP1+0.1)),W(s,OP1+0.1,zr(OP1+0.1)-0.76)])
b.to_mesh(hr.data); b.free(); hr.data.update()
print(TAG,'opening',OP0,OP1,'clear',round(OP1-OP0,2))
# ---------- 2. diagonal-bar guard panels on the landing walls
def guard(name,sc,d0,d1,zb,ht=1.0):
    b=bmesh.new(); L=d1-d0; n=max(2,int(round(L/1.2)))
    for k in range(n+1):
        d=d0+L*k/n; addtube(b,[W(sc,d,zb),W(sc,d,zb+ht)],r=0.022)
    addtube(b,[W(sc,d0,zb+ht),W(sc,d1,zb+ht)],r=0.024); addtube(b,[W(sc,d0,zb+0.10),W(sc,d1,zb+0.10)],r=0.016)
    m=int(L/0.15)
    for k in range(m):  # diagonal infill: alternating-free single direction, as photo 01 (parallel diagonals)
        da=d0+L*k/m; db=min(d1,da+0.55)
        za=zb+0.10; zz=za+(ht-0.10)*(db-da)/0.55
        addtube(b,[W(sc,da,za),W(sc,db,zz)],r=0.009,seg=6)
    return mkobj(name,b,[M_RAIL])
guard('WS307_Kasser_ramp_landing_W_guard_diagonal_maroon_PHOTO01_JOE20261203_UNVERIFIED',(RW0+RC0)/2,-0.0,DL+0.05,WT)
guard('WS307_Kasser_ramp_landing_E_guard_diagonal_maroon_PHOTO01_JOE20261203_UNVERIFIED',(RC1+RW1)/2,0.0,OP0-0.05,WT)
# ---------- 3. cafe tables by the arcade
Wl=[o for o in OB if o.name.startswith('Plaza long arched wall ARC_ws88')][0]
B=[Wl.matrix_world@v.co for v in Wl.data.vertices]
A=np.array([[p.x,p.y,1.0] for p in B]); bb=np.array([-(p.x*p.x+p.y*p.y) for p in B]); D,E,F=np.linalg.lstsq(A,bb,rcond=None)[0]
C=Vector((-D/2,-E/2)); r=math.sqrt(C.x**2+C.y**2-F)
mv=sum(((Vector((p.x,p.y))-C).normalized() for p in B),Vector((0,0))).normalized(); am=math.atan2(mv.y,mv.x)
ang=[am+math.atan2(mv.x*(p.y-C.y)-mv.y*(p.x-C.x),mv.x*(p.x-C.x)+mv.y*(p.y-C.y)) for p in B]; a0,a1=min(ang),max(ang)
nA=Vector((math.cos(a0),math.sin(a0))); nB=Vector((math.cos(a1),math.sin(a1)))
if (C+nA*r).y<(C+nB*r).y: a0,a1=a1,a0
dk=OB['COLE_plaza_deck_bs']; dm=dk.matrix_world
T=BVHTree.FromPolygons([dm@v.co for v in dk.data.vertices],[tuple(p.vertices) for p in dk.data.polygons])
c2=bpy.data.collections.new('WS307_Cole_arcade_cafe_tables_PHOTO03_JOE20261203'); bpy.context.scene.collection.children.link(c2)
def cyl(b,c,rad,z0,z1,seg=16):
    bot=[b.verts.new(c+Vector((rad*math.cos(2*math.pi*k/seg),rad*math.sin(2*math.pi*k/seg),z0))) for k in range(seg)]
    top=[b.verts.new(c+Vector((rad*math.cos(2*math.pi*k/seg),rad*math.sin(2*math.pi*k/seg),z1))) for k in range(seg)]
    for k in range(seg): b.faces.new((bot[k],bot[(k+1)%seg],top[(k+1)%seg],top[k]))
    b.faces.new(bot[::-1]); b.faces.new(top)
def chair(b,c,face,z):  # face = unit vector the sitter faces (toward the table)
    f=Vector((face.x,face.y,0)).normalized(); sd=Vector((-f.y,f.x,0))
    def L(x,y,zz): return c+sd*x+f*y+Vector((0,0,z+zz))
    def bx(x0,x1,y0,y1,z0,z1): addbox(b,lambda xx,yy,zz: L(xx,yy,zz),(x0,x1,y0,y1,z0,z1))
    bx(-0.21,0.21,-0.21,0.21,0.43,0.46)                       # seat
    bx(-0.21,0.21,-0.23,-0.20,0.46,0.86)                      # back
    for x in (-0.19,0.19):
        for y in (-0.19,0.19): bx(x-0.012,x+0.012,y-0.012,y+0.012,0.0,0.43)
NT=0
for k,(f,off) in enumerate(((0.400,1.9),(0.375,2.7),(0.345,1.7),(0.315,2.5))):
    a=a0+(a1-a0)*f; rad=Vector((math.cos(a),math.sin(a))); q=C+rad*(r-0.35-off)
    hit=T.ray_cast(Vector((q.x,q.y,150)),Vector((0,0,-1)))
    if not hit[0]: print(TAG,'table',k,'no deck hit, skipped'); continue
    z=hit[0].z+0.003; cq=Vector((q.x,q.y,0))
    b=bmesh.new(); cyl(b,cq,0.40,z+0.72,z+0.75); cyl(b,cq,0.035,z,z+0.72,8); cyl(b,cq,0.25,z,z+0.03,12)
    for j in range(3):
        t=a*1.7+k+j*2*math.pi/3; dv=Vector((math.cos(t),math.sin(t),0)); chair(b,cq+dv*0.68+Vector((0,0,0)),-dv,z)
    bmesh.ops.recalc_face_normals(b,faces=b.faces)
    o=mkobj('WS307_Cole_arcade_cafe_table_%d_3chairs_black_PHOTO03_JOE20261203_UNVERIFIED_pos'%k,b,[M_BLK],c2); NT+=1
    print(TAG,'table',k,'at',tuple(round(v,2) for v in (q.x,q.y,z)))
for o in list(c2.objects)+[x for x in col.objects if x.name.startswith('WS307_')]:
    o['source']='Joe photos 01/03 2026-12-03; ws307 f307a'
bpy.context.view_layer.update(); print(TAG,'tables',NT)
