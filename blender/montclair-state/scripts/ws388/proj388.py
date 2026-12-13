import numpy as np, sys
O=np.array([5.04,191.07]); U=np.array([0.9188,-0.3947]); V=np.array([0.3947,0.9188])
def W(u,v,z): p=O+U*u+V*v; return np.array([p[0],p[1],z])
def proj(cam,P,W_=704,H=396,sens=36):
    C=np.array(cam[:3]);T=np.array(cam[3:6]);f=cam[6]
    fwd=(T-C)/np.linalg.norm(T-C); r=np.cross(fwd,[0,0,1]); r/=np.linalg.norm(r); up=np.cross(r,fwd)
    d=P-C; x=d@r; y=d@up; z=d@fwd
    sx=f/sens*W_; return (W_/2+x/z*sx, H/2-y/z*sx)
cams={'obl':[6.43,275.37,172.0,22.67,227.03,150.0,30],'close':[24.27,261.17,165.0,26.62,243.84,154.6,35]}
pts={'WS383 NW end u-4.8 v57.6':(-4.8,57.6,154.3),'WS383 E end u3 v57.6':(3,57.6,154.3),'WS383 mid u-1 v56.5':(-1,56.5,154.35),
 'NE corner u18 v57.6':(18,57.6,154.6),'SW wall u-4.8 v23':(-4.8,23,154.3),'NW wall u-4.8 v56.5':(-4.8,56.5,154.3),'W slope mid u-3 v40':(-3,40,155.3),'u3 v50':(3,50,156.3),'u-2 v45 z155':(-2,45,155)}
for c in cams:
    for k,p in pts.items(): print(c,k,'%.0f %.0f'%proj(cams[c],W(*p)))
