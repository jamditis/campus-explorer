# ws339 f339a (merge208 CHAIN): (1) Cole east block set-back planted in tight parallel rows of low dark-green plants + mulch edge strip
# with 11 small round shrubs and one black lamp post along the paver walk (ws335 RESEARCH, MSU drone 2020-10-30; species/heights UNVERIFIED);
# (2) 2020 addition east face: plinth ~1 m grey cast stone, south bay filled with stucco (3 windows, not 4), extra slim mullions,
# framed dark service door/louvre panel at grade (size/type UNVERIFIED).
import bpy, bmesh, math, random, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG='F339A'; OB=bpy.data.objects; random.seed(339)
bed=OB['WS330_Cole_north_bed_east_recess_UNVERIFIED']; coll=bed.users_collection[0]; MULCH=bed.data.materials[0]
def bvh_of(o):
    M=o.matrix_world; return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
BT=bvh_of(OB['Terrain_LiDAR_DTM_1m']); BB=bvh_of(bed)
def ray(t,x,y):
    h=t.ray_cast(Vector((x,y,250)),Vector((0,0,-1))); return h[0].z if h[0] else None
def gz(x,y):
    a=ray(BT,x,y); b=ray(BB,x,y); v=[z for z in (a,b) if z is not None]; return max(v) if v else None
def mat(name,col,rough=0.8,metal=0.0,noise=None):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if noise and not any(n.type=='TEX_NOISE' for n in nt.nodes):
        tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=noise[0]; nz.inputs['Detail'].default_value=3.0
        cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(*noise[1],1); cr.color_ramp.elements[1].color=(*noise[2],1)
        nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],b.inputs['Base Color'])
    return m
M_PLANT=mat('WS339_Court_low_plants_dark_green_UNVERIFIED',(0.04,0.10,0.04),0.85,0,(7.0,(0.025,0.07,0.03),(0.07,0.15,0.055)))
M_SHRUB=mat('WS339_Round_shrub_dark_green_UNVERIFIED',(0.05,0.11,0.045),0.85,0,(5.0,(0.03,0.08,0.035),(0.08,0.17,0.06)))
M_PLINTH=mat('WS339_Plinth_grey_cast_stone_UNVERIFIED',(0.50,0.49,0.46),0.85,0,(12.0,(0.42,0.41,0.38),(0.58,0.57,0.53)))
M_BRONZE=mat('WS339_Frame_dark_bronze_UNVERIFIED',(0.035,0.03,0.028),0.45,0.6)
M_LOUVRE=mat('WS339_Louvre_charcoal_UNVERIFIED',(0.06,0.06,0.065),0.55,0.3)
M_CONC=mat('WS339_Threshold_concrete_UNVERIFIED',(0.52,0.51,0.49),0.9)
M_BLACK=mat('WS339_Lamp_black_UNVERIFIED',(0.02,0.02,0.02),0.4,0.5)
M_OPAL=mat('WS339_Lamp_globe_opal_UNVERIFIED',(0.9,0.9,0.85),0.25,0)
M_STUCCO=bpy.data.materials['TW_Cole_stucco_cream_UNVERIFIED']
M_MULL=[m for m in bpy.data.materials if m.name.startswith('TZ_Cole_add_mullion')][0]
# UV fit of the recess bed (mulch texture scale)
import numpy as np
uvfit=None
if bed.data.uv_layers:
    me=bed.data; uvl=me.uv_layers.active.data; X=[];U=[]
    for p in me.polygons:
        for li in p.loop_indices:
            c=bed.matrix_world@me.vertices[me.loops[li].vertex_index].co; X.append((c.x,c.y,1.0)); U.append(tuple(uvl[li].uv))
    uvfit=np.linalg.lstsq(np.array(X),np.array(U),rcond=None)[0]
