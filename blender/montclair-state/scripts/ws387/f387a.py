# ws387 f387a: close the open lower end of the CCIS high block NE hip ridge cap (WS381). insp387a.out: from the NE close-up camera
# (ws384/ws386 V4) a ray at the corner apex hits the INSIDE of the half-round cap (WS381 face 138, back face) at u 18.01 v 57.38
# z 154.78: the dark slot seen at the NE corner in renders/test 20261213-0838 and wip 0851 is the hollow cap end, which reads bigger
# since ws386 moved the cap onto the deeper corner. Fix: fill the cap's end ring (boundary vertices nearest the corner) with one
# D-shaped end plate in the cap's own tile material, like a closed hip end tile. Also lists other CCIS cap objects' open ends.
# UNVERIFIED: no photo of this hip end; closed ends are the usual finish for half-round hip tiles.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for ob in bpy.data.objects:
    if ob.type=='MESH' and 'CCIS' in ob.name and ('cap' in ob.name.lower()): print('F387A capobj',ob.name,len(ob.data.vertices),flush=True)
def close_end(name,cu,cv,band=0.12,dry=False):
    ob=bpy.data.objects[name]; mw=ob.matrix_world; me=ob.data
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bverts=set()
    for e in bm.edges:
        if e.is_boundary: bverts.update(e.verts)
    def dist(vt):
        u,v,z=uvz(mw@vt.co); return math.hypot(u-cu,v-cv)
    dmin=min(dist(x) for x in bverts)
    ring=[x for x in bverts if dist(x)<dmin+band]
    # keep only ring verts connected by boundary edges to each other
    rs=set(ring); edges=[e for e in bm.edges if e.is_boundary and e.verts[0] in rs and e.verts[1] in rs]
    print('F387A %s boundary %d dmin %.3f ring %d ringedges %d'%(name[:40],len(bverts),dmin,len(ring),len(edges)),flush=True)
    for x in sorted(ring,key=lambda x: (mw@x.co).z):
        u,v,z=uvz(mw@x.co); print('F387A  ring u %.3f v %.3f z %.3f'%(u,v,z),flush=True)
    if dry or len(ring)<3: bm.free(); return
    # order ring: walk the boundary edges (open arc); fill as one ngon
    adj={x:[] for x in ring}
    for e in edges: a,b=e.verts; adj[a].append(b); adj[b].append(a)
    ends=[x for x in ring if len(adj[x])==1]
    start=ends[0] if ends else ring[0]; order=[start]; prev=None
    while True:
        nx=[y for y in adj[order[-1]] if y is not prev and y not in order]
        if not nx: break
        prev=order[-1]; order.append(nx[0])
    if len(order)!=len(ring): print('F387A ring walk incomplete %d/%d'%(len(order),len(ring)),flush=True); bm.free(); raise SystemExit(1)
    mat=None
    for f in order[0].link_faces: mat=f.material_index; break
    f=bm.faces.new(order); f.material_index=mat; f.smooth=False
    bmesh.ops.recalc_face_normals(bm,faces=[f])
    # end plate normal should face away from the hip (outward toward the corner)
    c=f.calc_center_median(); cu_,cv_,_=uvz(mw@c)
    n=(mw.to_3x3()@f.normal); out=Vector((cu-0,0,0))
    nu=n.dot(U); nv=n.dot(V)
    if nu*(cu-cu_+0.5)+nv*(cv-cv_+0.5)<0 and False: f.normal_flip()
    print('F387A %s end plate %d verts mat %d normal uv %.2f %.2f'%(name[:40],len(order),mat,nu,nv),flush=True)
    bm.to_mesh(me); bm.free(); me.update()
# insp via dry run (BAND=0.6 DRY=1): the cap END is already closed (D-shaped end face); the only boundary near the corner is the
# bottom chord (u 17.92 v 57.49 / u 18.12 v 57.25, z ~154.68). The cap is a half-round shell with an OPEN BOTTOM (48 boundary
# verts = its two long bottom edges and the end chords), and its lower end sits ~0.15-0.2 m above the tile at the moved corner,
# so the camera looks up into the hollow shell. Fix: fill the bottom opening with a plate (tile material, facing down).
def close_bottom(name):
    ob=bpy.data.objects[name]; me=ob.data
    bm=bmesh.new(); bm.from_mesh(me)
    nb=[e for e in bm.edges if e.is_boundary]
    mi=None
    for e in nb:
        for f in e.link_faces: mi=f.material_index; break
        if mi is not None: break
    r=bmesh.ops.holes_fill(bm,edges=nb,sides=0)
    new=r['faces']
    t=bmesh.ops.triangulate(bm,faces=new,quad_method='BEAUTY',ngon_method='BEAUTY')
    tris=t['faces']; fl=0
    for f in tris:
        f.material_index=mi; f.smooth=False
        if f.normal.z>0: f.normal_flip(); fl+=1
    print('F387A %s holes filled %d -> tris %d flipped %d mat %d boundary now %d'%(name[:40],len(new),len(tris),fl,mi,sum(1 for e in bm.edges if e.is_boundary)),flush=True)
    bm.to_mesh(me); bm.free(); me.update()
close_bottom('WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED')
