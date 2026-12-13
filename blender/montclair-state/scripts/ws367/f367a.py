# ws367 f367a: CCIS brick block top (photo 11 flat grey-coped top). Straight east edge at u = 0 (bisect), the LiDAR roof over the
# block footprint (west facade chain, u <= 0, v 9.6..22.5) levelled to 154.62 (wall top 154.67), split from the surrounding roof
# with vertical closure faces (stucco on the east/north step up to the taller CCIS roof, coping elsewhere), and a coping band
# (0.40 wide, top 154.85) along the west/south wall top. Grey faces east of u = 0 -> tile ring. Old material index in ws367_mi_prev.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
ZT=154.62; ZC=154.85; ZF=154.45
ro=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; me=ro.data; mw=ro.matrix_world; mi=mw.inverted()
bmat=[m for m in bpy.data.materials if m.name.startswith('WS325_CCIS_W_facade_tan_brick')][0]
if bmat.name not in [m.name for m in me.materials if m]: me.materials.append(bmat)
nm=[m.name if m else '' for m in me.materials]
GI=nm.index('WS326_flat_roof_grey_membrane'); CI=nm.index('WS326_coping_light_grey_PH11'); TI=nm.index('WS363_CCIS_roof_tile_ring'); SI=nm.index('Wall_stucco_mission'); BI=nm.index(bmat.name)
ROOFM={0,GI,CI,TI}
POLY=[(0.0,9.63),(-1.2,9.63),(-1.2,12.02),(-3.23,12.02),(-3.21,19.0),(-7.82,22.01),(-7.82,22.5),(0.0,22.5)]
def inpoly(u,v,P=POLY):
    c=False; n=len(P)
    for i in range(n):
        (u1,v1),(u2,v2)=P[i],P[(i+1)%n]
        if (v1>v)!=(v2>v) and u<(u2-u1)*(v-v1)/(v2-v1)+u1: c=not c
    return c
def near(u,v,P=POLY,m=0.3):
    if inpoly(u,v): return True
    for du,dv in ((m,0),(-m,0),(0,m),(0,-m)):
        if inpoly(u+du,v+dv): return True
    return False
bm=bmesh.new(); bm.from_mesh(me)
lay=bm.faces.layers.int.new('ws367_mi_prev')
for f in bm.faces: f[lay]=f.material_index
def fv(f): return [uvz(mw@v.co) for v in f.verts]
# 1 straight east edge: bisect faces crossing u = 0 at v 8.8..22.6
cand=[f for f in bm.faces if min(p[0] for p in fv(f))<0<max(p[0] for p in fv(f)) and 8.8<=sum(p[1] for p in fv(f))/len(f.verts)<=22.6 and max(p[2] for p in fv(f))>153.5]
geom=list({e for f in cand for e in f.edges})+list({v for f in cand for v in f.verts})+cand
r=bmesh.ops.bisect_plane(bm,geom=geom,dist=0.01,plane_co=mi@O,plane_no=(mi.to_3x3()@U).normalized())
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
print('F367A bisect u=0: faces %d cut verts %d'%(len(cand),len([g for g in r['geom_cut'] if isinstance(g,bmesh.types.BMVert)])))
# 2 classify
ins=set(); ne=0
for f in bm.faces:
    u,v,z=uvz(mw@f.calc_center_median())
    if f.material_index in ROOFM and z>153.5 and near(u,v) and u<0 and v<22.5:
        ins.add(f)
    elif f.material_index in (GI,CI) and u>=0 and 8.8<=v<=22.6:
        f.material_index=TI; ne+=1
print('F367A inside faces %d, grey/coping east of u=0 -> tile %d'%(len(ins),ne))
# 3 split the inside region from the rest, remember outside z per xy
bed=[e for e in bm.edges if len(e.link_faces)==2 and ((e.link_faces[0] in ins)!=(e.link_faces[1] in ins))]
oz={}
for e in bed:
    for v in e.verts: oz[(round(v.co.x,3),round(v.co.y,3))]=v.co.z