def mkobj(name,bm,mats,src,smooth=False):
    if name in OB: OB.remove(OB[name],do_unlink=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    ob=OB.new(name,me); coll.objects.link(ob); ob['source']=src; return ob
def ico(bm,c,rx,ry,rz,mi=0,rot=0.0):
    r=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1.0)
    vs=r['verts']; ca,sa=math.cos(rot),math.sin(rot)
    for v in vs:
        x,y,z=v.co.x*rx,v.co.y*ry,v.co.z*rz
        v.co=Vector((c[0]+x*ca-y*sa,c[1]+x*sa+y*ca,c[2]+z))
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index=mi
# ---------- (1a) court rows ----------
Q=Vector((-98.95,-87.4)); d=Vector((0.9733,-0.2303)); nr=Vector((0.2303,0.9733))
Wn=Vector((0.9733,-0.2303)); W0=Vector((-96.94,-79.7)); tt=Vector((0.2303,0.9733))
def inbed(p): return ray(BB,p.x,p.y) is not None
bm=bmesh.new(); n=0; rows=0
v=0.9
while v<17:
    row=0; u=0.2
    while u<12.5:
        p=Q+d*u+nr*v
        ok=p.x<-87.3 and inbed(p) and all(inbed(p+d*a+nr*b) for a,b in ((.7,0),(-.7,0),(0,.7),(0,-.7)))
        if ok:
            sd=(p-W0).dot(Wn)
            if p.y>-83.3 and sd<0.85: ok=False
            if p.y<=-83.3 and p.x<-97.6: ok=False
        if ok:
            q=p+d*random.uniform(-.04,.04)+nr*random.uniform(-.03,.03); z=gz(q.x,q.y)
            if z is not None:
                s=random.uniform(0.9,1.1); ico(bm,(q.x,q.y,z+0.08),0.30*s,0.30*s,0.32*s,0,random.uniform(0,6.28)); n+=1; row+=1
        u+=0.5
    if row: rows+=1
    v+=0.55
ob=mkobj('WS339_Cole_court_low_plants_rows_UNVERIFIED',bm,[M_PLANT],'ws339 f339a: tight parallel rows of low dark-green plants in the Cole east-block set-back (ws335 RESEARCH A; species/height UNVERIFIED)',True)
print(TAG,'court plants',n,'rows',rows,flush=True); assert n>150
# ---------- (1b) mulch edge strip along the paver walk ----------
pv=OB['WS3_Cole_plaza_paving_20261109']; Mp=pv.matrix_world
bins={}
for vv in pv.data.vertices:
    c=Mp@vv.co
    if -99.5<c.x<-85.5 and c.y<-61.5 and c.z>133.8:
        k=round(c.x); bins[k]=min(bins.get(k,0),c.y)
xs=sorted(bins); A=np.polyfit(xs,[bins[k] for k in xs],1); print(TAG,'walk S edge fit slope %.3f icpt %.2f'%(A[0],A[1]),'from',len(xs),'bins',flush=True)
def Sy(x): return A[0]*x+A[1]
X0,X1=-97.6,-86.2; N=12; OFF0,OFF1=0.35,1.95
def sm(x,off):
    y=Sy(x)-off; return Vector((x,y))
st=[X0+(X1-X0)*i/N for i in range(N+1)]
bm=bmesh.new(); top=[];bot=[]
for x in st:
    for off in (OFF0,OFF1):
        p=sm(x,off); z=ray(BT,p.x,p.y); assert z is not None,('no ground',p)
        top.append(bm.verts.new((p.x,p.y,z+0.06))); bot.append(bm.verts.new((p.x,p.y,z-0.15)))
# strip vertex index: station i -> top[2i] (off0), top[2i+1] (off1)
for i in range(N):
    a0,a1,b0,b1=top[2*i],top[2*i+1],top[2*i+2],top[2*i+3]
    bm.faces.new((a0,b0,b1,a1))                      # top (CCW from above if x increases and y decreases with off)
    bm.faces.new((bot[2*i],bot[2*i+2],top[2*i+2],top[2*i]))      # inner (walk-side) edge
    bm.faces.new((bot[2*i+3],bot[2*i+1],top[2*i+1],top[2*i+3]))  # outer edge
bm.faces.new((bot[0],top[0],top[1],bot[1])); bm.faces.new((bot[-2],bot[-1],top[-1],top[-2]))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
tops=[f for f in bm.faces if abs(f.normal.z)>0.5]
if sum(1 for f in tops if f.normal.z<0)>len(tops)/2: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
stripPoly=[(v.co.x,v.co.y) for v in (top[0],top[2*N],top[2*N+1],top[1])]
me=bpy.data.meshes.new('WS339_strip_tmp'); bm.to_mesh(me); bm.free()
if uvfit is not None:
    uvl=me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv=(c.x*uvfit[0,0]+c.y*uvfit[1,0]+uvfit[2,0],c.x*uvfit[0,1]+c.y*uvfit[1,1]+uvfit[2,1])
