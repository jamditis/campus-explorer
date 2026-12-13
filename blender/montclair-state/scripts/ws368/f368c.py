# ws368 f368a: CCIS deck north end. The ws365 deck follows the LiDAR plateau (world-axis rectangle, north edge y 231.4 = the line
# (-6.5,41.1)-(0.86,44.3) in the bay frame), but the NJ 2020 ortho shows the white deck running straight north to v ~50 with tile beyond (v 51..56).
# The model's high block only reaches u ~3 at v 45..50 (east of that the LiDAR roof drops to the lower east roof at 141 behind the QE cover wall),
# so the deck is extended over that strip only: WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED, flat at 156.96 like ws365, polygon
# A(0.3, on the old north edge) - B(0.86,44.3) - C(3.0,45.23) - D(3.0,49.5) - E(0.3,49.5), same membrane + coping as ws365 on B-C-D-E-A.
# REV c: slope 0.42 m per m (about 23 deg) so the north slope lands on the WS364 eave (~154.0 at v 56.4); deck east edge u 2.2 (LiDAR cliff starts at u ~3); float limit 1.6 m.
# REV b: a new hip tile mesh (WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED, tile ring material) falls 0.35 m per m (about 19 deg) from both decks'
# edges with straight hips until it meets the LiDAR roof (first try raised 35 LiDAR vertices and came out as a sawtooth, test 1834). The old deck's coping on A-B (now inside the deck) is removed.
# UNVERIFIED: deck east edge u 3.0 (model limit, ortho shows ~11), north edge v 49.5 (ortho +-1 m), slope pitch.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ZD=156.96; S=0.42
P1=(-6.5,41.1); P2=(0.86,44.3); k=(P2[1]-P1[1])/(P2[0]-P1[0])
vA=P1[1]+k*(0.3-P1[0])
POLY=[(0.3,vA),(0.86,44.3),(2.2,P1[1]+k*(2.2-P1[0])),(2.2,49.5),(0.3,49.5)]
print('F368A poly',[(round(a,2),round(b,2)) for a,b in POLY])
def inside(u,v):
    c=False
    for i in range(len(POLY)):
        (x1,y1),(x2,y2)=POLY[i],POLY[(i+1)%len(POLY)]
        if (y1>v)!=(y2>v) and u<x1+(x2-x1)*(v-y1)/(y2-y1): c=not c
    return c
def dseg(p,a,b):
    ax,ay=a; bx,by=b; dx,dy=bx-ax,by-ay; t=max(0,min(1,((p[0]-ax)*dx+(p[1]-ay)*dy)/(dx*dx+dy*dy)))
    return math.hypot(p[0]-ax-t*dx,p[1]-ay-t*dy)
def dpoly(u,v):
    if inside(u,v): return 0.0
    return min(dseg((u,v),POLY[i],POLY[(i+1)%len(POLY)]) for i in range(len(POLY)))
# old deck: drop coping on A-B (deck edge points with u > 0.25 on the north edge line, v > 43.9)
dk=bpy.data.objects['WS365_CCIS_flat_roof_deck_ORTHO_UNVERIFIED']; dme=dk.data; dw=dk.matrix_world
bm=bmesh.new(); bm.from_mesh(dme); kill=[]
for f in bm.faces:
    if f.material_index!=1: continue
    c=dw@f.calc_center_median(); u,v,z=uvz(c)
    # coping faces whose centre lies within 0.35 m of segment A-B (inner strip is 0.25 m inboard)
    if dseg((u,v),POLY[0],POLY[1])<0.35 and u>0.2: kill.append(f)
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(dme); bm.free(); dme.update(); print('F368A old coping faces removed',len(kill))
# hip tile surface north of the decks (new mesh; the LiDAR roof is not edited): z = ZD-0.04 - S*h, h = hip distance (max signed edge distance)
# to the nearer deck (new piece or ws365 deck, both convex), floored at the LiDAR roof + 1 cm; cells left at the LiDAR floor, cells inside a deck,
# cells off the high block (LiDAR < 153.5) and cells that would float > 1.0 m over the LiDAR are skipped.
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world
bb0=bmesh.new(); bb0.from_mesh(me); bb0.transform(mw); bvh=BVHTree.FromBMesh(bb0); bb0.free()
def hitz(x,y):
    h=bvh.ray_cast(Vector((x,y,170)),Vector((0,0,-1)),40); return None if h[0] is None else h[0].z
def hipd(P,u,v):
    cu=sum(p[0] for p in P)/len(P); cv=sum(p[1] for p in P)/len(P); best=-1e9
    for i in range(len(P)):
        (x1,y1),(x2,y2)=P[i],P[(i+1)%len(P)]; ex,ey=x2-x1,y2-y1; L=math.hypot(ex,ey)
        if L<1e-6: continue
        nx,ny=ey/L,-ex/L
        if nx*(cu-x1)+ny*(cv-y1)>0: nx,ny=-nx,-ny
        best=max(best,nx*(u-x1)+ny*(v-y1))
    return best
