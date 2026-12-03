# ws307 f307b (merge208 CHAIN, after f307a): Cole Hall wing cupolas from Joe's photo 04 (Dec 3 2026,
# refs/joe/04_cupola_tile_roof_joe_20261203.jpg). Photo: a compact OCTAGONAL cupola on the ridge of a long tile roof: a sloped
# reddish tile/shingle skirt with copper hip strips, a short maroon panel stage with urn finials at the corners of its top ledge,
# a narrower maroon belfry with an arched opening on each face between corner pilasters, a deep overhanging cornice with copper
# ball finials at its corners, a green copper dome, a small lantern and a spire.
# Which tower: the central Cole tower (top 157.96) is the big open two-stage bell tower of the Commons photo
# (refs/Cupola_and_bell_tower_College_Hall_...jpg) and stays. The two wing towers (LiDAR tops 155.72 / 155.76, footprint 3.6 m,
# roof ridge ~147.9 around them) were plain boxes with an open belfry and an onion dome; photo 04's form and scale (belfry ~3.5 m
# across at ~0.025 m/px with the lantern top at the LiDAR top) fit them, so both (a symmetric pair) get the photo-04 form.
# UNVERIFIED: which of the two the photo shows (applied to both), all heights/widths (scaled from the photo), opening shapes
# (recessed dark arches, not cut through), face orientation (flats on the building axes, as the old boxes).
import bpy, bmesh, math
from mathutils import Vector
TAG='F307B'; OB=bpy.data.objects
T=OB['TW_Cole_roof_towers_UNVERIFIED']; me=T.data; mw=T.matrix_world
CEN=[(-137.0,-89.4),(-89.1,-101.6)]
bm=bmesh.new(); bm.from_mesh(me)
dead=[v for v in bm.verts if (lambda w: w.z>146.0 and any(abs(w.x-cx)<2.4 and abs(w.y-cy)<2.4 for cx,cy in CEN))(mw@v.co)]
bmesh.ops.delete(bm,geom=dead,context='VERTS'); bm.to_mesh(me); bm.free(); me.update()
print(TAG,'old wing tower verts removed',len(dead))
ms={m.name:i for i,m in enumerate(me.materials)}
M=[me.materials[i] for i in range(len(me.materials))]
I_ST,I_TILE,I_OX,I_CU,I_SH=(ms['TW_Cole_stucco_cream_UNVERIFIED'],ms['TW_Cole_tower_tile_UNVERIFIED'],ms['TW_Cole_oxblood_wood_UNVERIFIED'],
                            ms['TW_Cole_copper_verdigris_UNVERIFIED'],ms['TW_Cole_loggia_shadow_UNVERIFIED'])
col=bpy.data.collections.new('WS307_Cole_wing_cupolas_PHOTO04_JOE20261203'); bpy.context.scene.collection.children.link(col)
K=1/math.cos(math.pi/8)  # across-flats -> circumradius*2 factor
def ring(b,c,af,z,rot=math.pi/8,n=8):
    R=af/2*K if n==8 else af/2
    return [b.verts.new((c[0]+R*math.cos(rot+2*math.pi*k/n),c[1]+R*math.sin(rot+2*math.pi*k/n),z)) for k in range(n)]
def loft(b,rs,mi,cap0=True,cap1=True):
    for ra,rb in zip(rs,rs[1:]):
        n=len(ra)
        for k in range(n): b.faces.new((ra[k],ra[(k+1)%n],rb[(k+1)%n],rb[k])).material_index=mi
    if cap0: b.faces.new(rs[0][::-1]).material_index=mi
    if cap1: b.faces.new(rs[-1]).material_index=mi
def prism(b,c,af0,af1,z0,z1,mi,**kw): loft(b,[ring(b,c,af0,z0,**kw),ring(b,c,af1,z1,**kw)],mi)
def sphere(b,c,rad,z,mi,seg=10,rings=6):
    rs=[]
    for i in range(1,rings):
        t=math.pi*i/rings; rs.append(ring(b,c,2*rad*math.sin(t),z+rad*math.cos(t),n=seg,rot=0))
    top=b.verts.new((c[0],c[1],z+rad)); bot=b.verts.new((c[0],c[1],z-rad))
    loft(b,rs,mi,False,False)
    for k in range(seg):
        b.faces.new((top,rs[0][k],rs[0][(k+1)%seg])).material_index=mi; b.faces.new((bot,rs[-1][(k+1)%seg],rs[-1][k])).material_index=mi
def facebox(b,c,ang,rin,w,z0,z1,dep,mi):  # a box on the face whose outward normal is at angle ang, outer face at radius rin
    n=Vector((math.cos(ang),math.sin(ang),0)); t=Vector((-n.y,n.x,0)); C=Vector((c[0],c[1],0))
    vs=[]
    for z in (z0,z1):
        for r_ in (rin-dep,rin):
            for s in (-w/2,w/2): vs.append(b.verts.new(C+n*r_+t*s+Vector((0,0,z))))
    for fi in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): b.faces.new([vs[i] for i in fi]).material_index=mi
