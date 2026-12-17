# ws400 geo400a (python + shapely, no Blender): Morehead Hall roof as a clean cross-hipped roof with a flat top.
# Direction: Joe Dec 14 4:21 PM ET top rule (coordinator log PARENT_NOTES.md on Void's box, not in the repo): replace ragged scan
# shapes with clean believable forms. Evidence: 2020 NJOGIS ortho (data/ortho2020.png) shows a broad tile hip roof around a dark
# flat strip, two hipped projections on the east side, a flat lower wing between them and a flat white block at the north end;
# LiDAR (data/pts_crop.npz, class 6): west eave ~144.3, flat top ~147.3 over v -3..+4.5, slope ~0.48 m/m (26 deg).
# The prep note's "narrow single-tile pent" came from eye-level photos, where this slope is hidden; from above it is a wide hip.
# Outlines: straight lines on the wall axes (walls of 'Morehead Hall walls'); overhang, eave height and caps UNVERIFIED.
# Out: scripts/ws400/mh400a_geom.json (world-coord meshes for f400a.py).
import json, numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
S='/workspace/nj-scenes/montclair-state/scripts/ws400/'
F=json.load(open('/workspace/ws400tmp/fp400.json'))
U=np.array(F['U']); Vv=np.array([-U[1],U[0]]); O=np.array(F['O'])
def W(u,v): p=O+u*U+v*Vv; return float(p[0]),float(p[1])
ZE,K,ZT,OV=144.10,0.48,147.40,0.50
ZF=144.02           # flat lower wing + north block roofs (inside their walls, which stand 0.28 m proud as a parapet)
ZS=143.60           # soffit / fascia bottom (ws400b: 0.5 m dark band, photo morehead_hall_commons.jpg)
RECTS=[(-28.25,23.86,-9.60,11.28),(-20.51,-14.09,-12.69,0.0),(7.92,14.41,-11.81,0.0)]
RECTS=[(a-OV,b+OV,c-OV,d+OV) for a,b,c,d in RECTS]
def planes(r):
    u0,u1,v0,v1=r   # z = a*u + b*v + c
    return [(K,0,ZE-K*u0),(-K,0,ZE+K*u1),(0,K,ZE-K*v0),(0,-K,ZE+K*v1),(0,0,ZT)]
BIG=200
def half(a,b,c):    # {a u + b v + c <= 0}
    if abs(a)<1e-12 and abs(b)<1e-12: return box(-BIG,-BIG,BIG,BIG) if c<=0 else Polygon()
    n=np.array([a,b]); L=np.linalg.norm(n); n/=L; d=-c/L   # n.p <= d
    t=np.array([-n[1],n[0]]); p0=n*d
    pts=[p0+t*BIG, p0-t*BIG, p0-t*BIG-n*BIG, p0+t*BIG-n*BIG]
    return Polygon([tuple(p) for p in pts])
def zat(pl,u,v): return pl[0]*u+pl[1]*v+pl[2]
regions=[]
for i,r in enumerate(RECTS):
    P=planes(r); R=box(r[0],r[2],r[1],r[3])
    for m,pm in enumerate(P):
        g=R
        for n,pn in enumerate(P):
            if n!=m: g=g.intersection(half(pm[0]-pn[0],pm[1]-pn[1],pm[2]-pn[2]+(1e-6 if n<m else 0)))
        for j,rj in enumerate(RECTS):
            if j==i or g.is_empty: continue
            Pj=planes(rj); low=box(rj[0],rj[2],rj[1],rj[3])   # where this face is below rect j's roof
            for pn in Pj: low=low.intersection(half(pm[0]-pn[0],pm[1]-pn[1],pm[2]-pn[2]+(0 if j>i else -1e-6)))
            g=g.difference(low)
        gs=getattr(g,'geoms',[g])
        for p in gs:
            if p.geom_type=='Polygon' and p.area>0.005: regions.append((p.simplify(0.003),pm,i,m))
