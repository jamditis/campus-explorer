# ws395: 2017 LiDAR (B17_J5D6), CCIS frame, around the salmon roof patch at the W9 corner (u -0.87..0, v 6.9..9.6).
# 0.5 x 0.5 m cells u -5..3, v 3..14: 95th pct z of non-ground returns, and point counts (non-ground / ground).
import laspy, numpy as np, os
OE,ON=575880.0,738340.0; F=1200/3937
O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
P=[]
with laspy.open('/workspace/nj-scenes/montclair-state/north/data/USGS_LPC_NJ_NW_New_Jersey_6_County_Lidar_2017_B17_J5D6.laz') as rd:
  for ch in rd.chunk_iterator(2_000_000):
    x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F
    m=(x>-30)&(x<40)&(y>170)&(y<230)
    if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P)
q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]; c=P[:,3]
sel=(u>-5)&(u<3)&(v>3)&(v<14)
print('pts in window',sel.sum(),'classes',{int(k):int(((c==k)&sel).sum()) for k in np.unique(c[sel])})
us=np.arange(-4.75,3,0.5)
ng=~np.isin(c,[2])
for name in ('Z95 non-ground','count non-ground (z>150)','count all'):
  print('==',name); print('   v   '+' '.join('%6.2f'%a for a in us))
  for vv in np.arange(13.75,3,-0.5):
    r=[]
    for uu in us:
      s=(abs(u-uu)<0.25)&(abs(v-vv)<0.25)
      if name.startswith('Z95'):
        t=s&ng; r.append('%6.2f'%np.percentile(z[t],95) if t.sum() else '     -')
      elif name.startswith('count non'): r.append('%6d'%(s&ng&(z>150)).sum())
      else: r.append('%6d'%s.sum())
    print('%6.2f '%vv+' '.join(r))
# raw points near the patch
t=(u>-2)&(u<0.6)&(v>6)&(v<10.5)&(z>150)
print('== raw points u -2..0.6 v 6..10.5 z>150 (u v z class)')
for i in np.argsort(v[t]): print('%6.2f %6.2f %7.2f %d'%(u[t][i],v[t][i],z[t][i],c[t][i]))
