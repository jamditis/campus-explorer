# ws396: 2017 LiDAR (B17_J5D6), CCIS frame: south edge of the high block roof. Per 1 m u bin (u -2..20): lowest v with a return z>150
# (roof edge) and highest v with a return z in 145..147 (link roof end); plus the raw returns near the edge for 3 bins.
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937
O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
P=[]
with laspy.open('/workspace/nj-scenes/montclair-state/north/data/USGS_LPC_NJ_NW_New_Jersey_6_County_Lidar_2017_B17_J5D6.laz') as rd:
  for ch in rd.chunk_iterator(2_000_000):
    x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F
    m=(x>-10)&(x<50)&(y>170)&(y<230)
    if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m],np.asarray(ch.return_number)[m]])
P=np.vstack(P); q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]
print('pts',len(P))
for u0 in range(-2,20):
  s=(u>=u0)&(u<u0+1)&(v>3)&(v<13)
  r=s&(z>150); l=s&(z>145)&(z<147)
  vr=np.sort(v[r])[:3] if r.sum() else []; lv=np.sort(v[l])[-3:] if l.sum() else []
  zr=z[r][np.argsort(v[r])[:3]] if r.sum() else []
  print('LID396A u %3d..%3d  roof(z>150) lowest v %s z %s | link(145-147) highest v %s n_link %d'%(u0,u0+1,np.round(vr,2),np.round(zr,2),np.round(lv,2),l.sum()))
t=(u>2)&(u<4)&(v>7)&(v<9.2)
print('raw u2..4 v7..9.2 (u v z cls ret)')
for i in np.argsort(v[t]): print('  %5.2f %5.2f %7.2f %d %d'%(u[t][i],v[t][i],z[t][i],P[t][i][3],P[t][i][4]))