OLD=[]
for x,y in [(15.3,198.4),(23.3,198.4),(23.3,231.4),(15.3,231.4)]:
    u,v,_=uvz(Vector((x,y,0))); OLD.append((u,v))
NEWP=[POLY[0],POLY[2],POLY[3],POLY[4]]
def surf(u,v):
    h=min(hipd(NEWP,u,v),hipd(OLD,u,v)); return ZD-0.04-S*max(0.0,h), h<=0
G=0.25; us=[-10+G*i for i in range(int(19/G)+1)]; vs=[40+G*j for j in range(int(17/G)+1)]
grid={}
for i,u in enumerate(us):
    for j,v in enumerate(vs):
        p=W(u,v,0); hz=hitz(p.x,p.y); t,ins=surf(u,v)
        grid[i,j]=(u,v,t,hz,ins)
bmh=bmesh.new(); VV={}
def vert(i,j):
    if (i,j) not in VV:
        u,v,t,hz,ins=grid[i,j]; VV[i,j]=bmh.verts.new(tuple(W(u,v,max(t,(hz or 0)+0.01))))
    return VV[i,j]
nc=0
for i in range(len(us)-1):
    for j in range(len(vs)-1):
        C=[grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]]
        if any(c[3] is None or c[3]<153.5 for c in C): continue
        if all(c[4] for c in C): continue
        if all(c[2]<=c[3]+0.01 for c in C): continue
        if any(c[2]-c[3]>1.6 for c in C): continue
        bmh.faces.new([vert(i,j),vert(i+1,j),vert(i+1,j+1),vert(i,j+1)]); nc+=1
names=[m.name if m else None for m in me.materials]
hm=bpy.data.meshes.new('WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED'); bmh.to_mesh(hm); bmh.free()
hm.materials.append(bpy.data.materials['WS363_CCIS_roof_tile_ring'])
for f in hm.polygons: f.use_smooth=False
ho=bpy.data.objects.new('WS368_CCIS_N_end_hip_tile_ORTHO_UNVERIFIED',hm); (ro.users_collection[0] if ro.users_collection else bpy.context.scene.collection).objects.link(ho)
print('F368A hip tile cells',nc)
# new deck piece + coping (as ws365)
pts=[]
for i in range(len(POLY)):
    a=W(*POLY[i],0); b=W(*POLY[(i+1)%len(POLY)],0); m=max(1,int(round((b-a).length/0.5)))
    for t in range(m): pts.append((a+(b-a)*(t/m),i))
cu=sum(p[0] for p in POLY)/len(POLY); cv=sum(p[1] for p in POLY)/len(POLY); cen=W(cu,cv,0)
bm=bmesh.new()
top=[bm.verts.new((p.x,p.y,ZD)) for p,_ in pts]; f=bm.faces.new(top); f.material_index=0
if f.normal.z<0: f.normal_flip()
area=f.calc_area()
def low(p):
    d=(p-cen); d.z=0; d.normalize(); h=hitz(p.x+d.x*0.15,p.y+d.y*0.15)
    return ZD-max(0.30,min(1.0,ZD-((h if h is not None else ZD)-0.10)))
for j in range(len(pts)):
    a,ia=pts[j]; b,_=pts[(j+1)%len(pts)]
    if ia==0: continue  # A-B joins the old deck: no coping
    e=(b-a).normalized(); nin=Vector((-e.y,e.x,0))
    if nin.dot(cen-(a+b)/2)<0: nin=-nin
    A=bm.verts.new((a.x,a.y,low(a))); B=bm.verts.new((b.x,b.y,low(b)))
    C=bm.verts.new((b.x,b.y,ZD+0.08)); D=bm.verts.new((a.x,a.y,ZD+0.08))
    E=bm.verts.new(tuple(b+nin*0.25+Vector((0,0,ZD+0.08)))); G=bm.verts.new(tuple(a+nin*0.25+Vector((0,0,ZD+0.08))))
    E2=bm.verts.new(tuple(b+nin*0.25+Vector((0,0,ZD-0.01)))); G2=bm.verts.new(tuple(a+nin*0.25+Vector((0,0,ZD-0.01))))
    for q in ((A,B,C,D),(D,C,E,G),(G,E,E2,G2)):
        ff=bm.faces.new(q); ff.material_index=1
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.002)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if f.material_index==0])
nm='WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED'
m2=bpy.data.meshes.new(nm); bm.to_mesh(m2); bm.free()
for m in dme.materials: m2.materials.append(m)
ob=bpy.data.objects.new(nm,m2); (dk.users_collection[0]).objects.link(ob)
print('F368A deck area %.1f faces %d'%(area,len(m2.polygons)))
