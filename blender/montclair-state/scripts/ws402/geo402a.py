# ws402 geo402a (python + shapely, no Blender): regularise Life Hall's sloped perimeter band. The scanned band is lumpy and its inner
# edge stair-steps; Joe's Dec 14 rule asks for clean believable roof shapes. For every vertex of the roof surface faces (material 0)
# that is not shared with eave/soffit/barrel faces and lies within the band, z = min(flat top, eave z + slope x distance to the roof
# outline), so the band becomes one straight slope (hips at corners) meeting the flat top in a level line. Eave verts and the
# flat top interior keep their heights. Slope fitted to the scan with the eave height fixed. Input lh401.json (ws400z dump; roof
# topology unchanged through ws401h).
import json, numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
S='/workspace/nj-scenes/montclair-state/scripts/ws402/'
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
d=json.load(open('/workspace/ws401tmp/lh401.json')); r=d['Life Hall roof (LiDAR)']
v=np.array(r['v']); F=r['f']
polys=[]; fixed=set(); m0=set()
for f,mi in F:
    if mi==0:
        m0.update(f)
        if len(f)>=3:
            p=Polygon(v[f][:,:2])
            if p.is_valid and p.area>1e-6: polys.append(p)
    else: fixed.update(f)
outline=unary_union([p.buffer(0.02) for p in polys]).buffer(-0.02)
if outline.geom_type!='Polygon': outline=max(outline.geoms,key=lambda g:g.area)
ext=Polygon(outline.exterior).simplify(0.15); B=ext.exterior
print('outline area %.0f verts %d'%(ext.area,len(ext.exterior.coords)))
cand=[i for i in m0 if i not in fixed]
dist=np.array([B.distance(Point(v[i][:2])) for i in cand]); z=v[cand,2]
ZT=float(np.percentile(v[list(m0),2],90)); Z0=float(np.median(v[[i for i in m0 if i in fixed],2]))
band=(z<ZT-0.1)&(z>Z0+0.05)&(dist<6)
K=float(np.linalg.lstsq(dist[band][:,None],z[band]-Z0,rcond=None)[0][0])
W=(ZT-Z0)/K
print('ZT %.2f Z0 %.2f K %.3f band width %.2f resid p50 %.2f p95 %.2f'%(ZT,Z0,K,W,*np.percentile(abs(Z0+K*dist[band]-z[band]),[50,95])))
newz={}; big=[]
for i,dd,zz in zip(cand,dist,z):
    if dd<W+0.5 and zz>Z0-0.3:
        nz=min(ZT,Z0+K*dd); newz[int(i)]=round(float(nz),4)
        if abs(nz-zz)>0.8: big.append((round(float(v[i][:2]@U),1),round(float(v[i][:2]@V),1),round(float(zz),2),round(nz,2)))
mv=np.array([abs(newz[i]-v[i][2]) for i in newz])
print('verts set',len(newz),'move p50 %.2f p95 %.2f max %.2f'%tuple(np.percentile(mv,[50,95,100])),'big',len(big),big[:12])
json.dump({'K':K,'Z0':Z0,'ZT':ZT},open(S+'fit402.json','w'))
json.dump(newz,open(S+'lh402a_z.json','w'))
