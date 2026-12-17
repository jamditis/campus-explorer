# ws403 check: count steep (|nz|<0.5) membrane faces around the west pavilion after applying lh403_xyz.json to the ws402c dump
import json, numpy as np
d=json.load(open('/workspace/ws403tmp/d403.json'))['Life Hall roof (LiDAR)']; v=np.array(d['v']); v0=v.copy()
res={int(k):x for k,x in json.load(open('/workspace/nj-scenes/montclair-state/scripts/ws403/lh403_xyz.json')).items()}
for i,x in res.items(): v[i]=x
U=np.array([0.97778,-0.20962]); V=np.array([0.20962,0.97778]); b=[]; b0=0
for f,mi in d['f']:
    if mi or len(f)<3: continue
    for arr,tag in ((v,1),(v0,0)):
        P=arr[f]; n=np.cross(P[1]-P[0],P[2]-P[0]); a=np.linalg.norm(n)
        if a<1e-9: continue
        c=P.mean(0); u=c[:2]@U; vv=c[:2]@V
        if -20<u<5 and 55<vv<82 and abs(n[2]/a)<0.5:
            if tag: b.append((round(float(u),1),round(float(vv),1)))
            else: b0+=1
print('steep after',len(b),'before',b0,sorted(b)[:12])
