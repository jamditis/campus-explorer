# ws408 f408c (CHAIN for run408.sh): Dickson Hall wing step, hidden DSM box. ray408/insp408c: one Roof_pent DSM box (component 5,
# 8 verts, x -181.6..-157.7, z 145.06..151.02, brick material) fills the wing below its roof; its east face is not parallel to the
# wing and pokes up to 0.66 m out of the straightened step wall, reading as a ragged brick ledge 1.5 m below the parapet from the SE
# and from above. East face pulled to 5 cm inside the wall line (x-only moves); the rest of the box is untouched.
import bpy
K=0.07; S0=-169.37
o=bpy.data.objects['Roof_pent (DSM boxes, positions UNVERIFIED)']; me=o.data; mw=o.matrix_world; mi=mw.inverted()
assert me.users==1
n=0
for v in me.vertices:
    p=mw@v.co; ds=p.x-K*p.y-S0
    if -181.7<p.x<-157.6 and 78.1<p.y<159.0 and 145.0<p.z<151.1 and ds>-5:
        p.x+=(-0.05-ds); v.co=mi@p; n+=1; print('F408c vert ds %.2f -> -0.05'%ds,flush=True)
assert n==4, n
me.update()
o['mx_note_ws408']='ws408: Dickson wing box east face pulled inside the straightened step wall'
print('F408c done',flush=True)
