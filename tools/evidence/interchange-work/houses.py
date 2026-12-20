import seamq as q,json
from shapely.geometry import Polygon
from shapely.ops import unary_union
P=[]
for e,t in q.load('dbig'):
    if 'far_houses' in e['mesh'] or 'Context_' in e['mesh'] and 'skirt' not in e['mesh']:
        for x in t:
            g=Polygon(x[:,:2])
            if g.area>.01: P.append(g.buffer(.01))
U=unary_union(P);json.dump([list(g.exterior.coords) for g in getattr(U,'geoms',[U])],open('houses.json','w'))
print(len(getattr(U,'geoms',[U])),sorted({e['mesh'] for e,t in q.load('dbig')}))
