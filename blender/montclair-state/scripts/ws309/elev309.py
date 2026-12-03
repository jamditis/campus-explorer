import json,sys
from PIL import Image, ImageDraw
D=json.load(open('../ws308/plan308.json'))
P0=(-187.0,-57.87);U=(0.9662,-0.2577);N=(-0.2577,-0.9662)
S0,S1,Z0,Z1,K=-45,20,128,150,16
W,H=(S1-S0)*K,(Z1-Z0)*K
im=Image.new('RGB',(W,H),(40,40,60)); dr=ImageDraw.Draw(im)
def sd(x,y): dx,dy=x-P0[0],y-P0[1]; return dx*U[0]+dy*U[1], dx*N[0]+dy*N[1]
cols={'stucco':(235,235,230),'tile':(200,80,50),'terracotta':(200,80,50),'barrel':(190,70,40),'maroon':(120,20,30),'glass':(60,90,130),'step':(160,160,160),'nosing':(120,120,120),'fascia':(90,60,40),'rail':(150,0,0)}
def colm(m):
    for k,c in cols.items():
        if k in m.lower(): return c
    return (120,160,120)
fs=[]
for o,m,vs,nz in D:
    p=[sd(v[0],v[1])+(v[2],) for v in vs]
    dmean=sum(q[1] for q in p)/len(p)
    if dmean<-12 or dmean>12: continue
    fs.append((dmean,m,p))
fs.sort(key=lambda f:f[0])  # far (north, negative d) first -> near drawn last
for dmean,m,p in fs:
    pts=[((q[0]-S0)*K,(Z1-q[2])*K) for q in p]
    if len(pts)>=3: dr.polygon(pts,fill=colm(m),outline=(0,0,0))
for s in range(S0,S1,5): dr.line([((s-S0)*K,0),((s-S0)*K,H)],fill=(255,255,0)); dr.text(((s-S0)*K+2,2),f's{s}',fill=(255,255,0))
for z in range(Z0,Z1,2): dr.text((2,(Z1-z)*K),str(z),fill=(255,255,0))
im.save(sys.argv[1])
