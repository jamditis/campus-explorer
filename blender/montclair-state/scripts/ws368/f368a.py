# ws368 f368a: CCIS deck north end. The ws365 deck follows the LiDAR plateau (world-axis rectangle, north edge y 231.4 = the line
# (-6.5,41.1)-(0.86,44.3) in the bay frame), but the NJ 2020 ortho shows the white deck running straight north to v ~50 with tile beyond (v 51..56).
# The model's high block only reaches u ~3 at v 45..50 (east of that the LiDAR roof drops to the lower east roof at 141 behind the QE cover wall),
# so the deck is extended over that strip only: WS368_CCIS_deck_north_end_ORTHO_UNVERIFIED, flat at 156.96 like ws365, polygon
# A(0.3, on the old north edge) - B(0.86,44.3) - C(3.0,45.23) - D(3.0,49.5) - E(0.3,49.5), same membrane + coping as ws365 on B-C-D-E-A.
# The LiDAR roof around it is raised (never lowered) to a tile slope falling 0.35 m per m from the new coping (about 19 deg) until it meets
# the LiDAR surface; only vertices above 155.0 with u <= 8 and v >= 42 move, so the east cliff/QE cover wall and the west slope stay.
# Changed slope faces -> WS363_CCIS_roof_tile_ring (old index in face attr ws368_mi_prev). The old deck's coping on A-B (now inside the deck) is removed.
# UNVERIFIED: deck east edge u 3.0 (model limit, ortho shows ~11), north edge v 49.5 (ortho +-1 m), slope pitch.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def W(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ZD=156.96; S=0.35
P1=(-6.5,41.1); P2=(0.86,44.3); k=(P2[1]-P1[1])/(P2[0]-P1[0])
vA=P1[1]+k*(0.3-P1[0])
POLY=[(0.3,vA),(0.86,44.3),(3.0,P1[1]+k*(3.0-P1[0])),(3.0,49.5),(0.3,49.5)]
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
# raise the LiDAR roof into a tile slope from the new deck edge
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; mi=mw.inverted()
names=[m.name if m else None for m in me.materials]; ri=names.index('WS363_CCIS_roof_tile_ring'); si=names.index('Roof_tile_or_membrane')
moved=set(); nmv=0
for vt in me.vertices:
    p=mw@vt.co; u,v,z=uvz(p)
    if not (v>=42 and -1.5<=u<=8 and z>155.0 and v<=57): continue
    t=ZD-0.04-S*dpoly(u,v)
    if t>z+0.02:
        q=Vector((p.x,p.y,t)); vt.co=mi@q; moved.add(vt.index); nmv+=1
if 'ws368_mi_prev' not in me.attributes: me.attributes.new('ws368_mi_prev','INT','FACE')
pa=me.attributes['ws368_mi_prev']; nf=0
for f in me.polygons:
    pa.data[f.index].value=f.material_index
    if any(i in moved for i in f.vertices):
        c=mw@f.center; u,v,z=uvz(c)
        if f.material_index in (si,ri) and not inside(u,v): f.material_index=ri; nf+=1
me.update(); print('F368A roof verts raised',nmv,'faces -> tile ring',nf)
# new deck piece + coping (as ws365)
bvhb=bmesh.new(); bvhb.from_mesh(me); bvhb.transform(mw); bvh=BVHTree.FromBMesh(bvhb); bvhb.free()
def hitz(x,y):
    h=bvh.ray_cast(Vector((x,y,170)),Vector((0,0,-1)),40); return None if h[0] is None else h[0].z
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
