# ws345 f345a: Cole court planting (WS339_Cole_court_low_plants_rows_UNVERIFIED, 784 plants + 3136 leaf clumps) is too even
# and fills the bed edge to edge. ws335 drone ref A reads as a striped mass planting on a dark mulch base, so: (1) every plant
# narrowed across its row to 0.82 so a thin mulch line shows between rows; four rows narrowed to 0.6 for wider soil lines;
# (2) ~5% of inner plants removed (with their clumps) for a few gaps; (3) row-edge plants (row ends and the outer rows)
# scaled to 0.8 about their base so the bed edge is softer. Row pattern/species UNVERIFIED.
import bpy, bmesh, random, math
from mathutils import Vector
TAG='F345A'; random.seed(345); OB=bpy.data.objects
o=OB['WS339_Cole_court_low_plants_rows_UNVERIFIED']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
seen=set(); isl=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; grp=[]; seen.add(f.index)
    while st:
        g=st.pop(); grp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    isl.append(grp)
plants=[g for g in isl if min(f.index for f in g)<62720]; clumps=[g for g in isl if min(f.index for f in g)>=62720]
print(TAG,'plants',len(plants),'clumps',len(clumps),flush=True)
def cen(g):
    vs={v for f in g for v in f.verts}; c=sum((v.co for v in vs),Vector())/len(vs); return vs,c
P=[]
for g in plants:
    vs,c=cen(g); P.append({'vs':vs,'c':c,'zmin':min(v.co.z for v in vs),'cl':[]})
for g in clumps:
    vs,c=cen(g); k=min(range(len(P)),key=lambda i:(P[i]['c'].xy-c.xy).length_squared); P[k]['cl'].append(vs)
print(TAG,'clumps per plant',sorted(set(len(p['cl']) for p in P)),flush=True)
a=math.atan2(P[27]['c'].y-P[0]['c'].y,P[27]['c'].x-P[0]['c'].x); U=Vector((math.cos(a),math.sin(a))); N=Vector((-U.y,U.x))
print(TAG,'row angle deg',round(math.degrees(a),2),flush=True)
# rows by perpendicular coordinate
pp=sorted(range(len(P)),key=lambda i:P[i]['c'].xy.dot(N))
rows=[]; last=None
for i in pp:
    q=P[i]['c'].xy.dot(N)
    if last is None or q-last>0.18: rows.append([])
    rows[-1].append(i); last=q
print(TAG,'rows',len(rows),'sizes',sorted(set(len(r) for r in rows)),flush=True)
nr=len(rows); wide=set(random.sample(range(3,nr-3),4)); print(TAG,'wide soil rows',sorted(wide),flush=True)
dele=[]; edge=0; nrw=0
for ri,r in enumerate(rows):
    r.sort(key=lambda i:P[i]['c'].xy.dot(U))
    for j,i in enumerate(r):
        p=P[i]; isedge = ri in (0,nr-1) or j in (0,len(r)-1)
        if not isedge and random.random()<0.05: dele.append(i); continue
        sx = 0.6 if ri in wide else 0.82
        s = 0.8 if isedge else 1.0
        c=p['c']
        for vs in [p['vs']]+p['cl']:
            for v in vs:
                d=v.co.xy-c.xy; du=d.dot(U)*s; dn=d.dot(N)*s*sx
                xy=c.xy+U*du+N*dn
                v.co=Vector((xy.x,xy.y,p['zmin']+(v.co.z-p['zmin'])*s))
        edge+=isedge
dv=set()
for i in dele:
    dv|=P[i]['vs']
    for vs in P[i]['cl']: dv|=vs
bmesh.ops.delete(bm,geom=list(dv),context='VERTS')
bm.to_mesh(me); bm.free(); me.update()
print(TAG,'deleted plants',len(dele),'edge plants scaled',edge,'verts',len(me.vertices),'faces',len(me.polygons),flush=True)
