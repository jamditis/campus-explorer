# ws365: fit the CCIS flat top (LiDAR flat faces z>156.5) with a min-area rectangle and draw it over the 2020 ortho + face classes.
import json, numpy as np, math
from PIL import Image,ImageDraw
F=json.load(open('scripts/ws365/ccis_roof_faces.json'))
pts=[]
for f in F:
    cz=sum(p[2] for p in f['p'])/3
    if f['nz']>=0.97 and cz>156.5: pts+= [p[:2] for p in f['p']]
P=np.array(pts); best=None
for a in np.arange(0,90,0.25):
    t=math.radians(a); A=np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]]); Q=P@A.T
    lo=Q.min(0); hi=Q.max(0); ar=np.prod(hi-lo)
    if best is None or ar<best[0]: best=(ar,a,lo,hi)
ar,a,lo,hi=best; print('RECT angle %.2f deg, extent %.2f x %.2f, area %.1f'%(a,hi[0]-lo[0],hi[1]-lo[1],ar))
# robust: 3rd/97th percentiles
t=math.radians(a); A=np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]]); Q=P@A.T
for q in (0,2,5): print('pct',q,np.percentile(Q,q,0).round(2),np.percentile(Q,100-q,0).round(2))
json.dump(dict(angle=a,lo=lo.tolist(),hi=hi.tolist()),open('scripts/ws365/rect365.json','w'))
X0,X1,Y0,Y1,K=-15,45,185,250,10
o=Image.open('data/ortho2020.png');S=o.size[0]/500
im=o.crop((int((X0+250)*S),int((250-Y1)*S),int((X1+250)*S),int((250-Y0)*S))).resize((int((X1-X0)*K),int((Y1-Y0)*K)),Image.LANCZOS).convert('RGB')
d=ImageDraw.Draw(im); Pp=lambda x,y:((x-X0)*K,(Y1-y)*K)
c=[(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]
w=[tuple(np.array(p)@A) for p in c]
d.polygon([Pp(*p) for p in w],outline=(255,0,0)); 
for x,y in P[::3]: d.point(Pp(x,y),fill=(0,0,255))
for tt in range(X0,X1,10): d.line([Pp(tt,Y0),Pp(tt,Y1)],fill=(255,255,0)); d.text(Pp(tt+.3,Y1-1.5),str(tt),fill=(255,255,0))
for tt in range(Y0,Y1,10): d.line([Pp(X0,tt),Pp(X1,tt)],fill=(0,255,255)); d.text(Pp(X0+.3,tt+1.5),str(tt),fill=(0,255,255))
im.save('scripts/ws365/fit365.png')
