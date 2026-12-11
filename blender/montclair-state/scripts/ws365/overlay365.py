# ws365: draw CCIS roof faces by material/slope class over the 2020 ortho crop (side by side), for evidence.
import json
from PIL import Image,ImageDraw
X0,X1,Y0,Y1,K=-30,40,180,250,10
o=Image.open('data/ortho2020.png');S=o.size[0]/500
im=o.crop((int((X0+250)*S),int((250-Y1)*S),int((X1+250)*S),int((250-Y0)*S))).resize((int((X1-X0)*K),int((Y1-Y0)*K)),Image.LANCZOS).convert('RGB')
P=lambda x,y:((x-X0)*K,(Y1-y)*K)
ov=Image.new('RGB',im.size,(40,40,40)); d=ImageDraw.Draw(ov)
F=json.load(open('scripts/ws365/ccis_roof_faces.json'))
for f in sorted(F,key=lambda f:sum(p[2] for p in f['p'])):
    nz=f['nz']; m=f['m']
    if nz<0.1: continue
    if m=='WS363_CCIS_roof_tile_ring': c=(200,90,60)
    elif m=='Roof_tile_or_membrane': c=(240,240,240) if nz>=0.97 else ((0,90,255) if f['al']<0.02 else (230,150,120))
    elif m=='WS326_flat_roof_grey_membrane': c=(140,140,140) if nz>=0.97 else (255,0,255)
    elif m.startswith('Eave'): c=(120,40,30)
    elif m.startswith('WS326_coping'): c=(255,255,0)
    else: c=(0,200,0)
    d.polygon([P(p[0],p[1]) for p in f['p']],fill=c,outline=(0,0,0))
dd=ImageDraw.Draw(im)
for t in range(X0,X1,10):
    for I in (im,ov): ImageDraw.Draw(I).line([P(t,Y0),P(t,Y1)],fill=(255,255,0)); ImageDraw.Draw(I).text(P(t+.3,Y1-1.5),str(t),fill=(255,255,0))
for t in range(Y0,Y1,10):
    for I in (im,ov): ImageDraw.Draw(I).line([P(X0,t),P(X1,t)],fill=(0,255,255)); ImageDraw.Draw(I).text(P(X0+.3,t+1.5),str(t),fill=(0,255,255))
out=Image.new('RGB',(im.width*2,im.height)); out.paste(im,(0,0)); out.paste(ov,(im.width,0)); out.save('scripts/ws365/overlay365.png')
