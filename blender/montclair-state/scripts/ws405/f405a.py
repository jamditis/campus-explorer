# ws405 f405a: Life Hall north pavilion as a free-standing square hip (2020 ortho: tile on all four sides around a flat top).
# The pavilion square (outline corners NW, NE, SW from the ws402-ws404 roof outline; SE completes the square) gets four clean tile faces at the
# ws402 pitch K from an eave at Z0 on every side up to a crease at ZC (inset WP), and a flat membrane top. On the south and east sides the
# main flat roof (ZT) stays and the new faces rise out of it along a straight line (old faces cut there with vertical bisect planes).
# Old roof faces inside the square that sit at or below the new surface are removed (no z-fighting on the north and west faces).
# Tile mask: the north pavilion mask becomes the square (4 half-planes, 0.4 m outside the eave). Caps: pieces inside the square replaced by
# barrel caps on the 4 hips and 4 crease edges (same piece size as ws404, UNVERIFIED).
import bpy, bmesh, json, math, os, random
from mathutils import Vector
K=0.7048446434468482; Z0=145.37396240234375; ZT=147.7416229248047; W=(ZT-Z0)/K
WP=float(os.environ.get('WP','5.5')); ZC=Z0+K*WP
U=Vector((0.9777832367586061,-0.20961856290382183,0)); V=Vector((0.20961856290382183,0.9777832367586061,0))
def w(u,v): return U*u+V*v
def uv(p): return (p.x*U.x+p.y*U.y, p.x*V.x+p.y*V.y)
NW=w(-7.92,106.88); NE=w(11.21,106.02); SW=w(-8.4,88.35); SE=NE+SW-NW
C=[SW,SE,NE,NW]  # CCW
E=[]
for k in range(4):
    a=C[k]; b=C[(k+1)%4]; t=(b-a).normalized(); n=Vector((-t.y,t.x,0)); E.append((a,n))   # n points inward
def dmin(p): return min((p-a).dot(n) for a,n in E)
def newz(p): return Z0+K*min(max(dmin(p),0.0),WP)
def inset(d):
    out=[]
    for k in range(4):
        a1,n1=E[k-1]; a2,n2=E[k]
        # solve n1.x*x+n1.y*y = n1.a1+d ; n2 likewise
        A=n1.x*n2.y-n1.y*n2.x; c1=n1.dot(a1)+d; c2=n2.dot(a2)+d
        out.append(Vector(((c1*n2.y-c2*n1.y)/A,(n1.x*c2-n2.x*c1)/A,0)))
    return out  # out[k] = corner C[k]
IN=inset(WP); IW=inset(W)
print('F405 square uv',[tuple(round(x,2) for x in uv(c)) for c in C],'crease uv',[tuple(round(x,2) for x in uv(c)) for c in IN],'ZC %.2f'%ZC)
ob=bpy.data.objects['Life Hall roof (LiDAR)']; me=ob.data; assert me.users==1 and ob.matrix_world.is_identity
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
def inside(p,m=0.0): return dmin(p)>-m
for k in range(4):
    a,n=E[k]; co=IW[k]
    bm.faces.ensure_lookup_table()
    near=[f for f in bm.faces if f.material_index==0 and inside(f.calc_center_median(),1.5)]
    ev=set(); vv=set()
    for f in near: ev.update(f.edges); vv.update(f.verts)
    print('F405 bisect',k,len(near),flush=True)
    bmesh.ops.bisect_plane(bm,geom=near+list(ev)+list(vv),plane_co=co,plane_no=n)
bm.faces.ensure_lookup_table()
drop=[]; kept_ring=0
for f in bm.faces:
    if f.material_index!=0: continue
    c=f.calc_center_median()
    if not inside(c,0.0): continue
    flat=all(abs(v.co.z-ZT)<0.03 for v in f.verts)
    above=all(v.co.z-newz(v.co)>-0.02 for v in f.verts)
    dzs=[v.co.z-newz(v.co) for v in f.verts]; side=min(range(4),key=lambda k:(c-E[k][0]).dot(E[k][1]))
    if flat and above and dmin(c)<W: kept_ring+=1   # main flat roof over the low part of the S/E faces
    elif side in (0,1) and dmin(c)<W and max(dzs)>0.03 and not all(abs(x)<0.06 for x in dzs): kept_ring+=1   # main roof band faces that meet the S/E faces in a valley
    else: drop.append(f)
# vert template for attributes (roofc etc.): nearest old flat-top vertex
print('F405 drop',len(drop),kept_ring,flush=True)
bmesh.ops.delete(bm,geom=drop,context='FACES')
def nv(p,z):
    v=bm.verts.new((p.x,p.y,z))
    if tv:
        for coll in (bm.verts.layers.float_color,bm.verts.layers.color,bm.verts.layers.float,bm.verts.layers.int,bm.verts.layers.float_vector):
            for lay in coll.values():
                try: v[lay]=tv[lay]
                except Exception as ex: print('F405 layer skip',lay.name,ex)
    return v
print('F405 deleted',flush=True)
bm.verts.ensure_lookup_table()
tmpl=[v for v in bm.verts if v.is_valid and abs(v.co.z-ZT)<0.01 and not inside(v.co,1.0) and dmin(v.co)>-6]
tv=tmpl[0] if tmpl else None
tf=[f for f in bm.faces if f.is_valid and f.material_index==0 and tv in f.verts][0]
print('F405 tmpl',len(tmpl),flush=True)
FL=[]
for coll in (bm.faces.layers.float,bm.faces.layers.int,bm.faces.layers.float_color,bm.faces.layers.color):
    for lay in coll.values(): FL.append((lay.name,coll,tf[lay]))
