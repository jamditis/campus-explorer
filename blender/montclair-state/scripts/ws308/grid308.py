import json,sys
D=json.load(open('plan308.json'))
P0=(-187.0,-57.87);U=(0.9662,-0.2577);N=(-0.2577,-0.9662)
up=[]
for o,m,vs,nz in D:
    if nz>0.5:
        xs=[v[0] for v in vs]; ys=[v[1] for v in vs]
        up.append((min(xs),max(xs),min(ys),max(ys),vs,o))
def inside(x,y,vs):
    c=False; n=len(vs)
    for i in range(n):
        x1,y1=vs[i][0],vs[i][1]; x2,y2=vs[(i+1)%n][0],vs[(i+1)%n][1]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c
def zat(x,y):
    best=None
    for a,b,c,d,vs,o in up:
        if a<=x<=b and c<=y<=d and inside(x,y,vs):
            z=sum(v[2] for v in vs)/len(vs)
            if z<134 and (best is None or z>best[0]): best=(z,o)
    return best
S=range(4,16); Dd=range(-18,-5)
print('d\\s  '+''.join('%5d'%s for s in S))
names={}
for d in Dd:
    row=''
    for s in S:
        x=P0[0]+U[0]*(s+.5)+N[0]*(d+.5); y=P0[1]+U[1]*(s+.5)+N[1]*(d+.5)
        b=zat(x,y)
        if b: k=names.setdefault(b[1],chr(65+len(names)) if len(names)<26 else chr(97+len(names)-26)); row+='%4.1f%s'%(b[0]-100,k)
        else: row+='    -'
    print('%5d '%d+row)
for k,v in names.items(): print(v,k)
