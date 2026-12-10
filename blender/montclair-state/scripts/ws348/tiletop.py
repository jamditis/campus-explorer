# ws348: topmost published-tile triangle (mesh/material) at given points, from a dump_tiles.mjs dump
import json,sys,numpy as np
D=sys.argv[1]; J=json.load(open(D+'/tiles.json')); T=np.fromfile(D+'/tiles.bin',dtype=np.float32).reshape(-1,3,3)
own=np.empty(len(T),dtype=np.int32)
for i,e in enumerate(J['entries']): own[e['offset']:e['offset']+e['tris']]=i
x0=T[:,:,0].min(1);x1=T[:,:,0].max(1);y0=T[:,:,1].min(1);y1=T[:,:,1].max(1)
for s in sys.argv[2:]:
    px,py=map(float,s.split(','));best=None
    for i in np.where((x0<=px)&(x1>=px)&(y0<=py)&(y1>=py))[0]:
        a,b,c=T[i].astype(float);v0=c-a;v1=b-a;v2=np.array([px,py,0])-a
        M=np.array([[v0[0],v1[0]],[v0[1],v1[1]]])
        if abs(np.linalg.det(M))<1e-12: continue
        u,v=np.linalg.solve(M,v2[:2])
        if u>=0 and v>=0 and u+v<=1:
            z=a[2]+u*v0[2]+v*v1[2]
            if best is None or z>best[0]: e=J['entries'][own[i]]; best=(round(z,3),e['mesh'][:40],e.get('material','')[:30])
    print(s,best)
