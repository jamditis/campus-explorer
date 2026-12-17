import json, numpy as np
from PIL import Image, ImageDraw
U=np.array([0.9777832367586061,-0.20961856290382183]); V=np.array([0.20961856290382183,0.9777832367586061])
S='scripts/'
d=json.load(open('/workspace/ws403tmp/d403.json'))['Life Hall roof (LiDAR)']; v=np.array(d['v'])
for fn in ('ws403/lh403_xyz.json','ws404/lh404_xyz.json'):
    for i,x in json.load(open(S+fn)).items(): v[int(i)]=x
c=(3*U+95*V); X0,X1,Y0,Y1=c[0]-25,c[0]+25,c[1]-25,c[1]+25; K=16
o=Image.open('data/ortho2020.png'); s=o.size[0]/500
im=o.crop((int((X0+250)*s),int((250-Y1)*s),int((X1+250)*s),int((250-Y0)*s))).resize((50*K,50*K),Image.LANCZOS).convert('RGB')
P=lambda p:((p[0]-X0)*K,(Y1-p[1])*K)
im2=im.copy(); dr=ImageDraw.Draw(im2)
for f,mi in d['f']:
    Q=v[f]; cc=Q.mean(0)
    if not (X0<cc[0]<X1 and Y0<cc[1]<Y1): continue
    dr.polygon([P(q) for q in Q],outline=(0,255,255) if mi==0 else (255,0,255))
# uv grid labels
for uu in range(-20,31,5):
    for vv in range(75,121,5):
        p=uu*U+vv*V
        if X0<p[0]<X1 and Y0<p[1]<Y1: dr.text(P(p),'%d,%d'%(uu,vv),fill=(255,255,0))
out=Image.new('RGB',(1600,800)); out.paste(im,(0,0)); out.paste(im2,(800,0)); out.save('/workspace/ws405tmp/ov405b.png')