me.materials.append(MULCH); nm='WS339_Cole_walk_strip_mulch_UNVERIFIED'
if nm in OB: OB.remove(OB[nm],do_unlink=True)
so=OB.new(nm,me); coll.objects.link(so); so['source']='ws339 f339a: mulch edge strip between the Cole walk and the set-back (ws335 RESEARCH A; outline UNVERIFIED)'
# shrubs + lamp
bm=bmesh.new(); ns=0; LAMPX=-91.4
stations=[-97.2+0.97*i for i in range(12)]
for x in stations:
    if abs(x-LAMPX)<0.6: continue
    p=sm(x,1.15); z=ray(BT,p.x,p.y); s=random.uniform(0.9,1.1)
    ico(bm,(p.x,p.y,z+0.06+0.20),0.36*s,0.36*s,0.34*s,0,random.uniform(0,6.28)); ns+=1
mkobj('WS339_Cole_walk_strip_round_shrubs_UNVERIFIED',bm,[M_SHRUB],'ws339 f339a: 11 small round shrubs in the Cole walk edge strip (ws335 RESEARCH A shows ~10-12; species UNVERIFIED)',True)
print(TAG,'shrubs',ns,flush=True); assert ns==11
bm=bmesh.new(); p=sm(LAMPX,1.15); z=ray(BT,p.x,p.y)+0.06
def cyl(bm,r,z0,z1,mi,seg=10):
    g=bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=(z1-z0))
    for v in g['verts']: v.co=Vector((p.x+v.co.x,p.y+v.co.y,z0+(z1-z0)/2+v.co.z))
    for f in bm.faces:
        if all(v in g['verts'] for v in f.verts): f.material_index=mi
cyl(bm,0.16,z,z+0.45,0); cyl(bm,0.07,z+0.45,z+0.75,0); cyl(bm,0.045,z+0.75,z+3.3,0); cyl(bm,0.09,z+3.2,z+3.3,0)
ico(bm,(p.x,p.y,z+3.52),0.21,0.21,0.23,1); cyl(bm,0.10,z+3.75,z+3.82,0)
lp=mkobj('WS339_Cole_walk_strip_lamp_post_UNVERIFIED',bm,[M_BLACK,M_OPAL],'ws339 f339a: one black globe lamp post in the Cole walk strip (ws335 RESEARCH A; design UNVERIFIED)',True)
print(TAG,'lamp at',round(p.x,2),round(p.y,2),'z',round(z,2),flush=True)
# grass points under the strip
polys=[stripPoly]; bb=[(min(a for a,b in q),max(a for a,b in q),min(b for a,b in q),max(b for a,b in q)) for q in polys]
def inside(x,y,q):
    nq=len(q); c=False
    for i in range(nq):
        x1,y1=q[i]; x2,y2=q[(i+1)%nq]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
for gn in ['cx_grass_points','Lawn_grass_instanced (3g)']:
    g=OB.get(gn)
    if not g: continue
    me=g.data; mw=g.matrix_world; bm=bmesh.new(); bm.from_mesh(me)
    def hit(co):
        c=mw@co
        return any(b[0]<=c.x<=b[1] and b[2]<=c.y<=b[3] and inside(c.x,c.y,q) for b,q in zip(bb,polys))
    if len(bm.faces)==0:
        dv=[v for v in bm.verts if hit(v.co)]; bmesh.ops.delete(bm,geom=dv,context='VERTS'); k=len(dv)
    else:
        df=[f for f in bm.faces if hit(f.calc_center_median())]; bmesh.ops.delete(bm,geom=df,context='FACES_ONLY'); k=len(df)
    bm.to_mesh(me); bm.free(); me.update(); print(TAG,'grass',gn,'removed',k,flush=True)
# ---------- (2) addition east face ----------
def P(s,o,z): q=W0+tt*s+Wn*o; return (q.x,q.y,z)
def wbox(bm,s0,s1,o0,o1,z0,z1,mi=0):
    vs=[bm.verts.new(P(s,o,z)) for z in (z0,z1) for o in (o0,o1) for s in (s0,s1)]
    for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)):
        fc=bm.faces.new([vs[i] for i in f]); fc.material_index=mi
    return vs
def gws(s): 
    q=W0+tt*s+Wn*0.6; return gz(q.x,q.y)
