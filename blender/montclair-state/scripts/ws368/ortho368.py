# ws368: 2020 ortho resampled in the CCIS bay frame (u right, v up), u -12..22, v 20..62, 10 px/m, grid every 5 m; plus LiDAR roof face heights (ws365 dump)
import json
from PIL import Image,ImageDraw
O=(5.04,191.07); U=(0.9188,-0.3947); V=(0.3947,0.9188)
o=Image.open('data/ortho2020.png').convert('RGB'); S=o.size[0]/500
u0,u1,v0,v1,K=-12,22,20,62,10
W,H=(u1-u0)*K,(v1-v0)*K; im=Image.new('RGB',(W,H)); px=im.load(); op=o.load()
for j in range(H):
    v=v1-j/K
    for i in range(W):
        u=u0+i/K; x=O[0]+U[0]*u+V[0]*v; y=O[1]+U[1]*u+V[1]*v
        px[i,j]=op[int((x+250)*S),int((250-y)*S)]
F=json.load(open('scripts/ws365/ccis_roof_faces.json'))
ov=Image.new('RGB',(W,H),(30,30,30)); d=ImageDraw.Draw(ov)
def P(x,y):
    dx,dy=x-O[0],y-O[1]; u=dx*U[0]+dy*U[1]; v=dx*V[0]+dy*V[1]; return ((u-u0)*K,(v1-v)*K)
for f in sorted(F,key=lambda f:sum(p[2] for p in f['p'])):
    if f['nz']<0.1: continue
    z=sum(p[2] for p in f['p'])/len(f['p']); t=max(0,min(1,(z-148)/10)); c=(int(255*t),int(255*(1-abs(t-.5)*2)),int(255*(1-t)))
    d.polygon([P(p[0],p[1]) for p in f['p']],fill=c)
for I in (im,ov):
    D=ImageDraw.Draw(I)
    for t in range(-10,u1,5): D.line([((t-u0)*K,0),((t-u0)*K,H)],fill=(255,255,0)); D.text(((t-u0)*K+2,2),str(t),fill=(255,255,0))
    for t in range(20,v1,5): D.line([(0,(v1-t)*K),(W,(v1-t)*K)],fill=(0,255,255)); D.text((2,(v1-t)*K+2),str(t),fill=(0,255,255))
out=Image.new('RGB',(W*2,H)); out.paste(im,(0,0)); out.paste(ov,(W,0)); out.save('scripts/ws368/ortho368.png')
# height table every 2 m
import math
pts=[(sum(p[0] for p in f['p'])/len(f['p']),sum(p[1] for p in f['p'])/len(f['p']),max(p[2] for p in f['p'])) for f in F if f['nz']>0.1]
for v in range(26,60,2):
    row=[]
    for u in range(-10,22,2):
        x=O[0]+U[0]*u+V[0]*v; y=O[1]+U[1]*u+V[1]*v
        z=[p[2] for p in pts if (p[0]-x)**2+(p[1]-y)**2<1.0]
        row.append('%6.1f'%max(z) if z else '   -  ')
    print('v%3d'%v,' '.join(row))
print('u   ',' '.join('%6d'%u for u in range(-10,22,2)))
