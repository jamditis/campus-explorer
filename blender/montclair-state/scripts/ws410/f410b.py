# ws410 f410b (CHAIN): Speech Building roof (LiDAR). The boundaries between its three roof levels (143.09 low, 145.34 mid,
# 146.09 high) are bands of sloped scan triangles that zigzag ~1 m, so from above the steps read as folded accordion strips,
# not as walls between flat roofs (insp410d-g). Photos (1970 slides, 2021 courtyard photo) show straight parapet lines.
# Fix: move every vertex of those slope faces onto the straight line of its boundary (lines fitted to the coping strips on the
# high roof edge and the parapet pieces): west u=16.5, north v=164.25, east u=39.9 (high verts only; the low strip at u 40.2 is
# the outer edge), south v=146.9. Heights unchanged, so each step becomes one vertical wall on a straight line.
import bpy, math
from mathutils import Vector
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
assert me.users==1
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
UW,VN,UE,VS=16.5,164.25,39.9,146.9
sv=set()
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if 0.1<=abs(n.z)<=0.95: sv.update(p.vertices)
mi=mw.inverted(); cnt={}
for i in sorted(sv):
    p=mw@me.vertices[i].co; u=p.dot(U); v=p.dot(V); z=p.z
    if u<19.0 and v<163.0: b='W'; p=p+(UW-u)*U
    elif v>162.9 and u<38.6: b='N'; p=p+(VN-v)*V
    elif u>38.6 and v>148.3: b='E'; p=p+(UE-u)*U if z>145.7 else p
    elif v<148.3 and u>28.5: b='S'; p=p+(VS-v)*V
    elif u>38.6 and v>=162.9: b='NE'
    else: b='?'
    cnt[b]=cnt.get(b,0)+1
    q=mw@me.vertices[i].co
    print('F410B %s v%d (u %.2f v %.2f z %.2f) -> (u %.2f v %.2f)'%(b,i,q.dot(U),q.dot(V),z,p.dot(U),p.dot(V)),flush=True)
    me.vertices[i].co=mi@p
me.update()
print('F410B done',cnt,flush=True)
