import json,sys,numpy as np
sys.path.insert(0,'../campus-explorer/blender/scripted');import layout,geom
from pathlib import Path
def load(d):
    J=json.load(open(d+'/tiles.json'))['entries'];B=np.fromfile(d+'/tiles.bin','f4').reshape(-1,3,3);return [(e,B[e['offset']:e['offset']+e['tris']]) for e in J]
def top(T,x,y):
    a,b,c=T[:,0],T[:,1],T[:,2];d=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
    with np.errstate(all='ignore'):
        u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/d;v=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/d
    m=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001)&(abs(d)>1e-7)
    return (u*a[:,2]+v*b[:,2]+(1-u-v)*c[:,2])[m].max() if m.any() else np.nan
for d in (sys.argv[2:] if __name__=="__main__" else []):
    E=load(d);me=np.concatenate([t for e,t in E if 'SW_ground_'+sys.argv[1] in e['mesh']]);ot=np.concatenate([t for e,t in E if ('skirt' in e['mesh'] or ('SW_ground' in e['mesh'] and sys.argv[1] not in e['mesh']) or 'edge' in e['mesh'].lower())])
    print(d,{e['mesh'] for e,t in E if 'SW' not in e['mesh']})
    f=layout.load(Path('../campus-explorer/blender/scripted/'+sys.argv[1]))['footprint'];R=[]
    for p in geom.resample(f,1.0,True):
        pass
    n=len(f);area=geom.area(f)
    for i in range(n):
        a,b=f[i],f[(i+1)%n];L=np.hypot(b[0]-a[0],b[1]-a[1]);ux,uy=(b[0]-a[0])/L,(b[1]-a[1])/L
        for q in np.arange(.5,L,1.0):
            x,y=a[0]+ux*q,a[1]+uy*q;o=lambda k:(x+uy*k,y-ux*k)
            R.append((x,y,top(me,*o(-.03)),top(ot,*o(.03)),top(ot,*o(.15))))
    R=np.array(R);s=R[:,2]-R[:,3];print('mine-other: nan in',np.isnan(R[:,2]).sum(),'out',np.isnan(R[:,3]).sum(),'pct',np.nanpercentile(s,[0,5,25,50,75,95,100]).round(3))
    k=np.argsort(-abs(np.nan_to_num(s)))[:8];print(R[k].round(2))
