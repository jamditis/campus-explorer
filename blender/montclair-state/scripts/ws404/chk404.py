# ws404 check: apply lh403 + lh404 to the ws402c dump; count steep membrane faces near the north pavilion, and near-flat faces inside the
# two pavilion tile masks that sit below the flat top (these render pale: "pale triangles" on the hips).
import json, numpy as np
S='/workspace/nj-scenes/montclair-state/scripts/'
d=json.load(open('/workspace/ws403tmp/d403.json'))['Life Hall roof (LiDAR)']; v=np.array(d['v']); v0=v.copy()
for fn in ('ws403/lh403_xyz.json','ws404/lh404_xyz.json'):
    for i,x in json.load(open(S+fn)).items(): v[int(i)]=x
for i,x in json.load(open(S+'ws403/lh403_xyz.json')).items(): v0[int(i)]=x
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
def mW(u,vv): return u+6.5<min(vv-62.44,73.42-vv)
def mN(u,vv): return vv-u>(91.76 if u>3 else 92.25)
st={0:0,1:0}; pale={0:[],1:[]}
for f,mi in d['f']:
    if mi or len(f)<3: continue
    for arr,tag in ((v0,0),(v,1)):
        P=arr[f]; n=np.cross(P[1]-P[0],P[2]-P[0]); a=np.linalg.norm(n)
        if a<1e-9: continue
        nz=abs(n[2]/a); c=P.mean(0); u=c[:2]@U; vv=c[:2]@V
        if vv>80 and u<28 and nz<0.5: st[tag]+=1
        if (mW(u,vv) or mN(u,vv)) and nz>=0.97 and c[2]<147.70: pale[tag].append((round(float(u),1),round(float(vv),1),round(float(c[2]),2)))
print('steep N before',st[0],'after',st[1]); print('pale-in-mask before',len(pale[0]),'after',len(pale[1]),sorted(pale[1])[:40])
