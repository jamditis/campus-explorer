import json,struct,sys,os,glob
def tris(p):
    b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+n]);A=J.get('accessors',[]);t=d=0
    for m in J.get('meshes',[]):
        for q in m['primitives']:
            if q.get('mode',4)!=4: continue
            d+=1;t+=A[q['indices']]['count']//3 if 'indices' in q else A[q['attributes']['POSITION']]['count']//3
    return t,d,len(b)
for sub in('','lod','lite'):
    R=[]
    S=[{os.path.basename(f):f for f in glob.glob(f'{s}/models/main/{sub}/*.glb')} for s in(sys.argv[1],sys.argv[2])]
    tot=[[0,0,0],[0,0,0]]
    for n in sorted(set(S[0])|set(S[1])):
        v=[tris(x[n]) if n in x else (0,0,0) for x in S]
        for k in(0,1):
            for i in range(3): tot[k][i]+=v[k][i]
        if v[0][:2]!=v[1][:2]: R.append((n,v[1][0]-v[0][0],v[1][1]-v[0][1],v[1][2]-v[0][2]))
    print(sub or 'full','total tris/prims/bytes before',tot[0],'diff',[b-a for a,b in zip(*tot)],len(R),'files');print('  ',sorted(R,key=lambda r:-abs(r[1]))[:9])
for f in('manifest.json','far_trees.bin'): print(f,[os.path.getsize(f'{s}/models/main/{f}') for s in sys.argv[1:3]])
