# ws398 geo398c: find Memorial Auditorium wall quads whose two tops now sit on different roof levels (sloped wedge tops)
# and where the level boundary crosses them (parameter s from the lower-index bottom vertex A0 to B0). Out: ma398c_cuts.json
import json, numpy as np
from shapely.geometry import Polygon, LineString
d=json.load(open('/workspace/ws398tmp/ma398.json')); W=d['Memorial Auditorium walls']; wv=np.array(W['v'])
G=json.load(open('scripts/ws398/ma398a_geom.json'))
H=Polygon(G['H']); T=Polygon(G['T']); ed={i:z for i,z,zo in G['walls']}
cuts=[]
for fi,(f,m) in enumerate(W['f']):
    o=sorted(f,key=lambda i:wv[i][2]); bots=o[:2]; tops=o[2:]
    def top_of(b): return min(tops,key=lambda t:np.hypot(*(wv[t][:2]-wv[b][:2])))
    A0,B0=bots; A1,B1=top_of(A0),top_of(B0)
    za=ed.get(A1,wv[A1][2]); zb=ed.get(B1,wv[B1][2])
    if abs(za-zb)<0.3: continue
    seg=LineString([wv[A0][:2],wv[B0][:2]]); L=seg.length
    hi=T if max(za,zb)>153 else H
    x=seg.intersection(hi.buffer(0.12).exterior)
    pts=[x] if x.geom_type=='Point' else list(getattr(x,'geoms',[]))
    if not pts: print('nocut',fi,za,zb); continue
    s=min(seg.project(p) for p in pts)/L
    # step position: just inside the higher block's outline
    sb=seg.project(pts[0])/L
    cuts.append({'f':fi,'A0':int(A0),'B0':int(B0),'A1':int(A1),'B1':int(B1),'za':za,'zb':zb,'s':float(sb),'L':float(L)})
    print('cut f',fi,'za',za,'zb',zb,'s',round(sb,3),'L',round(L,2))
json.dump(cuts,open('scripts/ws398/ma398c_cuts.json','w'))
