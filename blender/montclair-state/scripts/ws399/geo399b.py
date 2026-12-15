# TRIED AND DROPPED in ws399 (see f399b.py). Kept for the record.
# ws399 geo399b (geo python + shapely, no Blender): Morehead Hall tile rim as a constant-width hip band.
# The scanned roof mesh's slope/flat break followed the raster, so the inner edge of the red tile band stair-stepped
# (renders/test/20261214-1654, 1844). Each roof vertex that only touches roof faces (material 0) gets
# z = min(top, eave + k * d), d = plan distance to the roof's outer outline, k = the band's median pitch fitted on the scan.
# The eave pieces (fascia/soffit vertices) and the outer outline stay. Flat top level and eave level are the scan's.
# In: /workspace/ws399tmp/rims399.json (insp399b). Out: scripts/ws399/mh399b_z.json {obj: {vertex index: z}}.
import json, sys, numpy as np
from collections import defaultdict
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
OBJ=sys.argv[1] if len(sys.argv)>1 else 'Morehead Hall roof (LiDAR)'
d=json.load(open('/workspace/ws399tmp/rims399.json'))[OBJ]
V=np.array(d['v']); F=d['f']
vm=defaultdict(set)
for f,m in F:
    for v in f: vm[v].add(m)
roof=unary_union([Polygon(V[f,:2]).buffer(0.01) for f,m in F if len(f)>=3]).buffer(-0.01)
polys=sorted(roof.geoms,key=lambda p:-p.area)[:1] if hasattr(roof,"geoms") else [roof]  # slivers dropped
outline=unary_union([p.exterior for p in polys])
only0=[v for v in vm if vm[v]=={0}]
eave=[v for v in vm if vm[v]&{1,2}]
z_e=float(np.median(V[[v for v in eave if V[v,2]>V[eave,2].max()-0.1],2]))
top=float(V[only0,2].max())
dist={v:outline.distance(Point(V[v,0],V[v,1])) for v in only0}
mid=[v for v in only0 if z_e+0.3<V[v,2]<top-0.3]
k=float(np.median([(V[v,2]-z_e)/dist[v] for v in mid if dist[v]>0.3]))
w=(top-z_e)/k
new={}; moved=0; mx=0
for v in only0:
    z=min(top, z_e+k*dist[v])
    if abs(z-V[v,2])>0.005: new[v]=round(z,4); moved+=1; mx=max(mx,abs(z-V[v,2]))
print('GEO399B',OBJ,'eave',round(z_e,3),'top',round(top,3),'pitch k',round(k,3),'(%.1f deg)'%np.degrees(np.arctan(k)),'band width %.2f m'%w,'moved',moved,'of',len(only0),'max dz %.2f'%mx, 'parts',len(polys))
json.dump({OBJ:new},open(sys.argv[2] if len(sys.argv)>2 else '/workspace/nj-scenes/montclair-state/scripts/ws399/mh399b_z.json','w'))
