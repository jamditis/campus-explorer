# ws365: outlines of CCIS roof faces over the zoomed 2020 ortho, west side (magenta = WS326 grey on slopes, grey = WS326 flat, blue = gated tile/membrane slope, white = flat membrane, orange = tile ring).
import json
from PIL import Image,ImageDraw
X0,X1,Y0,Y1,K=-12,18,193,230,22
o=Image.open('data/ortho2020.png');S=o.size[0]/500
im=o.crop((int((X0+250)*S),int((250-Y1)*S),int((X1+250)*S),int((250-Y0)*S))).resize((int((X1-X0)*K),int((Y1-Y0)*K)),Image.LANCZOS).convert('RGBA')
ov=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(ov)
P=lambda x,y:((x-X0)*K,(Y1-y)*K)
for f in json.load(open('scripts/ws365/ccis_roof_faces.json')):
    nz=f['nz']; m=f['m']
    if nz<0.1: continue
    if m=='WS326_flat_roof_grey_membrane': c=(120,120,120,110) if nz>=0.97 else (255,0,255,110)
    elif m=='Roof_tile_or_membrane': c=(255,255,255,90) if nz>=0.97 else ((0,90,255,140) if f['al']<0.02 else (255,160,0,70))
    elif m=='WS363_CCIS_roof_tile_ring': c=(255,80,0,70)
    elif m.startswith('WS326_coping'): c=(255,255,0,140)
    else: continue
    d.polygon([P(p[0],p[1]) for p in f['p']],fill=c,outline=(0,0,0,160))
im=Image.alpha_composite(im,ov).convert('RGB'); dd=ImageDraw.Draw(im)
for t in range(-10,18,5): dd.line([P(t,Y0),P(t,Y1)],fill=(255,255,0)); dd.text(P(t+.2,Y1-1),str(t),fill=(255,255,0))
for t in range(195,230,5): dd.line([P(X0,t),P(X1,t)],fill=(0,255,255)); dd.text(P(X0+.2,t+.8),str(t),fill=(0,255,255))
im.save('scripts/ws365/overlay365b.png')
