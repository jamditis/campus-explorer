# ws370: 2020 ortho resampled in the CCIS bay frame (u right, v up), u -14..12, v 12..62, 16 px/m, grid every 5 m (CCIS north stair tower + west slope south part)
from PIL import Image,ImageDraw
O=(5.04,191.07); U=(0.9188,-0.3947); V=(0.3947,0.9188)
o=Image.open('data/ortho2020.png').convert('RGB'); S=o.size[0]/500
u0,u1,v0,v1,K=-14,12,12,62,16
W,H=(u1-u0)*K,(v1-v0)*K; im=Image.new('RGB',(W,H)); px=im.load(); op=o.load()
for j in range(H):
    v=v1-j/K
    for i in range(W):
        u=u0+i/K; x=O[0]+U[0]*u+V[0]*v; y=O[1]+U[1]*u+V[1]*v
        px[i,j]=op[int((x+250)*S),int((250-y)*S)]
D=ImageDraw.Draw(im)
for t in range(-10,u1,5): D.line([((t-u0)*K,0),((t-u0)*K,H)],fill=(255,255,0)); D.text(((t-u0)*K+2,2),str(t),fill=(255,255,0))
for t in range(15,v1,5): D.line([(0,(v1-t)*K),(W,(v1-t)*K)],fill=(0,255,255)); D.text((2,(v1-t)*K+2),str(t),fill=(0,255,255))
im.save('/tmp/ws370/ortho370.png'); print(o.size,S)
