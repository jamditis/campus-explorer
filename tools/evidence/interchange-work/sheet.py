import sys;from PIL import Image,ImageDraw
out,w,cols=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);I=[]
for p in sys.argv[4:]:
    i=Image.open(p).convert('RGB');i=i.resize((w,round(i.height*w/i.width)));ImageDraw.Draw(i).text((6,6),'/'.join(p.split('/')[-2:]),fill=(255,255,0));I.append(i)
h=max(i.height for i in I);O=Image.new('RGB',(w*cols,h*-(-len(I)//cols)))
for k,i in enumerate(I):O.paste(i,(k%cols*w,k//cols*h))
O.save(out,quality=88)
