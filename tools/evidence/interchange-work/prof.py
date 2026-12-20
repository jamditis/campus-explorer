import osmq,numpy as np,sys
from scipy.spatial import cKDTree
z=np.load('../data/us46/lidar.npz');p=z['pts'];c=p[:,3].astype(int)
print('classes',{int(k):int((c==k).sum()) for k in np.unique(c)})
g=p[c==2];T=cKDTree(g[:,:2]);br=p[(c==17)|(c==1)];B=cKDTree(br[:,:2]) if len(br) else None
def gz(x,y,r=1.5):
    i=T.query_ball_point((x,y),r);return (np.median(g[i,2]) if len(i)>2 else np.nan)
def top(x,y,r=1.0):
    i=B.query_ball_point((x,y),r);return (np.percentile(br[i,2],50) if len(i)>3 else np.nan)
if __name__=='__main__':
  W={i%100000:(t,q) for i,t,q in osmq.ways()}
  for k in map(int,sys.argv[1:]):
    t,q=W[k];q=np.array(q);d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    print(k,t.get('highway'),t.get('lanes'),'len',round(d[-1]));S=np.arange(0,d[-1]+1,20.)
    print('  ',' '.join('(%d,%d)%.1f/%.1f'%(x,y,gz(x,y),top(x,y)) for x,y in zip(np.interp(S,d,q[:,0]),np.interp(S,d,q[:,1]))))