print('F405 face layers',[x[0] for x in FL],flush=True)
lo=[nv(c,Z0) for c in C]; hi=[nv(c,ZC) for c in IN]
nf=[]
for k in range(4):
    j=(k+1)%4
    f=bm.faces.new((lo[k],lo[j],hi[j],hi[k])); nf.append(f)
nf.append(bm.faces.new(hi))
for f in nf:
    f.material_index=0; f.smooth=False
    for nm,coll,val in FL: f[coll[nm]]=val
print('F405 faces made',flush=True)
bm.normal_update()
for f in nf:
    if f.normal.z<0: f.normal_flip()
bm.to_mesh(me); bm.free(); me.update()
print('F405 dropped',len(drop),'kept ring faces above',kept_ring,'new faces',len(nf))
# shader: north mask = square (4 half-planes in u,v, 0.4 m outside the eave)
nt=bpy.data.materials['Roof_tile_or_membrane__life_ws401'].node_tree; N=nt.nodes; L=nt.links
def math_(name,op,a=None,b=None):
    n=N.new('ShaderNodeMath'); n.name=name; n.operation=op
    for k,x in enumerate((a,b)):
        if isinstance(x,(int,float)): n.inputs[k].default_value=x
        elif x is not None: L.new(x,n.inputs[k])
    return n
uo=N['LH401_u'].outputs[0]; vo=N['LH401_v'].outputs[0]; prev=None
for k,(a,n) in enumerate(E):
    nu=n.x*U.x+n.y*U.y; nvv=n.x*V.x+n.y*V.y; c=nu*(a.x*U.x+a.y*U.y)+nvv*(a.x*V.x+a.y*V.y)-0.4
    s=math_('LH405_e%d_s'%k,'ADD',math_('LH405_e%d_au'%k,'MULTIPLY',uo,nu).outputs[0],math_('LH405_e%d_bv'%k,'MULTIPLY',vo,nvv).outputs[0])
    g=math_('LH405_e%d_gt'%k,'GREATER_THAN',s.outputs[0],c)
    prev=g if prev is None else math_('LH405_m%d'%k,'MULTIPLY',prev.outputs[0],g.outputs[0])
prev.name='LH405_boxN'
L.new(prev.outputs[0],N['LH401_box'].inputs[0])
# caps
co=bpy.data.objects['Life Hall hip + ridge cap tiles']; cm=co.data; assert cm.users==1
CM=co.matrix_world; CMi=CM.inverted()
bm=bmesh.new(); bm.from_mesh(cm); bm.verts.ensure_lookup_table()
TC=bm.faces.layers.float_color.get('tcol'); random.seed(405)
pal=[tuple(fc[TC]) for fc in bm.faces] if TC else []
seen=set(); drop=[]; keep=0
for v0 in bm.verts:
    if v0.index in seen: continue
    comp=[]; st=[v0]; seen.add(v0.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen: seen.add(y.index); st.append(y)
    c=sum((CM@x.co for x in comp),Vector())/len(comp)
    if inside(c,0.6): drop+=comp
    else: keep+=1
nd=len(drop); bmesh.ops.delete(bm,geom=drop,context='VERTS')
up=Vector((0,0,1)); npieces=0
def piece(A,t,s,nr,L0,r0,r1,seg=8):
    global npieces
    ring=[]
    for x,r in ((0,r0),(L0,r1)):
        ring.append([bm.verts.new(CMi@(A+t*x+(s*math.cos(math.pi*j/seg)+nr*math.sin(math.pi*j/seg))*r)) for j in range(seg+1)])
    col=random.choice(pal) if pal else None
    for j in range(seg):
        fc=bm.faces.new((ring[0][j],ring[1][j],ring[1][j+1],ring[0][j+1]))
        if col: fc[TC]=col
    npieces+=1
segs=[('hip',Vector((c.x,c.y,Z0)),Vector((i.x,i.y,ZC))) for c,i in zip(C,IN)]+[('ridge',Vector((IN[k].x,IN[k].y,ZC)),Vector((IN[(k+1)%4].x,IN[(k+1)%4].y,ZC))) for k in range(4)]
for kind,A,B in segs:
    if A.z>B.z: A,B=B,A
    if kind=='hip': A=A-(B-A).normalized()*0.12
    A=A+Vector((0,0,-0.04)); B=B+Vector((0,0,-0.04))
    t=(B-A); Lt=t.length; t.normalize(); s=t.cross(up).normalized(); nr=s.cross(t).normalized()
    if nr.z<0: nr=-nr; s=-s
    k=max(1,round((Lt-0.05)/0.42))
    for i in range(k):
        x0=i*(Lt-0.05)/k
        piece(A+t*x0,t,s,nr,(Lt-0.05)/k+0.06,0.125,0.105)
bm.normal_update(); bm.to_mesh(cm); bm.free(); cm.update()
for p in cm.polygons: p.use_smooth=True
ob['mx_note_ws405']='N pavilion free-standing square hip: crease inset %.2f m at z %.2f, 4 tile faces + flat top; S/E faces rise out of the main flat roof; tile mask = square'%(WP,ZC)
co['mx_note_ws405']='N pavilion caps rebuilt: dropped %d verts, kept %d pieces elsewhere, added %d barrel pieces (4 hips, 4 crease edges)'%(nd,keep,npieces)
print('F405',ob['mx_note_ws405'],'|',co['mx_note_ws405'])
