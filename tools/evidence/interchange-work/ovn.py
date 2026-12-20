import sys,json
sys.path.insert(0,'../campus-explorer/blender/scripted')
import layout,geom
from pathlib import Path
from PIL import Image,ImageDraw
x0,y0,x1,y1=map(float,sys.argv[1:5]);w=int(sys.argv[5]);base,out=sys.argv[6:8]
im=Image.open(f'../data/us46/{base}.png').convert('RGB');s=im.width/920
im=im.crop((int((x0-200)*s),int((1700-y1)*s),int((x1-200)*s),int((1700-y0)*s)));k=w/(x1-x0);im=im.resize((w,int(k*(y1-y0))),Image.LANCZOS);d=ImageDraw.Draw(im)
P=lambda p:((p[0]-x0)*k,(y1-p[1])*k)
a=Path('../campus-explorer/blender/scripted/interchange');L=layout.load(a)
for q in L['surfaces']:
    c={'asphalt':(255,60,60),'concrete':(60,200,255),'gravel':(160,90,255)}.get(q['kind'],(0,255,0))
    for r in [q['ring']]+q['holes']: d.line([P(p) for p in r]+[P(r[0])],fill=c,width=2)
f=L['footprint'];d.line([P(p) for p in f]+[P(f[0])],fill=(255,255,0),width=3)
W=L['roadworks']
for m in W['lines']:
    if 'path' in m: d.line([P(p) for p in m['path']],fill=(255,255,255) if m['colour']=='white' else (255,200,0),width=1)
for b in W['barriers']: d.line([P(p) for p in b['path']],fill=(0,0,0),width=2)
for b in W['bridges']:
    for q in b['abutments']: d.line([P(p) for p in q],fill=(255,0,255),width=4)
im.save(out)
