# ws409 f409b (CHAIN for run409.sh): Dickson wing NE corner. The ws408 step wall box ended at y 158.3, ~0.2-0.3 m short of the wing's
# north wall face (probe409b N409 rays: outer face y = 158.74 - 0.07 (x + 162)), leaving a dark sliver where the step meets the north
# wall. North-end verts moved onto that line (1 cm inside the face).
import bpy
o=bpy.data.objects['WS408_Dickson_wing_east_step_wall_UNVERIFIED']; me=o.data; mw=o.matrix_world; mi=mw.inverted()
assert me.users==1
n=0
for v in me.vertices:
    p=mw@v.co
    if abs(p.y-158.3)<0.01:
        ny=158.74-0.07*(p.x+162)-0.01; print('F409b vert x %.3f y %.3f -> %.3f'%(p.x,p.y,ny),flush=True); p.y=ny; v.co=mi@p; n+=1
assert n==4, n
me.update()
o['mx_note_ws409']='ws409: north end moved onto the wing north wall face (corner sliver closed)'
print('F409b done',flush=True)
