# ws390 f390a: CCIS high block east eave deepened from ~1.02 m (fascia outer face u 18.27, wall u 17.25) to ~1.40 m (fascia outer
# face u 18.65). Evidence: 2017 LiDAR B17_J5D6 east roof edge, 3rd-outermost return per 4 m strip u 18.56-19.14, median ~18.67
# (ws389 lid389b.out); the same method put the north edge at ~57.55 vs the model's 57.65, so it reads true to ~0.1 m. Architect's
# Oct 2018 photos (181018_404/432/437, never committed) show ~1 m+ eaves on other faces. UNVERIFIED: no photo of the east eave.
# Map (u >= 17.25, v 22.9..57.8): u in [17.25, 18.10] stretched to [17.25, 18.48]; u > 18.10 shifted +0.38 (fascia keeps its
# thickness). z unchanged, so the fascia line stays level with the north eave and the east slope tile plane runs from the ridge to
# the new edge (slightly flatter). Soffit (WS375) slopes stay linear in u, so the sloped soffit (ws387) and the NE diagonal crease
# carry over; WS384 bracket arms lengthen with it. WS381 NE hip cap: shifted along its own length (0 at the ridge end, +0.38 u at
# the corner) so the hip line stays straight.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
U0,U1,D=17.25,18.10,0.38
def mapu(u):
    if u<=U0: return u
    if u<=U1: return U0+(u-U0)*(U1+D-U0)/(U1-U0)
    return u+D
def inreg(u,v,z): return u>U0 and 22.9<v<57.8 and 153.0<z<155.6
for name in ('WS374_CCIS_high_block_E_roof_slope_hip_LIDAR_UNVERIFIED','WS375_CCIS_high_block_eave_trim_hip_cheek_UNVERIFIED','WS384_CCIS_high_block_eave_brackets_UNVERIFIED'):
    ob=bpy.data.objects[name]; mw=ob.matrix_world; mi=mw.inverted(); me=ob.data; n=0; umax=-1e9
    for vt in me.vertices:
        u,v,z=uvz(mw@vt.co)
        if inreg(u,v,z):
            nu=mapu(u); vt.co=mi@W(nu,v,z); n+=1; umax=max(umax,nu)
    me.update(); print('F390A %s verts moved %d new max u %.3f'%(name[:40],n,umax),flush=True)
ob=bpy.data.objects['WS381_CCIS_high_block_NE_hip_ridge_cap_UNVERIFIED']; mw=ob.matrix_world; mi=mw.inverted(); me=ob.data
P=[uvz(mw@vt.co) for vt in me.vertices]
C=Vector((18.27,57.65)); far=max(P,key=lambda p:(Vector((p[0],p[1]))-C).length); R=Vector((far[0],far[1]))
L=(C-R).length; print('F390A hip cap ridge end u %.2f v %.2f z %.2f, length %.2f'%(far[0],far[1],far[2],L),flush=True)
n=0
for vt,p in zip(me.vertices,P):
    t=min(max((Vector((p[0],p[1]))-R).dot(C-R)/(L*L),0),1)
    if t>0: vt.co=mi@W(p[0]+D*t,p[1],p[2]); n+=1
me.update(); print('F390A hip cap verts shifted %d'%n,flush=True)
