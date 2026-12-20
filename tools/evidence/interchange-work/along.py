# biggest height step along Valley Road, walked every 0.25 m under the bridge, with the clearance to the deck
import seamq as q,numpy as np,math,sys
sys.path.insert(0,'../campus-explorer/blender/scripted');import geom
E=q.load(sys.argv[1]);G=np.concatenate([t for e,t in E if 'SW_ground' in e['mesh']]);D=np.concatenate([t for e,t in E if e['material']=='SW_concrete_bridge'])
P=[(470.5,811.1),(545.6,993.2),(566,1042),(600,1110),(622,1155),(634,1205),(645,1245),(657,1280)]
L=geom.resample([p for p in P],.25);z=[];c=[]
for p in L:
    g=float(q.top(G,p[0],p[1]));z.append(g)
    lo=D[(D[:,:,0].min(1)<=p[0])&(D[:,:,0].max(1)>=p[0])&(D[:,:,1].min(1)<=p[1])&(D[:,:,1].max(1)>=p[1])]
    for t in lo:
        (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=t[:3];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-6: continue
        a=((y1-y2)*(p[0]-x2)+(x2-x1)*(p[1]-y2))/d;b=((y2-y0)*(p[0]-x2)+(x0-x2)*(p[1]-y2))/d
        if a>=0 and b>=0 and a+b<=1: c.append((a*z0+b*z1+(1-a-b)*z2-g,round(p[0]),round(p[1])))
z=np.array(z);d=abs(np.diff(z));i=int(np.nanargmax(d));print('points',len(z),'no ground',int(np.isnan(z).sum()),'max step per .25 m',round(float(d[i]),3),L[i][:2],'z',round(float(z.min()),2),round(float(z.max()),2))
under=[k for k in c if k[0]<7];print('clearance min',min(c),'n',len(c))
