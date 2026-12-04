# ws311: 2023 LiDAR (non-veg) in the SC Annex channel frame: max and min z per cell, s along the sunken walk (ESE), d to the N
import laspy, numpy as np, sys, json
OE,ON=575880.0,738340.0; F=1200/3937
P0=np.array([-12.0,266.0]); U=np.array([0.913,-0.409]); N=np.array([0.409,0.913])
X0,X1,Y0,Y1=-30.,45.,235.,290.
P=[]
for fn in ['data/lpc_2023_J5D6.laz','north/data/USGS_LPC_NJ_NE6County_B23_J5D5.laz']:
    with laspy.open(fn) as rd:
        for ch in rd.chunk_iterator(2_000_000):
            x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F; m=(x>=X0)&(x<X1)&(y>=Y0)&(y<Y1)
            if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P); P=P[~np.isin(P[:,3],[3,4,5,7])]
np.save('/tmp/las311.npy',P)
q=P[:,:2]-P0; s=q@U; d=q@N
S0,S1,D0,D1,C=-6,38,-8,10,1.0
ns,nd=int((S1-S0)/C),int((D1-D0)/C)
for nm,init,fn in (('MAX',-np.inf,np.maximum),('MIN',np.inf,np.minimum)):
    g=np.full((nd,ns),init); m=(s>=S0)&(s<S1)&(d>=D0)&(d<D1)
    fn.at(g,(((d[m]-D0)/C).astype(int),((s[m]-S0)/C).astype(int)),P[m,2])
    print(nm,'d\\s '+''.join('%5d'%(S0+i*C) for i in range(ns)))
    for k in range(nd-1,-1,-1): print('%5.0f '%(D0+k*C)+''.join(('%5.1f'%(v-100) if np.isfinite(v) else '    -') for v in g[k]))
