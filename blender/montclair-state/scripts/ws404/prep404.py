# ws404 prep: from the simplified Life Hall roof outline (same as geo403/geo404), compute hip tops (convex pavilion corners) and valley tops
# (reflex corners) at band width W, the cap segments (hips + crease between them) for both tile pavilions, and the north pavilion tile mask
# lines through each valley (both pavilions) (a*u + b*v > c on the tile side). Output caps404.json (world xyz).
import json, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
S='/workspace/nj-scenes/montclair-state/scripts/'
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
fit=json.load(open(S+'ws402/fit402.json')); K,Z0,ZT=fit['K'],fit['Z0'],fit['ZT']; W=(ZT-Z0)/K
r=json.load(open('/workspace/ws403tmp/d403.json'))['Life Hall roof (LiDAR)']; v=np.array(r['v'])
polys=[Polygon(v[f][:,:2]) for f,mi in r['f'] if mi==0]; polys=[p for p in polys if p.is_valid and p.area>1e-6]
o=unary_union([p.buffer(0.02) for p in polys]).buffer(0.6,join_style=2).buffer(-0.62,join_style=2)
if o.geom_type!='Polygon': o=max(o.geoms,key=lambda g:g.area)
C=np.array(orient(Polygon(o.exterior).simplify(0.15),1.0).exterior.coords)[:-1]; n=len(C)
def uv(p): return [float(p@U),float(p@V)]
def near(u,vv): return int(np.argmin([np.hypot(*(np.array(uv(p))-[u,vv])) for p in C]))
def top(k):
    a,b,c=C[k-1],C[k],C[(k+1)%n]
    t1=(b-a)/np.linalg.norm(b-a); t2=(c-b)/np.linalg.norm(c-b); n1=np.array([-t1[1],t1[0]]); n2=np.array([-t2[1],t2[0]])
    return np.linalg.solve(np.array([n1,n2]),np.array([W+n1@b,W+n2@b]))
def w3(p,z): return [round(float(p[0]),4),round(float(p[1]),4),round(float(z),4)]
out={'W':W,'Z0':Z0,'ZT':ZT,'hips':[],'ridges':[],'masks':{}}
for name,seq in (('W',[(-5.29,73.27),(-11.53,73.52),(-11.73,62.5),(-6.48,62.38)]),('N',[(11.08,102.84),(11.21,106.02),(-7.92,106.88),(-8.4,88.35),(-4.71,87.54)])):
    ks=[near(*q) for q in seq]; tops=[top(k) for k in ks]
    print(name,[(k,[round(x,2) for x in uv(C[k])],[round(x,2) for x in uv(t)]) for k,t in zip(ks,tops)])
    for k,t in zip(ks[1:-1],tops[1:-1]): out['hips'].append([w3(C[k],Z0),w3(t,ZT)])
    for t0,t1 in zip(tops[:-1],tops[1:]): out['ridges'].append([w3(t0,ZT),w3(t1,ZT)])
    if True:
        for kv,tv,tin in ((ks[0],tops[0],tops[1]),(ks[-1],tops[-1],tops[-2])):
            R=np.array(uv(C[kv])); Q=np.array(uv(tv)); d=Q-R; nn=np.array([-d[1],d[0]])/np.linalg.norm(d)
            if nn@np.array(uv(tin))<nn@R: nn=-nn
            out['masks']['%s%d'%(name,kv)]=[float(nn[0]),float(nn[1]),float(nn@R)]
print(json.dumps(out['masks'])); json.dump(out,open(S+'ws404/caps404.json','w'),indent=0)
