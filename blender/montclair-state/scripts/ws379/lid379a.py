# ws379: 2017 LiDAR (B17_J5D6), CCIS bay frame, 95th pct non-ground z per 0.5 m cell, u -5..5, v 46..59 (north hip west of the step)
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
us=np.arange(-5,6.01,0.5)
print('   v  '+' '.join('%6.1f'%a for a in us))
for vv in np.arange(59,45.9,-0.5):
    r=[]
    for uu in us:
        s=(abs(u-uu)<0.25)&(abs(v-vv)<0.25)
        r.append('%6.2f'%np.percentile(z[s],95) if s.sum() else '     -')
    print('%5.1f '%vv+' '.join(r))
