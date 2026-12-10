# ws355 f355a: CCIS E face, bay just N of the Schmitt-CCIS link (Joe's photo 09, full-res crop x2550-3550 y480-1600).
# Photo: left opening (model v 11.05-13.75) third floor = two round-arched windows with a pier between;
# right opening (model v 16.43-19.13) = tall red group, top (fourth floor) row under one wide arch. Model heads were square.
# Build: stucco infill above each arch (front 1.5 cm proud of the wall face, 1 cm into the reveals/head so no open seams),
# a pier on the third-floor pair, and a red arch frame strip along each intrados. Existing frames/glass kept; parts above
# the arch are enclosed in the infill. UNVERIFIED: F3 semicircles r 0.59 (spring 149.68), pier 0.34 m, F4 segmental rise 0.75.
import bpy, bmesh, math
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
def wallu(v): return 17.20+(v-11.05)*(0.03/8.08)
fr=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']
gl=bpy.data.objects['QE_CCIS_window_units_entrances_UNVERIFIED']
def maxu(va,vb,z0,z1):
    m=-1
    for o in (fr,gl):
        mw=o.matrix_world
        for vt in o.data.vertices:
            w=mw@vt.co
            if z0<w.z<z1:
                u,v=uvof(w)
                if va<v<vb and 16<u<18: m=max(m,u)
    return m
# arches: (va, vb, head H, rise h)
A=[(11.05,12.23,150.27,0.59),(12.57,13.75,150.27,0.59),(16.43,19.13,154.22,0.75)]
bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap')
def solid(poly,ub,uf,mat):  # poly = (v,z) loop ccw seen from front
    n=len(poly); B=[bm.verts.new(P(ub,v,z)) for v,z in poly]; F=[bm.verts.new(P(uf,v,z)) for v,z in poly]
    fs=[bm.faces.new(F),bm.faces.new(list(reversed(B)))]
    for i in range(n):
        j=(i+1)%n; fs.append(bm.faces.new([B[i],B[j],F[j],F[i]]))
    for f in fs: f.material_index=mat
    return fs
allf=[]; rep=[]
for va,vb,H,h in A:
    w=vb-va; R=(w*w/4+h*h)/(2*h); vc=(va+vb)/2; zc=H-R; S=H-h
    mu=maxu(va+0.02,vb-0.02,S-0.05,H-0.01)
    uf=max(wallu(vb),mu)+0.015; ub=16.90
    N=24; arc=[]
    a0=math.asin((w/2)/R)
    for k in range(N+1):
        t=-a0+2*a0*k/N; arc.append((vc+R*math.sin(t),zc+R*math.cos(t)))
    # infill: start at (va-0.01,S) up to head, across, down, then arc back from vb to va
    poly=[(va-0.01,S),(va-0.01,H+0.01),(vb+0.01,H+0.01),(vb+0.01,S),(vb,S)]+list(reversed(arc))[1:-1]+[(va,S)]
    # make ccw seen from the front (+U looking -U): just build, normals recalculated later
    allf+=solid(poly,ub,uf,0)
    # red arch frame strip, 6 cm deep radially, below the arc
    T=0.06; inner=[(vc+(R-T)*math.sin(-a0+2*a0*k/N),zc+(R-T)*math.cos(-a0+2*a0*k/N)) for k in range(N+1)]
    allf+=solid(arc+list(reversed(inner)),16.95,uf+0.005,1)
    rep.append((va,vb,round(S,3),round(R,3),round(mu,3),round(uf,3)))
# third-floor pier between the two arched windows (full opening height), plus 1 cm into sill/head
allf+=solid([(12.23,147.30),(12.57,147.30),(12.57,150.28),(12.23,150.28)],16.90,wallu(12.4)+0.015,0)
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.0005)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
for f in bm.faces:
    for l in f.loops:
        c=l.vert.co; u,v=uvof(c); l[uvl].uv=((v+u)*0.5,c.z*0.5)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
me=bpy.data.meshes.new('WS355_CCIS_E_bay_arched_window_heads_PH09_UNVERIFIED'); bm.to_mesh(me); bm.free()
me.materials.append(bpy.data.materials['QE_CCIS_stucco_no_shader_windows_UNVERIFIED'])
me.materials.append(bpy.data.materials['QF_CCIS_red_frame_photo.002'])
ob=bpy.data.objects.new(me.name,me)
bpy.data.objects['QF_CCIS_stucco_skin_recessed_openings_photo'].users_collection[0].objects.link(ob)
# open-edge check
bm=bmesh.new(); bm.from_mesh(me); nb=sum(1 for e in bm.edges if not e.is_manifold); bm.free()
print('F355A arches',rep,'faces',len(me.polygons),'nonmanifold_edges',nb,'coll',ob.users_collection[0].name)
