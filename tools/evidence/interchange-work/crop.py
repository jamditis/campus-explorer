import sys
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
x0,y0,x1,y1=map(float,sys.argv[1:5]);w=int(sys.argv[5]);base,out=sys.argv[6:8]
im=Image.open(f'../data/us46/{base}.png').convert('RGB');s=im.width/920
im=im.crop((int((x0-200)*s),int((1700-y1)*s),int((x1-200)*s),int((1700-y0)*s)));k=w/(x1-x0);im=im.resize((w,int(k*(y1-y0))),Image.LANCZOS);d=ImageDraw.Draw(im)
P=lambda x,y:((x-x0)*k,(y1-y)*k)
import math,json,os
for g in range(math.ceil(x0/10)*10,int(x1)+1,10):
    d.line([P(g,y0),P(g,y1)],fill=(255,0,255) if g%50==0 else (120,200,255),width=1)
    if g%20==0: d.text(P(g+.3,y1-.3),str(g),fill=(255,255,0))
for g in range(math.ceil(y0/10)*10,int(y1)+1,10):
    d.line([P(x0,g),P(x1,g)],fill=(255,0,255) if g%50==0 else (120,200,255),width=1)
    if g%20==0: d.text(P(x0+.3,g),str(g),fill=(255,255,0))
if len(sys.argv)>8:
    for n,L in json.load(open(sys.argv[8])).items(): d.line([P(*p[:2]) for p in L],fill=(255,40,40),width=2)
im.save(out)
