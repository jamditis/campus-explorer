# ws389 lid389b: 2017 LiDAR roof edges of the CCIS high block on all three free sides (bay frame), to compare with the model's
# fascia lines (north v 57.65, east u ~18.10, west u ~-4.8) and test for a consistent offset. Uses /tmp/ws389_pts.npy from lid389a.
import numpy as np
P=np.load('/tmp/ws389_pts.npy'); O=np.array([5.04,191.07]);U=np.array([0.9188,-0.3947]);V=np.array([0.3947,0.9188])
q=P[:,:2]-O; u=q@U; v=q@V; z=P[:,2]; c=P[:,3]
roof=(z>150)&~np.isin(c,[2,3,4,5,7])&(u>-8)&(u<20)&(v>20)&(v<62)
def edge(a,b,lo,hi,sign):
    s=roof&(b>=lo)&(b<hi)
    if not s.any(): return None
    k=np.sort(a[s]); k=k[-3:] if sign>0 else k[:3]
    return '%.2f (3rd %.2f, n %d)'%(k[-1] if sign>0 else k[0], k[0] if sign>0 else k[-1], s.sum())
    if not s.any(): return None
    return (a[s].max() if sign>0 else a[s].min()), s.sum()
print('north edge (max v of roof returns, z>150) per 2 m u strip:')
for u0 in range(-4,17,2): print('  u %3d..%3d -> v %s'%(u0,u0+2,edge(v,u,u0,u0+2,1)))
print('east edge (max u) per 4 m v strip:')
for v0 in range(24,57,4): print('  v %3d..%3d -> u %s'%(v0,v0+4,edge(u,v,v0,v0+4,1)))
print('west edge (min u, roof z>152) per 4 m v strip:')
roof=roof&(z>152)
for v0 in range(24,57,4): print('  v %3d..%3d -> u %s'%(v0,v0+4,edge(u,v,v0,v0+4,-1)))
s=(c==1)&(z>139.8)&(z<142)&(v>58.3)&(v<61)&(u>-6)&(u<6)
print('low class-1 returns N of the wall (v 58.3..61, u -6..6, z 139.8..142):',s.sum(),'z med %.2f'%np.median(z[s]) if s.any() else '')
g=(c==2)&(v>56)&(v<59)&(u>-5)&(u<17)
print('ground returns v 56..59 by 0.25 m v bin:',[(round(b,2),int(((v[g]>=b)&(v[g]<b+0.25)).sum())) for b in np.arange(56,59,0.25)])