for j,c in enumerate(CEN):
    b=bmesh.new()
    # skirt (buried into the roof below the ridge), copper hip strips
    ZS0,ZS1=146.3,149.83; prism(b,c,6.55,5.0,ZS0,ZS1,I_OX)  # photo: skirt reads maroon-brown like the wood (Commons bell-tower base is maroon too)
    for k in range(8):
        a=math.pi/8+2*math.pi*k/8; p0=Vector((c[0]+6.57/2*K*math.cos(a),c[1]+6.57/2*K*math.sin(a),ZS0)); p1=Vector((c[0]+5.02/2*K*math.cos(a),c[1]+5.02/2*K*math.sin(a),ZS1))
        d=(p1-p0).normalized(); sd=Vector((-math.sin(a),math.cos(a),0))*0.06
        vs=[b.verts.new(p) for p in (p0-sd,p0+sd,p1+sd,p1-sd)]; b.faces.new(vs).material_index=I_CU
        vs2=[b.verts.new(p+Vector((math.cos(a),math.sin(a),0))*0.04) for p in (p0-sd,p0+sd,p1+sd,p1-sd)]; b.faces.new(vs2).material_index=I_CU
    # panel stage + top ledge
    prism(b,c,5.0,5.0,ZS1,150.85,I_OX); prism(b,c,5.25,5.25,150.85,150.98,I_OX)
    for k in range(8):  # recessed panel lines on the stage
        a=2*math.pi*k/8; facebox(b,c,a,2.5+0.03,1.2,150.05,150.65,0.06,I_OX)  # raised plain panels (photo: no dark openings here)
    # urn finials at the ledge corners
    for k in range(8):
        a=math.pi/8+2*math.pi*k/8; R=4.95/2*K; q=(c[0]+R*math.cos(a)*0.97,c[1]+R*math.sin(a)*0.97)
        prism(b,q,0.18,0.18,150.98,151.12,I_OX,n=8); sphere(b,q,0.14,151.25,I_OX,seg=8,rings=5); prism(b,q,0.05,0.01,151.37,151.58,I_OX)
    # belfry with corner pilasters and recessed arched openings
    ZB0,ZB1=150.98,153.30; prism(b,c,3.4,3.4,ZB0,ZB1,I_OX)
    for k in range(8):
        a=math.pi/8+2*math.pi*k/8; R=3.4/2*K; q=(c[0]+R*math.cos(a),c[1]+R*math.sin(a)); prism(b,q,0.30,0.30,ZB0,ZB1,I_OX,n=8)
    for k in range(8):
        a=2*math.pi*k/8; w=0.85
        facebox(b,c,a,1.7+0.01,w,151.25,152.65,0.25,I_SH)
        # arch head: stepped half-disc of dark panels
        for i in range(4):
            hh=0.42*math.sin(math.pi*(i+1)/9*2.2) if False else None
        for i,(ww,zz) in enumerate(((0.80,152.75),(0.68,152.85),(0.48,152.93),(0.24,152.98))):
            facebox(b,c,a,1.7+0.01,ww,152.65 if i==0 else zz-0.10,zz,0.25,I_SH)
    # cornice (overhang)
    prism(b,c,3.6,4.7,153.30,153.62,I_OX); prism(b,c,4.7,4.7,153.62,153.80,I_OX)
    for k in range(8):
        a=math.pi/8+2*math.pi*k/8; R=4.55/2*K; q=(c[0]+R*math.cos(a),c[1]+R*math.sin(a)); sphere(b,q,0.12,153.92,I_CU,seg=8,rings=5)
    # drum, dome, lantern, spire
    prism(b,c,2.9,2.9,153.80,153.95,I_CU)
    rs=[]
    for i in range(0,7):
        t=math.pi/2*i/6; rs.append(ring(b,c,2.8*math.cos(t)+0.0001,153.95+0.95*math.sin(t),n=16,rot=0))
    loft(b,rs,I_CU,False,True)
    prism(b,c,0.55,0.45,154.85,155.25,I_CU,n=8); sphere(b,c,0.22,155.40,I_CU,seg=8,rings=5)
    prism(b,c,0.20,0.10,155.55,155.75,I_CU,n=8); prism(b,c,0.07,0.02,155.75,156.70,I_CU,n=6)
    bmesh.ops.recalc_face_normals(b,faces=b.faces)
    nm='WS307_Cole_wing_cupola_%s_octagonal_PHOTO04_JOE20261203_UNVERIFIED_dims'%('W' if j==0 else 'E')
    m2=bpy.data.meshes.new(nm); b.to_mesh(m2); b.free()
    for m in M: m2.materials.append(m)
    o=bpy.data.objects.new(nm,m2); col.objects.link(o); o['source']='Joe photo 04 2026-12-03 (Cole Hall wing cupola); ws307 f307b'
    print(TAG,nm,'faces',len(m2.polygons))
bpy.context.view_layer.update()
