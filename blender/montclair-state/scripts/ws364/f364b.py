# ws364 f364b: CCIS north wing east facade (QE_CCIS_drape_cover_wall_east, s -3.59..32.37 from the bay, top z 154.02) had no eave at all:
# the wall stopped flat against the sky at eye level, and from above a pale 2 m trough (the LiDAR roof's stucco skirt) showed between wall top and tile.
# Joe's photo 09 (right edge) shows the deep dark-red eave with fascia, soffit and a curved bracket carrying on north of the first bay.
# Built: WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED, closed slab along the facade: soffit 153.80 (top-floor heads 152.00), fascia front 153.80-154.12
# at 1.10 m out, tile top rising back over the trough into the LiDAR roof (154.55 at 2.75 m behind the wall face); curved brackets at both ends
# (same profile as WS356). Tile top uses WS363_CCIS_roof_tile_ring (object-coordinate tile image, continuous with the roof; Eave_tile_top_soffit_under read as a plain band in the first test). UNVERIFIED: overhang, fascia height, soffit height, bracket count/spacing beyond the photo frame, extent at the north end.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
N=(U*0.9188+V*0.3947).normalized(); S=(U*-0.3947+V*0.9188).normalized(); base=P(13.9,25.6,0)
def wd(s): return 1.42+0.0081*s           # facade plane offset along N (insp364d/e)
def Q(s,off,z): return base+S*s+N*(wd(s)+off)+Vector((0,0,z))
def sdz(c): q=Vector((c.x,c.y,0))-base; return q.dot(S),q.dot(N),c.z
s0,s1=-3.50,32.30; zs,zf,zb=153.80,154.12,154.55; out,back=1.10,-2.75
me=bpy.data.meshes.new('WS364_CCIS_N_wing_E_eave_PH09_UNVERIFIED')
for n in ('QF_CCIS_bracket_darkred_photo','WS363_CCIS_roof_tile_ring'): me.materials.append(bpy.data.materials[n])
bm=bmesh.new(); uvl=bm.loops.layers.uv.verify(); faces=[]
def prism(sec,sa,sb,top=None):
    A=[bm.verts.new(Q(sa,o,z)) for o,z in sec]; B=[bm.verts.new(Q(sb,o,z)) for o,z in sec]
    fs=[bm.faces.new(A),bm.faces.new(list(reversed(B)))]
    for i in range(len(sec)):
        j=(i+1)%len(sec); f=bm.faces.new([A[i],A[j],B[j],B[i]]); fs.append(f)
        if top is not None and i==top: f.material_index=1
    return fs
# slab section (offset from wall face, z): front-bottom, front-top, back-top, back-bottom; edge 1 (front-top -> back-top) = tile top
faces+=prism([(out,zs),(out,zf),(back,zb),(back,zs)],s0,s1,top=1)
for sc in (s0+0.35,s1-0.35):
    w=-0.02
    sec=[(w,zs+0.09),(w,zs-0.695)]+[(w+1.00*math.sin(k*math.pi/12), zs+0.005-0.70*math.cos(k*math.pi/12)**1.6) for k in range(1,7)]+[(w+1.00,zs+0.09)]
    faces+=prism(sec,sc-0.11,sc+0.11)
for f in faces:
    for l in f.loops:
        s,d,z=sdz(l.vert.co); l[uvl].uv=(s*0.5,(d+z)*0.5)
bmesh.ops.recalc_face_normals(bm,faces=faces)
bmesh.ops.triangulate(bm,faces=[f for f in faces if len(f.verts)>4])
bm.to_mesh(me); bm.free(); me.update()
ob=bpy.data.objects.new(me.name,me)
bpy.data.objects['QE_CCIS_drape_cover_wall_east_UNVERIFIED'].users_collection[0].objects.link(ob)
bm=bmesh.new(); bm.from_mesh(me); nb=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
print('F364B eave faces',len(me.polygons),'nonmanifold_edges',nb,'coll',ob.users_collection[0].name,'name',ob.name,len(ob.name))