hipU=unary_union([box(r[0],r[2],r[1],r[3]) for r in RECTS])
print('GEO400A regions',len(regions),'hip union area %.1f'%hipU.area)
verts=[];faces=[]
def V3(u,v,z): verts.append((*W(u,v),float(z))); return len(verts)-1
for p,pm,i,m in regions:
    c=list(p.exterior.coords)[:-1]
    if not p.exterior.is_ccw: c=c[::-1]
    faces.append(([V3(u,v,zat(pm,u,v)) for u,v in c],0))
# flat roofs: lower east wing and north block, at wall lines, minus the hip roof
flat=unary_union([box(-14.08,-15.35,7.92,-9.60),box(23.86,-8.02,29.70,4.65)]).difference(hipU.buffer(-0.02))
for p in getattr(flat,'geoms',[flat]):
    if p.area<0.05: continue
    c=list(p.exterior.coords)[:-1]
    if not p.exterior.is_ccw: c=c[::-1]
    faces.append(([V3(u,v,ZF) for u,v in c],0))
roof={'v':verts,'f':faces}
# fascia + soffit along the hip roof eave (skip eave runs that lie over the flat wing/north block)
fv=[];ff=[]
def FV(u,v,z): fv.append((*W(u,v),float(z))); return len(fv)-1
ext=list(hipU.exterior.coords)
if not hipU.exterior.is_ccw: ext=ext[::-1]
nseg=0
for a,b in zip(ext[:-1],ext[1:]):
    s=LineString([a,b])
    ff.append(([FV(a[0],a[1],ZS),FV(b[0],b[1],ZS),FV(b[0],b[1],ZE),FV(a[0],a[1],ZE)],0)); nseg+=1
c=ext[:-1]; ff.append(([FV(u,v,ZS) for u,v in c[::-1]],0))   # soffit faces down
fas={'v':fv,'f':ff}
print('GEO400A fascia segs',nseg)
# eave barrel tiles: small boxes on the slope along every eave run, 0.28 m pitch
bv=[];bf=[]
def boxq(cu,cv,du,dv,nu,nv,L,Wd,H):
    # centre at eave (cu,cv), run dir (du,dv), inward normal (nu,nv); tile from eave inward L, width Wd, height H above slope
    idx=[]
    for s in (-Wd/2,Wd/2):
        for t in (-0.06,L):
            u=cu+du*s+nu*t; v=cv+dv*s+nv*t; z=ZE+K*max(t,0)+(0 if t>=0 else 0)
            idx.append((u,v,z))
    base=[(u,v,z+0.005) for u,v,z in idx]; top=[(u,v,z+H) for u,v,z in idx]
    k0=len(bv)
    for u,v,z in base+top: bv.append((*W(u,v),float(z)))
    # order: 0 (-w,-t) 1 (-w,L) 2 (+w,-t) 3 (+w,L); top +4
    for q in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]: bf.append(([k0+x for x in q],0))
nt=0
for a,b in zip(ext[:-1],ext[1:]):
    a=np.array(a);b=np.array(b); d=b-a; L=np.linalg.norm(d)
    if L<0.5: continue
    d/=L; n=np.array([-d[1],d[0]])   # ccw exterior -> left normal points inward
    for s in np.arange(0.2,L-0.15,0.28):
        p=a+d*s
        # skip tiles whose top end falls outside the roof (near inside corners)
        if not hipU.buffer(-0.01).contains(LineString([p+n*0.05,p+n*0.5])): continue
        boxq(p[0],p[1],d[0],d[1],n[0],n[1],0.55,0.17,0.07); nt+=1
barrel={'v':bv,'f':bf}
print('GEO400A eave tiles',nt)
# hip / ridge caps on convex edges between roof faces
cv_=[];cf=[]
edges={}
for p,pm,i,m in regions:
    c=list(p.exterior.coords)
    for a,b in zip(c[:-1],c[1:]):
        key=tuple(sorted([(round(a[0],2),round(a[1],2)),(round(b[0],2),round(b[1],2))]))
        edges.setdefault(key,[]).append(pm)
