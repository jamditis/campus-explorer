# ws373: CCIS high-block east rebuild step 1 (PLAN.md). Raw 2023 LiDAR (not the roof mesh). NOTE: the box's 2023 J5D6 tile stops at scene y ~204 here, so the CCIS high block (y > 204) comes from the 2017 B17_J5D6 tile in the CCIS bay frame
# (O=(5.04,191.07), U=(0.9188,-0.3947), V=(0.3947,0.9188)). Cells 0.5 m (u) x 1 m (v): P95 z of non-ground, non-veg points; '-' none.
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937
O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
P=[]
for fn in ['data/lpc_2023_J5D6.laz','north/data/USGS_LPC_NJ_NW_New_Jersey_6_County_Lidar_2017_B17_J5D6.laz']:
  with laspy.open(fn) as rd:
    for ch in rd.chunk_iterator(2_000_000):
        x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F
        m=(x>-30)&(x<45)&(y>180)&(y<260)
        if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m],np.full(m.sum(),2017 if '2017' in fn else 2023)])
P=np.vstack(P); q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]; c=P[:,3]
yr=P[:,4]; np.savez('/tmp/ccis_pts373.npz',u=u,v=v,z=z,c=c,yr=yr)
print('2017 pts',(yr==2017).sum(),'2023 pts',(yr==2023).sum())
print('pts',len(z),'classes',dict(zip(*np.unique(c,return_counts=True))))
k=~np.isin(c,[2,3,4,5,7]); u,v,z=u[k],v[k],z[k]
us=np.arange(-8,20.01,0.5)
print('v\\u  '+' '.join('%6.1f'%a for a in us))
for vv in np.arange(20,60.5,1.0):
    r=[]
    for uu in us:
        s=(abs(u-uu)<0.25)&(abs(v-vv)<0.5)
        r.append('%6.2f'%np.percentile(z[s],95) if s.sum() else '   -  ')
    print('%4.0f  '%vv+' '.join(r))
