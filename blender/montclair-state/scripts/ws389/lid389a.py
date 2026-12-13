# ws389: 2017 LiDAR (B17_J5D6), CCIS bay frame: where does the high block end to the north? 0.5 m cells, u -6..19, v 50..62.
# Per cell: 95th pct z of all non-veg returns, and counts of ground (class 2) vs building/unclassified returns.
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937
O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
P=[]
with laspy.open('north/data/USGS_LPC_NJ_NW_New_Jersey_6_County_Lidar_2017_B17_J5D6.laz') as rd:
  for ch in rd.chunk_iterator(2_000_000):
    x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F
    m=(x>-40)&(x<60)&(y>180)&(y<280)
    if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m],np.asarray(ch.return_number)[m],np.asarray(ch.number_of_returns)[m]])
P=np.vstack(P); np.save('/tmp/ws389_pts.npy',P)
q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]; c=P[:,3]
print('classes',{int(k):int((c==k).sum()) for k in np.unique(c)})
us=np.arange(-6,19.01,1.0)
for name,sel in (('Z95 nonveg/nonground',~np.isin(c,[2,3,4,5,7])),('Zmax all',np.ones(len(c),bool)),('ground count',c==2)):
  print('==',name); print('   v  '+' '.join('%6.1f'%a for a in us))
  for vv in np.arange(62,49.9,-0.5):
    r=[]
    for uu in us:
        s=sel&(abs(u-uu)<0.5)&(abs(v-vv)<0.25)
        if name=='ground count': r.append('%6d'%s.sum())
        elif name=='Zmax all': r.append('%6.2f'%z[s].max() if s.sum() else '     -')
        else: r.append('%6.2f'%np.percentile(z[s],95) if s.sum() else '     -')
    print('%5.1f '%vv+' '.join(r))
