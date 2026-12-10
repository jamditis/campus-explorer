# ws348: for each ground_check hole, list the meshes whose triangles cover the hole centre (top-down), highest first.
import json,sys,numpy as np
D=sys.argv[1]; G=json.load(open(sys.argv[2])); J=json.load(open(D+'/tiles.json'))
T=np.fromfile(D+'/tiles.bin',dtype=np.float32).reshape(-1,3,3)
own=np.empty(len(T),dtype=np.int32)
for i,e in enumerate(J['entries']):
    o=e.get('offset',e.get('start',0)); n=e.get('tris',0)
    own[o:o+n]=i
x0=T[:,:,0].min(1);x1=T[:,:,0].max(1);y0=T[:,:,1].min(1);y1=T[:,:,1].max(1)
holes=[f for f in G['found'] if f['kind']==sys.argv[3]] if len(sys.argv)>3 else [f for f in G['found'] if f['kind']=='hole']
holes.sort(key=lambda f:-f['m2'])
for f in holes[:int(sys.argv[4]) if len(sys.argv)>4 else 40]:
    px,py=f['x'],f['y']
    idx=np.where((x0<=px)&(x1>=px)&(y0<=py)&(y1>=py))[0]
    hits=[]
    for i in idx:
        a,b,c=T[i]
        v0=c-a;v1=b-a;v2=np.array([px,py,0])-a
        d00=v0[0]*v0[0]+v0[1]*v0[1];d01=v0[0]*v1[0]+v0[1]*v1[1];d11=v1[0]*v1[0]+v1[1]*v1[1]
        d20=v2[0]*v0[0]+v2[1]*v0[1];d21=v2[0]*v1[0]+v2[1]*v1[1];den=d00*d11-d01*d01
        if abs(den)<1e-12: continue
        u=(d11*d20-d01*d21)/den;v=(d00*d21-d01*d20)/den
        if u>=0 and v>=0 and u+v<=1:
            z=a[2]+u*v0[2]+v*v1[2]; e=J['entries'][own[i]]; hits.append((round(float(z),2),e.get('mesh','?')[:60],e.get('material','?')[:30] if e.get('material') else ''))
    hits=sorted(set(hits),reverse=True)[:5]
    print(f"{f['kind']} ({px},{py}) {f['m2']}m2 dz={f.get('dz')} ->",hits)
