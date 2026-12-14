# project roof-object bbox centres to screen for a CAM string (labels for overview renders); python3 only
import json,sys,math
import numpy as np
B=json.load(open('scripts/ws205/bbox205.json'))
cx,cy,cz,tx,ty,tz,fl=map(float,sys.argv[1].split(','))
W,H=1280,720
c=np.array([cx,cy,cz]); f=np.array([tx,ty,tz])-c; f/=np.linalg.norm(f)
r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,f)
sw=36.0
for n,(t,hr,x0,x1,y0,y1,z0,z1,cols) in B.items():
    if t!='MESH' or hr: continue
    if not (n.endswith('(LiDAR)') or 'hip_roof' in n): continue
    p=np.array([(x0+x1)/2,(y0+y1)/2,z1])-c; d=p@f
    if d<=0: continue
    sx=(p@r)/d*fl/sw*W + W/2; sy=H/2-(p@u)/d*fl/sw*W
    if 0<=sx<W and 0<=sy<H: print(f"{n[:60]:60s} px {sx*0.8:5.0f},{sy*0.8:5.0f}")
