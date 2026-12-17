# ws400 resume geo400x (python + shapely, no Blender): ws400b clean hipped roof kept (matches the 2020 ortho: broad tile hip
# around a flat top), plus the outer eave lip that carries the red tile band seen from the walks.
# Why: in ws399e the roof's eave continued past the hip edge as an outer lip sloping DOWN and outward (west: from v 11.28
# z 144.30 to v 12.18 z 143.69), with the barrel tile course at its lip and the dark soffit/fascia below (z 143.19-143.37).
# That down-turned tiled lip is what the west walk and the east entrance photo see as the red band; ws400a/b cut the roof
# at the hip edge (v 11.78, z 144.10) behind a vertical fascia, so from eye level only the fascia edge showed.
# ws400x: lip from the hip edge (z 144.10) outward LP m and down DL m, barrel course along the lip edge, dark fascia below
# the lip edge down to ZS, soffit from the lip edge back to the walls. Lip width/drop UNVERIFIED (from the ws399e mesh).
import json, numpy as np, os
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
S='/workspace/nj-scenes/montclair-state/scripts/ws400/'
F=json.load(open('/workspace/ws400tmp/fp400.json'))
U=np.array(F['U']); Vv=np.array([-U[1],U[0]]); O=np.array(F['O'])
def W(u,v): p=O+u*U+v*Vv; return float(p[0]),float(p[1])
G=json.load(open(S+'mh400a_geom.json'))
ZE=G['params']['ZE']; RECTS=[tuple(r) for r in G['params']['RECTS']]
LP=float(os.environ.get('LP','0.75')); DL=float(os.environ.get('DL','0.50')); ZS=float(os.environ.get('ZS','143.25'))
ZL=ZE-DL
hipU=unary_union([Polygon([(r[0],r[2]),(r[1],r[2]),(r[1],r[3]),(r[0],r[3])]) for r in RECTS])
lipU=hipU.buffer(LP,join_style='mitre',mitre_limit=5.0)
assert lipU.geom_type=='Polygon'
ext=list(hipU.exterior.coords);  ext=ext if hipU.exterior.is_ccw else ext[::-1]
PAV=tuple(float(x) for x in os.environ.get('PAV','-5.16,0.74').split(','))   # west entrance pavilion u range (pavilion body)
def off_pt(p,prev,nxt):
    # mitre offset of vertex p outward by LP (outline ccw -> outward is right normal)
    d1=np.array(p)-np.array(prev); d1/=np.linalg.norm(d1); d2=np.array(nxt)-np.array(p); d2/=np.linalg.norm(d2)
    n1=np.array([d1[1],-d1[0]]); n2=np.array([d2[1],-d2[0]])
    m=n1+n2; m/=np.linalg.norm(m); c=np.dot(m,n1)
    return tuple(np.array(p)+m*LP/c)
H=ext[:-1]; n=len(H)
OFF=[off_pt(H[i],H[i-1],H[(i+1)%n]) for i in range(n)]
lipU=hipU.buffer(LP,join_style='mitre',mitre_limit=5.0)
rv=[tuple(v) for v in G['roof']['v']]; rf=[(list(f),mi) for f,mi in G['roof']['f']]
def addface(pts,store_v,store_f,up=None):
    k0=len(store_v)
    for u,v,z in pts: store_v.append((*W(u,v),float(z)))
    ids=list(range(k0,k0+len(pts)))
    if up is not None:
        p=np.array([store_v[i] for i in ids]); nn=np.zeros(3)
        for a,b in zip(p,np.roll(p,-1,axis=0)): nn+=np.cross(a,b)
        if (nn[2]<0)==up: ids=ids[::-1]
    store_f.append((ids,0))
lip_runs=[]   # (hip start, hip end, outer start, outer end) of each lip piece, for tiles
for i in range(n):
    a=np.array(H[i]); b=np.array(H[(i+1)%n]); oa=np.array(OFF[i]); ob=np.array(OFF[(i+1)%n])
    west = abs(a[1]-11.78)<1e-6 and abs(b[1]-11.78)<1e-6
    segs=[]
    if west and PAV[0]>min(a[0],b[0]) and PAV[1]<max(a[0],b[0]):
        L=np.linalg.norm(b-a); d=(b-a)/L
        ulo,uhi=min(a[0],b[0]),max(a[0],b[0])
        cuts=[(ulo,PAV[0]),(PAV[1],uhi)]
        for c0,c1 in cuts:
            p0=a+d*((c0-a[0])/d[0]); p1=a+d*((c1-a[0])/d[0])
            tt=lambda uu:(uu-a[0])/(b[0]-a[0])
            q0=oa+(ob-oa)*tt(c0); q1=oa+(ob-oa)*tt(c1)
            segs.append((p0,p1,q0,q1, c0>ulo+1e-6, c1<uhi-1e-6))
    else:
        segs.append((a,b,oa,ob,False,False))
    for (ha,hb,la,lb,cap_a,cap_b) in segs:
        addface([(ha[0],ha[1],ZE),(hb[0],hb[1],ZE),(lb[0],lb[1],ZL),(la[0],la[1],ZL)],rv,rf,up=True)
        # end caps where the lip stops at the pavilion sides (tile-coloured end face)
        if cap_a: addface([(ha[0],ha[1],ZE),(la[0],la[1],ZL),(la[0],la[1],ZL-0.08),(ha[0],ha[1],ZE-0.08)],rv,rf)
        if cap_b: addface([(hb[0],hb[1],ZE),(lb[0],lb[1],ZL),(lb[0],lb[1],ZL-0.08),(hb[0],hb[1],ZE-0.08)],rv,rf)
        lip_runs.append((ha,hb,la,lb))
