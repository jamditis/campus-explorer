# ws367 f367b (= f367a + overhang drop, wall-line clip, straight step tops, mitred coping): CCIS brick block top (photo 11 flat grey-coped top). Straight east edge at u = 0 (bisect), the LiDAR roof over the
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
# 1b photo 11: plain parapet, no eave on the block's west/south walls: drop roof/eave faces just outside the wall chain
def dseg(u,v,a,b):
    (u1,v1),(u2,v2)=a,b; du,dv=u2-u1,v2-v1; L2=du*du+dv*dv; t=max(0,min(1,((u-u1)*du+(v-v1)*dv)/L2)); pu,pv=u1+t*du,v1+t*dv
    return ((u-pu)**2+(v-pv)**2)**0.5,(pu,pv)
WCH=[(0.04,9.63),(-1.2,9.63),(-1.2,12.02),(-3.23,12.02),(-3.21,19.0),(-4.36,19.75),(-5.51,20.51),(-6.67,21.26),(-7.82,22.01)]
def dch(u,v): return min(dseg(u,v,WCH[i],WCH[i+1]) for i in range(len(WCH)-1))
dl=[]
for f in bm.faces:
    u,v,z=uvz(mw@f.calc_center_median())
    if f.material_index in ROOFM|{1,2} and z>153.5 and u<0 and 9.0<v<21.9 and not inpoly(u,v) and dch(u,v)[0]<1.6: dl.append(f)
bmesh.ops.delete(bm,geom=dl,context='FACES'); print('F367A overhang faces outside the wall chain deleted %d'%len(dl))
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
ncl=0
for v in iv:
    w=mw@v.co; u,vv,_=uvz(w)
    if not inpoly(u,vv) and u<-0.02 and vv<22.48:
        d,(pu,pv)=dch(u,vv); w=W(pu,pv,0); ncl+=1
    w.z=ZT; v.co=mi@w
print('F367A inside verts clipped to the wall line %d'%ncl)
# straight step tops: outside verts on u=0 (v 9.6..22.5) and on v=22.5 (u -8..0) get a least-squares line
def fit(P):
    n=len(P); mx=sum(p[0] for p in P)/n; my=sum(p[1] for p in P)/n; sxx=sum((p[0]-mx)**2 for p in P) or 1
    b=sum((p[0]-mx)*(p[1]-my) for p in P)/sxx; return lambda x:my+b*(x-mx)
ov=[v for v in bm.verts if v not in iv and k(v) in oz]
LE=[(v,uvz(mw@v.co)) for v in ov]
E=[(v,c) for v,c in LE if abs(c[0])<0.03 and 9.6<=c[1]<=22.52]; N=[(v,c) for v,c in LE if abs(c[1]-22.5)<0.03 and -8.5<=c[0]<=0.03]
fe=fit([(c[1],c[2]) for v,c in E]); fn=fit([(c[0],c[2]) for v,c in N])
zc=(fe(22.5)+fn(0.0))/2
for v,c in E+N:
    z=fe(c[1]) if (v,c) in E else fn(c[0])
    if abs(c[0])<0.03 and abs(c[1]-22.5)<0.03: z=zc
    w=mw@v.co; w.z=z; v.co=mi@w; oz[k(v)]=z
print('F367A straight step tops: east %d verts %.2f..%.2f, north %d verts %.2f..%.2f'%(len(E),fe(9.6),fe(22.5),len(N),fn(-8),fn(0)))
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
        if not stepE: nb[1]+=1; [bm.verts.remove(x) for x in q]; continue
        nf=bm.faces.new(q); nf.material_index=SI; nf[lay]=-1; nb[0]+=1
print('F367A levelled verts %d to %.2f; closure faces stucco %d (skipped on the wall edges %d)'%(len(iv),ZT,nb[0],nb[1]))
# 4 coping band along the wall top (south + west chain), one mitred strip, inward = +u/+v side
CH=WCH; WZ=[154.67]*7+[153.92,153.92]
def nrm(a,b):
    du,dv=b[0]-a[0],b[1]-a[1]; L=(du*du+dv*dv)**0.5; nu,nv=-dv/L,du/L
    if nu<-1e-6 or (abs(nu)<1e-6 and nv<0): nu,nv=-nu,-nv
    return nu,nv,du/L,dv/L
segs=[nrm(CH[i],CH[i+1]) for i in range(len(CH)-1)]
def off(i,d):
    if i==0: nu,nv,tu,tv=segs[0]; p=(CH[0][0]+tu*0.05,CH[0][1]+tv*0.05)
    elif i==len(CH)-1: nu,nv,tu,tv=segs[-1]; p=(CH[-1][0]+tu*0.15,CH[-1][1]+tv*0.15)
    else:
        a,b=segs[i-1],segs[i]; mu,mv=a[0]+b[0],a[1]+b[1]; L=(mu*mu+mv*mv)**0.5; mu,mv=mu/L,mv/L; c=mu*b[0]+mv*b[1]; return (CH[i][0]+mu*d/c,CH[i][1]+mv*d/c)
    return (p[0]+nu*d,p[1]+nv*d)
OUTP=[off(i,-0.12) for i in range(len(CH))]; INP=[off(i,0.40) for i in range(len(CH))]
def mk(p,z): return bm.verts.new(mi@W(p[0],p[1],z))
ot=[mk(p,ZC) for p in OUTP]; it=[mk(p,ZC) for p in INP]; ob_=[mk(p,ZF) for p in OUTP]; ib=[mk(p,ZT-0.01) for p in INP]
obr=[mk(p,min(WZ[i],ZF)-0.05) for i,p in enumerate(OUTP)]
nc=0
for i in range(len(CH)-1):
    for q,m in (([ot[i],ot[i+1],it[i+1],it[i]],CI),([ob_[i],ob_[i+1],ot[i+1],ot[i]],CI),([ib[i+1],ib[i],it[i],it[i+1]],CI)):
        f=bm.faces.new(q); f.material_index=m; f[lay]=-2
    if min(WZ[i],WZ[i+1])<ZF-0.02:
        f=bm.faces.new([obr[i],obr[i+1],ob_[i+1],ob_[i]]); f.material_index=BI; f[lay]=-2
    nc+=1
for q in ([ob_[0],ot[0],it[0],ib[0]],[ob_[-1],ib[-1],it[-1],ot[-1]]):
    f=bm.faces.new(q); f.material_index=CI; f[lay]=-2
print('F367A coping segments %d'%nc)
bmesh.ops.recalc_face_normals(bm,faces=[f for f in bm.faces if f[lay]<0])
bm.to_mesh(me); bm.free(); me.update(); print('F367A faces now %d'%len(me.polygons))
