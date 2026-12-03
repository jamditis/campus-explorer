# ws309: 2023 LiDAR DSM (max z, non-veg) in the Kasser facade frame, 2 m cells, s -32..20, d -24..12
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937
P0=np.array([-187.0,-57.87]);U=np.array([0.9662,-0.2577]);N=np.array([-0.2577,-0.9662])
X0,X1,Y0,Y1=-225.,-150.,-85.,-25.
P=[]
for fn in ['data/lpc_2023_J5D6.laz','north/data/USGS_LPC_NJ_NE6County_B23_J5D5.laz']:
    with laspy.open(fn) as rd:
        for ch in rd.chunk_iterator(2_000_000):
            x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F; m=(x>=X0)&(x<X1)&(y>=Y0)&(y<Y1)
            if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P); P=P[~np.isin(P[:,3],[3,4,5,7])]
q=P[:,:2]-P0; s=q@U; d=q@N
import sys; S0,S1,D0,D1,C=[float(a) for a in sys.argv[1:6]]
ns,nd=int((S1-S0)/C),int((D1-D0)/C); g=np.full((nd,ns),-np.inf)
m=(s>=S0)&(s<S1)&(d>=D0)&(d<D1)
np.maximum.at(g,(((d[m]-D0)/C).astype(int),((s[m]-S0)/C).astype(int)),P[m,2])
FMT=sys.argv[6] if len(sys.argv)>6 else '%4.0f'
print('d\\s '+''.join('%4d'%(S0+i*C) for i in range(ns)))
for k in range(nd): print('%4.0f '%(D0+k*C)+''.join((FMT%(v-100) if np.isfinite(v) else '   -') for v in g[k]))