ncap=0
for (a,b),pls in edges.items():
    if len(pls)<2: continue
    p1,p2=pls[0],pls[1]
    if p1==p2: continue
    a=np.array(a);b=np.array(b); L=np.linalg.norm(b-a)
    if L<0.3: continue
    mid=(a+b)/2; d=(b-a)/L; n=np.array([-d[1],d[0]])
    # convex if the surface is the min of the two planes beside the edge
    q1=mid+n*0.3; q2=mid-n*0.3
    z1=min(zat(p1,*q1),zat(p2,*q1)); s1=max(zat(p1,*q1),zat(p2,*q1))
    zs=[zat(p1,*q1),zat(p2,*q1)]
    # actual surface at q: whichever region contains it; approximate: convex edge <=> both planes higher at the edge than across
    conv = (zat(p1,*q2) <= zat(p2,*q2)+1e-6) != (zat(p1,*q1) <= zat(p2,*q1)+1e-6)
    za=zat(p1,*a); zb=zat(p1,*b)
    # test convexity: midpoint of edge raised vs average of the surface at q1,q2 (taking the region-consistent plane)
    zq1=min(zat(p1,*q1),zat(p2,*q1)); zq2=min(zat(p1,*q2),zat(p2,*q2)); zm=zat(p1,*mid)
    # for a valley the true surface is max; hips/ridges are min. Decide by which interpretation keeps the edge as a crease above both sides
    if not (zm>=zq1-1e-6 and zm>=zq2-1e-6 and (zm-zq1)+(zm-zq2)>0.02): continue
    if abs(p1[0])<1e-9 and abs(p1[1])<1e-9 and abs(p2[0])<1e-9 and abs(p2[1])<1e-9: continue
    w=0.13; h=0.11
    k0=len(cv_)
    for e in (a,b):
        ze=zat(p1,*e)
        for s in (-w,w): cv_.append((*W(*(e+n*s)),float(ze-0.02)))
        for s in (-w*0.6,w*0.6): cv_.append((*W(*(e+n*s)),float(ze+h)))
    # verts: a: 0 -w low,1 +w low,2 -w top,3 +w top ; b: +4
    for q in [(0,4,6,2),(1,3,7,5),(2,6,7,3),(0,1,5,4),(0,2,3,1),(4,5,7,6)]: cf.append(([k0+x for x in q],0))
    ncap+=1
caps={'v':cv_,'f':cf}
print('GEO400A caps',ncap)
# hidden stub for the old west skirt object (kept so the tile chunk plan keeps its name): tiny quad under the flat top
cu,cv0=-5.0,1.0
sk={'v':[(*W(cu,cv0),ZT-0.3),(*W(cu+0.2,cv0),ZT-0.3),(*W(cu+0.2,cv0+0.2),ZT-0.3),(*W(cu,cv0+0.2),ZT-0.3)],'f':[([0,1,2,3],0)]}
json.dump({'roof':roof,'fascia':fas,'barrel':barrel,'caps':caps,'skirt':sk,'params':dict(ZE=ZE,K=K,ZT=ZT,OV=OV,ZF=ZF,ZS=ZS,RECTS=RECTS)},open(S+'mh400a_geom.json','w'))
# plan check image
from PIL import Image,ImageDraw
X0,Y1,KK=-50,-8,16; im=Image.open('/workspace/ws400tmp/ortho_mh_raw.jpg').resize((50*KK,70*KK)); dr=ImageDraw.Draw(im)
P=lambda x,y:((x-X0)*KK,(Y1-y)*KK)
for p,pm,i,m in regions:
    dr.polygon([P(*W(u,v)) for u,v in p.exterior.coords],outline=(255,255,0) if pm[2]!=ZT or pm[0] or pm[1] else (0,255,255))
for f,_ in cf[::6]:
    pass
for k in range(0,len(cv_),8):
    dr.line([P(*cv_[k][:2]),P(*cv_[k+4][:2])],fill=(255,0,0),width=2)
im.save('/workspace/ws400tmp/geo400a_plan.jpg')
