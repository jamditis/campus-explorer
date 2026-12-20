import sys,osmq,numpy as np
from PIL import Image,ImageDraw
x0,y0,x1,y1=map(float,sys.argv[1:5]);w=int(sys.argv[5]);base=sys.argv[6];out=sys.argv[7]
im=Image.open(f'../data/us46/{base}.png').convert('RGB');s=im.width/920  # box 200..1120 x 580..1700
im=im.crop((int((x0-200)*s),int((1700-y1)*s),int((x1-200)*s),int((1700-y0)*s))).resize((w,int(w*(y1-y0)/(x1-x0))),Image.LANCZOS);k=w/(x1-x0);d=ImageDraw.Draw(im)
P=lambda p:((p[0]-x0)*k,(y1-p[1])*k)
for i,t,g in osmq.ways():
    if t['highway'] in('footway','service','residential','cycleway','path','steps') and len(sys.argv)<9: continue
    if not any(x0-50<p[0]<x1+50 and y0-50<p[1]<y1+50 for p in g): continue
    c=(255,60,60) if t.get('bridge') else (255,230,0) if 'trunk' in t['highway'] else (0,230,255)
    d.line([P(p) for p in g],fill=c,width=2)
    m=g[len(g)//2] if len(g)>2 else ((g[0][0]+g[1][0])/2,(g[0][1]+g[1][1])/2);d.text(P(m),str(i)[-5:]+'/'+t.get('lanes','?'),fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
for g in range(int(x0//100*100),int(x1)+1,100): d.text(P((g,y1-4)),str(g),fill=(255,0,255))
for g in range(int(y0//100*100),int(y1)+1,100): d.text(P((x0,g)),str(g),fill=(255,0,255))
im.save(out)
