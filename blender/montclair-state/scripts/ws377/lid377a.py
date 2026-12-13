# ws377: 2017 LiDAR (B17_J5D6) rows v 8..24 over the CCIS high block well, CCIS bay frame; '.'=153.8-154.4, '#'>=156.2, 'o' between, ' ' none
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937
O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
P=[]
with laspy.open('north/data/USGS_LPC_NJ_NW_New_Jersey_6_County_Lidar_2017_B17_J5D6.laz') as rd:
  for ch in rd.chunk_iterator(2_000_000):
    x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F
    m=(x>-30)&(x<45)&(y>180)&(y<260)
    if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P); q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]; c=P[:,3]
k=~np.isin(c,[2,3,4,5,7]); u,v,z=u[k],v[k],z[k]
us=np.arange(-2,14.01,0.5)
print('    '+''.join(str(int(abs(a))%10) if a==int(a) else ' ' for a in us))
for vv in np.arange(6,25,1.0):
    r=''
    for uu in us:
        s=(abs(u-uu)<0.25)&(abs(v-vv)<0.5)
        if not s.sum(): r+=' '; continue
        zz=np.percentile(z[s],95); r+='.' if 153.8<zz<154.4 else ('#' if zz>=156.2 else ('o' if zz>154.4 else ','))
    print('%4.0f'%vv+r)
