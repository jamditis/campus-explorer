# ws412 f412a (CHAIN): Speech Building NW low block. From the west lawn (renders/wip/20261217-1309 eye W) the west and north
# sides of the low block show a dark band under the overhanging eave slab: the 'Speech Building walls' tops there stop at
# z 140.15-141.6 (ray/face dumps insp412b.out), while the eave slab underside ('Roof_parapet', bottom 142.09) sits ~1.8 m above,
# so you see into the dark gap and, on the left, sky through the building. Fix: raise the top edge of those wall faces to
# 142.10, just inside the slab underside, so the wall meets the eave like the rest of the block (west wall faces f44/f45 reach
# 142.40). Top edge becomes level.
import bpy, math
from mathutils import Vector
o=bpy.data.objects['Speech Building walls']; me=o.data; mw=o.matrix_world; mi=mw.inverted(); assert me.users==1
A=math.radians(65.4-90)
def uv(p): return (p.x*math.cos(A)+p.y*math.sin(A), -p.x*math.sin(A)+p.y*math.cos(A))
ZT=142.10
n=0
for v in me.vertices:
    p=mw@v.co; u,vv=uv(p)
    if 3.0<u<18.0 and 157.5<vv<169.2 and 140.0<p.z<142.05:
        print('F412A vert %d (u%.2f v%.2f) z %.2f -> %.2f'%(v.index,u,vv,p.z,ZT),flush=True)
        p.z=ZT; v.co=mi@p; n+=1
me.update()
print('F412A raised',n,flush=True)
assert n>=10, n
o['mx_note_ws412a']='ws412: NW low block wall tops raised to 142.10 under the eave slab (closes the dark gap seen from the west lawn; wall top height UNVERIFIED)'
