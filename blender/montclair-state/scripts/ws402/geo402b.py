# ws402 geo402b: crease snap. The lit sloped band meets the dark flat top along a sawtooth because scan triangles straddle the
# crease. Verts of the membrane surface lying within SNAP of the level crease line (outline offset inward by the band width W,
# mitred corners) are moved horizontally onto that line at the flat-top height, so the slope/top edge becomes a straight polyline.
# Remaining band verts get the straight-slope height (as geo402a). Pavilion tile boxes are left alone. Output {vi:[x,y,z] world}.
import json, numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union, nearest_points
S='/workspace/nj-scenes/montclair-state/scripts/ws402/'
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
fit=json.load(open(S+'fit402.json')); K,Z0,ZT=fit['K'],fit['Z0'],fit['ZT']; W=(ZT-Z0)/K
r=json.load(open('/workspace/ws401tmp/lh401.json'))['Life Hall roof (LiDAR)']; v=np.array(r['v']); F=r['f']
polys=[]; fixed=set(); m0=set(); el=[]
for f,mi in F:
    if mi==0:
        m0.update(f)
        p=Polygon(v[f][:,:2])
        if p.is_valid and p.area>1e-6: polys.append(p)
        el+= [np.linalg.norm(v[f[k]][:2]-v[f[k-1]][:2]) for k in range(len(f))]
    else: fixed.update(f)
outline=unary_union([p.buffer(0.02) for p in polys]).buffer(-0.02)
if outline.geom_type!='Polygon': outline=max(outline.geoms,key=lambda g:g.area)
ext=Polygon(outline.exterior).simplify(0.15); B=ext.exterior
inner=ext.buffer(-W,join_style=2); inner=max(inner.geoms,key=lambda g:g.area) if inner.geom_type!='Polygon' else inner; IB=inner.exterior
SNAP=float(np.percentile(el,50))*float(__import__("os").environ.get("SNAPF","0.55"))
print('W %.2f edge p50 %.2f SNAP %.2f'%(W,np.percentile(el,50),SNAP))
def pav(x):
    u=x@U; vv=x@V; return (vv>87.3 and u<13.8) or (u<-5.6 and 61.5<vv<75.3)
out={}; ns=nb=0
for i in m0:
    if i in fixed or pav(v[i][:2]): continue
    P=Point(v[i][:2]); dd=B.distance(P); zz=v[i][2]
    if zz<Z0-0.3: continue
    if abs(dd-W)<SNAP and abs(zz-ZT)<0.5:
        q=nearest_points(IB,P)[0]
        if q.distance(P)<SNAP: out[i]=[q.x,q.y,ZT]; ns+=1; continue
    if dd<W:
        nz=Z0+K*dd
        if abs(nz-zz)<=0.4: out[i]=[float(v[i][0]),float(v[i][1]),nz]; nb+=1
    elif dd<W+1.5 and abs(zz-ZT)<0.4: out[i]=[float(v[i][0]),float(v[i][1]),ZT]; nb+=1
print('snapped',ns,'sloped/levelled',nb)
json.dump({str(k):[round(c,4) for c in x] for k,x in out.items()},open(S+'lh402b_xyz.json','w'))