S0,S1=-3.4,18.6; PA,PB=-2.8,-0.4  # panel s-range
# plinth runs
bm=bmesh.new(); prof=[(0.09,None),(0.09,'t'),(0.13,'t'),(0.13,'t6'),(0.0,'t6')]
def run(sa,sb):
    k=max(1,int(math.ceil((sb-sa)/0.9))); ss=[sa+(sb-sa)*i/k for i in range(k+1)]; cols=[]
    for s in ss:
        g=gws(s); zt=min(g+1.0,134.93); zb=g-0.5
        cols.append([P(s,0.09,zb),P(s,0.09,zt),P(s,0.13,zt),P(s,0.13,zt+0.06),P(s,0.0,zt+0.06)])
    exp=[Wn.to_3d(),Vector((0,0,-1)),Wn.to_3d(),Vector((0,0,1))]
    for i in range(len(cols)-1):
        for j in range(4):
            fc=bm.faces.new([bm.verts.new(cols[i][j]),bm.verts.new(cols[i][j+1]),bm.verts.new(cols[i+1][j+1]),bm.verts.new(cols[i+1][j])])
            if fc.normal.dot(exp[j])<0: fc.normal_flip()
    # end caps
    for c,sgn in ((cols[0],-1),(cols[-1],1)):
        fc=bm.faces.new([bm.verts.new(P(sa if sgn<0 else sb,o,z)) for o,z in ((0.09,c[0][2]),(0.09,c[1][2]),(0.13,c[1][2]),(0.13,c[3][2]),(0.0,c[3][2]),(0.0,c[0][2]))]) if False else None
run(S0,PA-0.0); run(PB,S1)
bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5)
mkobj('WS339_Cole_addition_E_plinth_UNVERIFIED',bm,[M_PLINTH],'ws339 f339a: ~1 m grey cast-stone plinth on the 2020 addition east face (ws335 RESEARCH A; height/colour UNVERIFIED)')
print(TAG,'plinth built',flush=True)
# bay-1 stucco infill (south bay) -> 3 windows
bm=bmesh.new(); wbox(bm,-1.62,1.62,0.0,0.085,134.88,142.40,0)
mkobj('WS339_Cole_addition_E_bay1_stucco_infill_UNVERIFIED',bm,[M_STUCCO],'ws339 f339a: south window bay filled with stucco so the east face has 3 tall windows (ws335 RESEARCH A; which bay UNVERIFIED)')
# extra slim horizontal mullions on the 3 remaining bays (grid 3 wide x ~4 high)
bm=bmesh.new(); ybs=[-76.1,-72.5,-68.9]
for yb in ybs:
    sc=(yb+79.7)/0.9733
    for z in (136.85,140.85): wbox(bm,sc-1.49,sc+1.49,-0.20,-0.12,z-0.035,z+0.035,0)
mkobj('WS339_Cole_addition_E_extra_mullions_UNVERIFIED',bm,[M_MULL],'ws339 f339a: extra slim horizontal mullions on the 3 east-face windows (grid count UNVERIFIED)')
# service panel
g0=gws(PA); g1=gws(PB); z0=max(g0,g1); zt=z0+2.1; print(TAG,'panel ground',round(g0,2),round(g1,2),'z0',round(z0,2),flush=True)
bm=bmesh.new(); fw=0.10; o0,o1=0.0,0.15
wbox(bm,PA-0.45,PB+0.45,0.0,0.45,min(g0,g1)-0.4,z0,2)   # concrete threshold landing
wbox(bm,PA,PB,o0,o1,zt-fw,zt,0); wbox(bm,PA,PB,o0,o1,z0,z0+fw,0)           # head, sill
wbox(bm,PA,PA+fw,o0,o1,z0,zt,0); wbox(bm,PB-fw,PB,o0,o1,z0,zt,0)             # jambs
wbox(bm,(PA+PB)/2-0.04,(PA+PB)/2+0.04,o0,o1+0.01,z0+fw,zt-fw,0)             # centre meeting stile (door pair)
wbox(bm,PA+fw,PB-fw,0.02,0.05,z0+fw,zt-fw,1)                                 # recessed charcoal backing
n_sl=int((zt-z0-2*fw)/0.14)
for i in range(n_sl):
    z=z0+fw+0.07+i*0.14
    wbox(bm,PA+fw,(PA+PB)/2-0.04,0.05,0.12,z-0.03,z+0.03,1); wbox(bm,(PA+PB)/2+0.04,PB-fw,0.05,0.12,z-0.03,z+0.03,1)
mkobj('WS339_Cole_addition_E_service_panel_UNVERIFIED',bm,[M_BRONZE,M_LOUVRE,M_CONC],'ws339 f339a: framed dark service door/louvre panel ~2.4 x 2.1 m at grade (ws335 RESEARCH A, F; size/type UNVERIFIED)')
print(TAG,'panel slats',n_sl,flush=True)
