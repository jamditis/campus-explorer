# ws373: compact view of lid373a points: 1 m cells, max z of class 1/6 points minus 150 (one decimal); '.' none. Columns u -10..22.
import numpy as np
d=np.load('/tmp/ccis_pts373.npz'); u,v,z,c=d['u'],d['v'],d['z'],d['c']
k=np.isin(c,[1,6]); u,v,z,c=u[k],v[k],z[k],c[k]
us=np.arange(-10,23,1.0)
print('v\\u '+''.join('%5d'%a for a in us))
for vv in np.arange(60,15,-1.0):
    r=''
    for uu in us:
        s=(abs(u-uu)<0.5)&(abs(v-vv)<0.5)
        r+= ('%5.1f'%(z[s].max()-150) if s.sum() else '    .')
    print('%3.0f '%vv+r)
# class-6 (building) share east of u 11
s=(u>11)&(u<18)&(v>25)&(v<52); print('u11-18 v25-52: n',s.sum(),'class6',(c[s]==6).sum(),'z pct',np.percentile(z[s],[10,50,90]).round(2))
