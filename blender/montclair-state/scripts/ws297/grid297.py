# ws297: 2023 LiDAR (classes 1+2) 0.5 m min-z grid for the Kasser lower plaza / stair / upper plaza (#313). Saves data/ws297_grid.npz
import laspy, numpy as np
OE,ON=575880.0,738340.0; F=1200/3937; X0,X1,Y0,Y1=-200.,-172.,-72.,-56.
P=[]
for fn in ['data/lpc_2023_J5D6.laz','north/data/USGS_LPC_NJ_NE6County_B23_J5D5.laz']:
    with laspy.open(fn) as rd:
        for ch in rd.chunk_iterator(2_000_000):
            x=(np.asarray(ch.x)-OE)*F; y=(np.asarray(ch.y)-ON)*F; m=(x>=X0)&(x<X1)&(y>=Y0)&(y<Y1)
            if m.any(): P.append(np.c_[x[m],y[m],np.asarray(ch.z)[m]*0.3048006096,np.asarray(ch.classification)[m]])
P=np.vstack(P); P=P[np.isin(P[:,3],[1,2])]
S=0.5; nx,ny=int((X1-X0)/S),int((Y1-Y0)/S); g=np.full((ny,nx),np.inf)
ix=((P[:,0]-X0)/S).astype(int).clip(0,nx-1); iy=((P[:,1]-Y0)/S).astype(int).clip(0,ny-1)
np.minimum.at(g,(iy,ix),P[:,2])
print('empty cells',int((~np.isfinite(g)).sum()),'of',g.size)
np.savez('data/ws297_grid.npz',g=g,X0=X0,Y0=Y0,S=S)
