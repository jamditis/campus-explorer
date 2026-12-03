import json,sys,colorsys
from PIL import Image, ImageDraw
D=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'plan308.json'))
X0,X1,Y0,Y1=-225,-150,-95,-30; S=14
W,H=int((X1-X0)*S),int((Y1-Y0)*S)
im=Image.new('RGB',(W,H),(70,70,70)); dr=ImageDraw.Draw(im)
def px(x,y): return ((x-X0)*S,(Y1-y)*S)
def col(z):
    t=max(0,min(1,(z-127.5)/7)); r,g,b=colorsys.hsv_to_rgb(0.7*(1-t),0.8,0.95); return (int(r*255),int(g*255),int(b*255))
up=[f for f in D if f[3]>0.5]; up.sort(key=lambda f: max(v[2] for v in f[2]))
for f in up:
    z=sum(v[2] for v in f[2])/len(f[2])
    if len(f[2])>=3: dr.polygon([px(v[0],v[1]) for v in f[2]],fill=col(z))
for f in D:
    if abs(f[3])<0.3: dr.line([px(v[0],v[1]) for v in f[2]]+[px(f[2][0][0],f[2][0][1])],fill=(0,0,0),width=1)
P0=(-187.0,-57.87);U=(0.9662,-0.2577);N=(-0.2577,-0.9662)
for s in range(-10,31,5):
    a=(P0[0]+U[0]*s,P0[1]+U[1]*s); b=(a[0]+N[0]*12,a[1]+N[1]*12); dr.line([px(*a),px(*b)],fill=(255,255,255),width=1); dr.text(px(*b),f's{s}',fill=(255,255,255))
for d in (0,3.33,9.3):
    a=(P0[0]+U[0]*-10+N[0]*d,P0[1]+U[1]*-10+N[1]*d); b=(P0[0]+U[0]*30+N[0]*d,P0[1]+U[1]*30+N[1]*d); dr.line([px(*a),px(*b)],fill=(255,0,255),width=1)
for z in range(128,135): dr.rectangle([10,10+(z-128)*20,30,28+(z-128)*20],fill=col(z)); dr.text((35,12+(z-128)*20),str(z),fill=(255,255,255))
for x in range(X0,X1,5): dr.text(px(x,Y0+1),str(x),fill=(200,200,200))
for y in range(Y0,Y1,5): dr.text(px(X0+0.3,y),str(y),fill=(200,200,200))
im.save(sys.argv[2] if len(sys.argv)>2 else 'plan308.png')