roof_out={'v':rv,'f':rf}
print('GEO400X lip pieces',len(lip_runs),'roof faces',len(rf))
# fascia + soffit: vertical dark band at the lip edge from ZL down to ZS, soffit from lip edge back toward the wall
fv=[];ff=[]
def FV(u,v,z): fv.append((*W(u,v),float(z))); return len(fv)-1
for ha,hb,a,b in lip_runs:
    ff.append(([FV(a[0],a[1],ZS),FV(b[0],b[1],ZS),FV(b[0],b[1],ZL-0.02),FV(a[0],a[1],ZL-0.02)],0))
# soffit: lip outline at ZS, with hip outline hole? simpler: ring between lip outline and an inner line under the walls.
inner=hipU.buffer(-0.6,join_style='mitre',mitre_limit=5.0)
pavbox=Polygon([(PAV[0],11.70),(PAV[1],11.70),(PAV[1],11.78+LP+1),(PAV[0],11.78+LP+1)])
ring=lipU.difference(inner).difference(pavbox)
from shapely.geometry.polygon import orient
for p in getattr(ring,'geoms',[ring]):
    p=orient(p,1.0)
    vs=[FV(u,v,ZS) for u,v in list(p.exterior.coords)[:-1]]
    hs=[]
    for h in p.interiors:
        hs.append([FV(u,v,ZS) for u,v in list(h.coords)[:-1]])
    # triangulate with shapely
    from shapely import constrained_delaunay_triangles
    tris=constrained_delaunay_triangles(p)
    # map triangle vertices to indices by coordinate
    allpts={}
    for i,(x,y,z) in enumerate(fv): allpts[(round(x,4),round(y,4))]=i
    for t in getattr(tris,'geoms',[tris]):
        c=list(t.exterior.coords)[:-1]; ids=[]
        for u,v in c:
            x,y=W(u,v); ids.append(allpts[(round(x,4),round(y,4))])
        ff.append((ids,0))
for i in range(12,len(ff)):
    p=np.array([fv[j] for j in ff[i][0]]); nn=np.zeros(3)
    for a,b in zip(p,np.roll(p,-1,axis=0)): nn+=np.cross(a,b)
    if nn[2]>0: ff[i]=(ff[i][0][::-1],0)
fas={'v':fv,'f':ff}
# barrel tiles: ws400a eave tiles on the hip slope + a row of barrel ends/tiles along the lip top near its edge
bv=[tuple(v) for v in G['barrel']['v']]; bf=[(list(f),mi) for f,mi in G['barrel']['f']]
def boxq(cu,cv,du,dv,nu,nv,L,Wd,H,z0,slope):
    idx=[]
    for s in (-Wd/2,Wd/2):
        for t in (0.0,L):
            u=cu+du*s+nu*t; v=cv+dv*s+nv*t; z=z0+slope*t
            idx.append((u,v,z))
    base=[(u,v,z+0.005) for u,v,z in idx]; top=[(u,v,z+H) for u,v,z in idx]
    k0=len(bv)
    for u,v,z in base+top: bv.append((*W(u,v),float(z)))
    for q in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]: bf.append(([k0+x for x in q],0))
nt=0; slope=-DL/LP
for ha,hb,a,b in lip_runs:
    a=np.array(a);b=np.array(b); d=b-a; L=np.linalg.norm(d)
    if L<0.5: continue
    d/=L; nrm=np.array([-d[1],d[0]])   # inward
    for s in np.arange(0.2,L-0.15,0.28):
        p=a+d*s
        # tile runs from the lip edge inward 0.6 m along the lip slope; skip if it would leave the lip (inside corners)
        if not lipU.buffer(-0.01).contains(LineString([p+nrm*0.02,p+nrm*min(0.6,LP-0.05)])): continue
        boxq(p[0],p[1],d[0],d[1],nrm[0],nrm[1],min(0.6,LP-0.05),0.17,0.07,ZL,slope); nt+=1
# ws400a slope tiles in front of the pavilion (v > 11.78, pavilion u range) -> removed so no tile line crosses the pavilion face
nb0=len(G['barrel']['v']); keep=[]; remap={}
def uvw(p):
    q=np.array(p[:2])-O; return q@U,q@Vv
drop=set()
for fi,(f,mi) in enumerate(bf[:len(G['barrel']['f'])]):
    c=np.mean([uvw(bv[i]) for i in f],axis=0)
    if c[1]>11.78 and PAV[0]-0.05<c[0]<PAV[1]+0.05: drop.add(fi)
bf=[fm for fi,fm in enumerate(bf) if fi not in drop]
print('GEO400X slope tile faces dropped at pavilion',len(drop))
barrel={'v':bv,'f':bf}
print('GEO400X lip tiles',nt)
out={'roof':roof_out,'fascia':fas,'barrel':barrel,'caps':G['caps'],'skirt':G['skirt'],
     'params':dict(G['params'],LP=LP,DL=DL,ZS=ZS,ZL=ZL)}
json.dump(out,open(S+'mh400x_geom.json','w'))
from PIL import Image,ImageDraw
X0,Y1,KK=-50,-8,16; im=Image.open('/workspace/ws400tmp/ortho_mh_raw.jpg').resize((50*KK,70*KK)); dr=ImageDraw.Draw(im)
Pw=lambda x,y:((x-X0)*KK,(Y1-y)*KK)
dr.line([Pw(*W(u,v)) for u,v in ext],fill=(255,255,0),width=2)
for ha,hb,la,lb in lip_runs: dr.line([Pw(*W(*la)),Pw(*W(*lb))],fill=(255,0,255),width=2)
im.save('/workspace/ws400r/geo400x_plan.jpg')
