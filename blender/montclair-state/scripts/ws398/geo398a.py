# ws398 geo398a (geo python + shapely, no Blender): clean Memorial Auditorium massing from the existing three roof levels.
# In: /workspace/ws398tmp/ma398.json (insp398b). Out: scripts/ws398/ma398a_geom.json (roof mesh, coping mesh, wall top z edits).
# Levels kept from the scan-derived roof (145.57 wings, 150.32 house, 156.07 stage tower); only the outlines change:
# stair-stepped raster outlines -> straight lines on the building axes; outer walls raised to meet the roof they carry.
import json, numpy as np
from shapely.geometry import Polygon, box, LineString, MultiLineString
from shapely.affinity import affine_transform
from shapely.ops import unary_union
S='/workspace/nj-scenes/montclair-state/scripts/ws398/'
d=json.load(open('/workspace/ws398tmp/ma398.json'))
W=d['Memorial Auditorium walls']; wv=np.array(W['v'])
ZL,ZH,ZT=145.57,150.32,156.07
ring=[tuple(p) for p in json.load(open('/workspace/ws398tmp/ring398.json'))['ring']]
F=Polygon(ring)
if not F.exterior.is_ccw: F=Polygon(ring[::-1])
U=np.array([0.972,-0.236]); U/=np.linalg.norm(U); V=np.array([-U[1],U[0]]); O=np.array([63.8,85.56])
def uvbox(u0,v0,u1,v1):
    pts=[O+u*U+v*V for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]]; return Polygon(pts)
T=uvbox(5.0,2.7,16.9,26.4).intersection(F)
H=unary_union([uvbox(-24.9,-6,-7.0,40),uvbox(-7.3,-6,5.0,26.6)]).intersection(F).difference(T)
def big(g):
    if g.geom_type=='MultiPolygon': g=max(g.geoms,key=lambda x:x.area)
    g=g.buffer(0); g=Polygon(g.exterior.coords)
    return g if g.exterior.is_ccw else Polygon(list(g.exterior.coords)[::-1])
T=big(T); H=big(H.simplify(0.02)); T=big(T.simplify(0.02))
print('areas F',round(F.area,1),'H',round(H.area,1),'T',round(T.area,1))
Fb=F.exterior
verts=[]; faces=[]
def V3(p,z): verts.append((float(p[0]),float(p[1]),float(z))); return len(verts)-1
def top(poly,z):
    c=list(poly.exterior.coords)[:-1]; faces.append(([V3(p,z) for p in c],0))
def sides(poly,z0,z1,skip_on=None):
    c=list(poly.exterior.coords)[:-1]; n=0
    for i in range(len(c)):
        a,b=c[i],c[(i+1)%len(c)]
        if skip_on is not None and LineString([a,b]).buffer(0.06).difference(skip_on.buffer(0.08)).area<0.02*LineString([a,b]).length: continue
        faces.append(([V3(a,z0),V3(b,z0),V3(b,z1),V3(a,z1)],1)); n+=1
    return n
low=big(F.difference(unary_union([H,T]).buffer(0.0)))
top(F,ZL)          # wings (full footprint; parts under the house/tower are hidden)
nh=sides(H,ZL,ZH,skip_on=Fb); top(H,ZH)
nt=sides(T,ZL,ZT,skip_on=Fb); top(T,ZT)
print('house sides',nh,'tower sides',nt)
roof={'v':verts,'f':faces}
# coping: metal strip on every roof edge that is open (not under a higher block)
cv=[]; cf=[]
def strip(line,z,poly):
    cs=list(line.coords)
    for a,b in zip(cs[:-1],cs[1:]):
        a=np.array(a); b=np.array(b); t=b-a; L=np.linalg.norm(t)
        if L<0.05: continue
        t/=L; n=np.array([t[1],-t[0]])          # right of travel
        m=(a+b)/2
        if poly.contains(__import__('shapely').geometry.Point(*(m+n*0.2))): n=-n   # make n point outward
        q=[a+n*0.03,b+n*0.03,b-n*0.27,a-n*0.27]
        i0=len(cv)
        for zz in (z-0.02,z+0.18):
            for p in q: cv.append((float(p[0]),float(p[1]),float(zz)))
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]: cf.append([i0+k for k in f])
def lines(g):
    if g.is_empty: return []
    if g.geom_type=='LineString': return [g]
    return [x for x in getattr(g,'geoms',[]) if x.geom_type=='LineString']
for ln in lines(F.exterior.difference(unary_union([H,T]).buffer(0.08))): strip(ln,ZL,F)
for ln in lines(H.exterior.difference(T.buffer(0.08))): strip(ln,ZH,H)
for ln in lines(T.exterior): strip(ln,ZT,T)
print('coping boxes',len(cf)//6)
# wall tops: top verts of the outer walls go to the level of the roof block they carry
from shapely.geometry import Point
zmin={}
for f,m in W['f']:
    o=sorted(f,key=lambda i:wv[i][2])
    for i in o[2:]: zmin[i]=True
edits=[]
for i in zmin:
    p=Point(wv[i][0],wv[i][1])
    if T.buffer(0.12).contains(p): z=ZT
    elif H.buffer(0.12).contains(p): z=ZH
    else: z=ZL
    if abs(wv[i][2]-z)>0.005: edits.append((i,z,round(wv[i][2],2)))
print('wall top edits',len(edits),'raised',sum(1 for e in edits if e[1]>e[2]),'lowered',sum(1 for e in edits if e[1]<e[2]))
for e in edits:
    if e[1]<e[2]: print('  lower',e, [round(x,2) for x in wv[e[0]][:2]])
json.dump({'roof':roof,'coping':{'v':cv,'f':cf},'walls':edits,'H':list(H.exterior.coords),'T':list(T.exterior.coords)},open(S+'ma398a_geom.json','w'))
