from PIL import Image,ImageDraw
o=Image.open('data/ortho2020.png');S=o.size[0]/500
X0,X1,Y0,Y1=-200,-150,-75,-25; K=14
im=o.crop((int((X0+250)*S),int((250-Y1)*S),int((X1+250)*S),int((250-Y0)*S))).resize(((X1-X0)*K,(Y1-Y0)*K),Image.LANCZOS)
d=ImageDraw.Draw(im)
P0=(-187.0,-57.87); U=(0.9662,-0.2577); NN=(-0.2577,-0.9662)
W=lambda s,dd:(P0[0]+U[0]*s+NN[0]*dd,P0[1]+U[1]*s+NN[1]*dd)
P=lambda x,y:((x-X0)*K,(Y1-y)*K)
for s in range(-5,40,5): d.line([P(*W(s,-30)),P(*W(s,8))],fill=(255,255,0)); d.text(P(*W(s,6)),'s%d'%s,fill=(255,255,0))
for dd in range(-30,10,4): d.line([P(*W(-5,dd)),P(*W(35,dd))],fill=(255,0,255)); d.text(P(*W(-4,dd)),'d%d'%dd,fill=(255,0,255))
im.save('scripts/ws310/ortho310_grid.jpg')
