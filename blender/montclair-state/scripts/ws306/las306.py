# ws306 (from ws297 las297): 2023 LiDAR ground/surface heights around the Kasser plaza stub stair (#313), 0.5 m grid, min z per cell (all classes except vegetation)
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937; X0,X1,Y0,Y1=-214.,-176.,-76.,-50.
P=[]
for fn in ['data/lpc_2023_J5D6.laz','north/data/USGS_LPC_NJ_NE6County_B23_J5D5.laz']:
    with laspy.open(fn) as rd:
        for ch in rd.chunk_iterator(2_000_000):
            x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F; m=(x>=X0)&(x<X1)&(y>=Y0)&(y<Y1)
            if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P); print('pts',len(P),'classes',dict(zip(*np.unique(P[:,3],return_counts=True))))
P=P[~np.isin(P[:,3],[3,4,5,7])]
S=1.0; nx,ny=int((X1-X0)/S),int((Y1-Y0)/S); g=np.full((ny,nx),np.inf)
ix=((P[:,0]-X0)/S).astype(int).clip(0,nx-1); iy=((P[:,1]-Y0)/S).astype(int).clip(0,ny-1)
np.minimum.at(g,(iy,ix),P[:,2])
print('      '+''.join('%5d'%(X0+i*S) for i in range(0,nx,1)))
for yy in range(ny-1,-1,-1): print('%5.0f '%(Y0+yy*S)+''.join(('%5.1f'%(v-100) if np.isfinite(v) else '    -') for v in g[yy]))
