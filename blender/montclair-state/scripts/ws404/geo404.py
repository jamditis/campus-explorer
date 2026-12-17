# ws404 geo404: geo403 method (clean hips, straight valleys) applied to Life Hall north tile pavilion (REG default v>80, u<28). Input d403.json (ws402c; north region unchanged by ws403).
# Same pitch as the ws402 band (fit402: eave 145.37, K, flat top ZT). Distance d to the roof outline uses, near a reflex corner, the larger of
# the two adjacent edge-line distances, so reflex corners give straight valleys instead of cones. Verts near a hip/valley (two nearest edges within
# SNAP) are moved onto the bisector; verts near the top crease are moved onto the d=W line; then z = Z0 + K*min(d,W).
# Region: u < 1, 55 < v < 82 (W pavilion box 61.5..75.3 plus its valleys and the main band beside it). Eave/soffit/barrel verts fixed. Input d403.json (ws402c).
import json, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
S='/workspace/nj-scenes/montclair-state/scripts/'
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
fit=json.load(open(S+'ws402/fit402.json')); K,Z0,ZT=fit['K'],fit['Z0'],fit['ZT']; W=(ZT-Z0)/K
r=json.load(open('/workspace/ws403tmp/d403.json'))['Life Hall roof (LiDAR)']; v=np.array(r['v']); F=r['f']
polys=[]; fixed=set(); m0=set()
for f,mi in F:
    if mi==0:
        m0.update(f); p=Polygon(v[f][:,:2])
        if p.is_valid and p.area>1e-6: polys.append(p)
    else: fixed.update(f)
o=unary_union([p.buffer(0.02) for p in polys]).buffer(0.6,join_style=2).buffer(-0.62,join_style=2)  # closing: fills the slit between pavilion and main roof faces
if o.geom_type!='Polygon': o=max(o.geoms,key=lambda g:g.area)
ext=orient(Polygon(o.exterior).simplify(0.15),1.0)
C=np.array(ext.exterior.coords)
E=[]; P=C[:-1]; nP=len(P)
T=[(P[(k+1)%nP]-P[k])/max(np.linalg.norm(P[(k+1)%nP]-P[k]),1e-9) for k in range(nP)]
NN=[np.array([-t[1],t[0]]) for t in T]   # CCW polygon: left normal points inward
cr=lambda t1,t2: t1[0]*t2[1]-t1[1]*t2[0]
RX=[cr(T[k-1],T[k])<0 for k in range(nP)]   # reflex corner at P[k] (between edge k-1 and edge k)
def dists(p):
    out=[]
    for k in range(nP):
        a=P[k]; t=T[k]; n=NN[k]; L=np.linalg.norm(P[(k+1)%nP]-a); s=np.dot(p-a,t)
        if 0<=s<=L and np.dot(p-a,n)>=-0.05: out.append((np.dot(p-a,n),n,np.dot(a,n)))
        dq=np.linalg.norm(p-a)
        if dq<1e-6: continue
        if RX[k] and dq<W+2 and max(np.dot(p-a,NN[k-1]),np.dot(p-a,n))>=-0.05:  # reflex corner (local wedge only): straight valley = the larger of the two adjacent edge-line distances
            dA=np.dot(p-a,NN[k-1]); dB=np.dot(p-a,n)
            if dA>dB: out.append((dA,NN[k-1],np.dot(a,NN[k-1])))
            else: out.append((dB,n,np.dot(a,n)))
        else:
            nq=(p-a)/dq; out.append((dq,nq,np.dot(a,nq)))
    out.sort(key=lambda x:x[0]); return out
REG=eval(__import__('os').environ.get('REG','lambda u,v: v>80 and u<28'))
SNAP=float(__import__("os").environ.get("SNAP","0.42")); res={}; nh=nc=ns=0
for i in m0:
    if i in fixed: continue
    p=v[i][:2].copy(); u=p@U; vv=p@V
    if not REG(u,vv) or v[i][2]<Z0-0.3: continue
    ds=dists(p)
    if not ds: continue
    d1,n1,c1=ds[0]
    if len(ds)>1 and ds[1][0]-d1<SNAP and d1<W+0.2 and abs(np.dot(n1,ds[1][1]))<0.95 and SNAP>0:
        d2,n2,c2=ds[1]; g=n1-n2; p=p-((np.dot(g,p)-(c1-c2))/np.dot(g,g))*g; nh+=1
    elif abs(d1-W)<SNAP: p=p+(W-d1)*n1; nc+=1
    else: ns+=1
    ds=dists(p); d=ds[0][0] if ds else d1
    res[int(i)]=[round(float(p[0]),4),round(float(p[1]),4),round(float(Z0+K*min(max(d,0),W)),4)]
mv=np.array([np.linalg.norm(np.array(res[i])-v[i]) for i in res])
print('W %.2f verts %d hip/valley %d crease %d plain %d move p50 %.2f p95 %.2f max %.2f'%(W,len(res),nh,nc,ns,*np.percentile(mv,[50,95,100])))
json.dump(res,open(S+'ws404/lh404_xyz.json','w'))