bmesh.ops.split_edges(bm,edges=bed)
k=lambda v:(round(v.co.x,3),round(v.co.y,3))
iv={v for f in ins for v in f.verts}
for v in iv:
    w=mw@v.co; w.z=ZT; v.co=mi@w
for f in ins: f.material_index=GI
nb=[0,0]
for f in ins:
    for e in f.edges:
        others=[g for g in e.link_faces if g is not f]
        if others: continue
        a,b=e.verts
        if k(a) not in oz or k(b) not in oz: continue
        za,zb=oz[k(a)],oz[k(b)]
        wa,wb=mw@a.co,mw@b.co
        if abs(za-ZT)<0.02 and abs(zb-ZT)<0.02: continue
        ua,va,_=uvz(wa); ub,vb,_=uvz(wb)
        stepE=(abs(ua)<0.05 and abs(ub)<0.05) or (abs(va-22.5)<0.05 and abs(vb-22.5)<0.05)
        q=[bm.verts.new(mi@Vector((wa.x,wa.y,ZT))),bm.verts.new(mi@Vector((wb.x,wb.y,ZT))),bm.verts.new(mi@Vector((wb.x,wb.y,zb))),bm.verts.new(mi@Vector((wa.x,wa.y,za)))]
        nf=bm.faces.new(q); nf.material_index=SI if stepE else CI; nf[lay]=-1; nb[0 if stepE else 1]+=1
print('F367A levelled verts %d to %.2f; closure faces stucco %d coping %d'%(len(iv),ZT,nb[0],nb[1]))
# 4 coping band along the wall top (south + west chain), inward = +u side
CH=[(0.04,9.08),(0.04,9.63),(-1.2,9.63),(-1.2,12.02),(-3.23,12.02),(-3.21,19.0),(-4.36,19.75),(-5.51,20.51),(-6.67,21.26),(-7.82,22.01)]
WZ=[154.67]*8+[153.92,153.92]
def quad(ps,m):
    f=bm.faces.new([bm.verts.new(mi@p) for p in ps]); f.material_index=m; f[lay]=-2
nc=0
for i in range(len(CH)-1):
    (u1,v1),(u2,v2)=CH[i],CH[i+1]
    du,dv=u2-u1,v2-v1; L=(du*du+dv*dv)**0.5
    if L<0.05: continue
    tu,tv=du/L,dv/L; nu,nv=-tv,tu
    if nu<0 or (abs(nu)<1e-6 and nv<0): nu,nv=-nu,-nv
    if i==0: continue  # short end piece at u 0, v 9.08..9.63 (inside the link wall)
    if i==1: nu,nv=(0.0,1.0)
    e=0.40
    a=(u1-tu*e,v1-tv*e); b=(u2+tu*e,v2+tv*e)
    o1=(a[0]-nu*0.05,a[1]-nv*0.05); o2=(b[0]-nu*0.05,b[1]-nv*0.05); i1=(a[0]+nu*0.40,a[1]+nv*0.40); i2=(b[0]+nu*0.40,b[1]+nv*0.40)
    quad([W(*o1,ZC),W(*o2,ZC),W(*i2,ZC),W(*i1,ZC)],CI)
    quad([W(*o1,ZF),W(*o2,ZF),W(*o2,ZC),W(*o1,ZC)],CI)
    quad([W(*i2,ZT),W(*i1,ZT),W(*i1,ZC),W(*i2,ZC)],CI)
    z1,z2=WZ[i],WZ[i+1]
    if min(z1,z2)<ZF-0.02:
        quad([W(*o1,min(z1,ZF)-0.03),W(*o2,min(z2,ZF)-0.03),W(*o2,ZF),W(*o1,ZF)],BI)
    nc+=1
print('F367A coping segments %d'%nc)
bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f[lay]<0])
bm.to_mesh(me); bm.free(); me.update(); print('F367A faces now %d'%len(me.polygons))
