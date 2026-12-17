# ws408 f408b (CHAIN for run408.sh): Dickson Hall wing step, parapet back strip. insp408b: after f408a the drape step is straight, but the
# raised back strip behind the east parapet (PY_..._back_roofstrip, 152.49-152.92, brick sides) kept a raster inner edge between
# s -171.27 and -169.67 (s = x - 0.07 y); from above and from the SE it read as a ragged ledge. Inner edge -> one straight line at
# s = -171.30 (the strip's deepest existing point, so the generic el coping strips at s -171.07..-170.68 stay covered). x-only moves.
import bpy, bmesh
K=0.07; SIN=-171.30
o=bpy.data.objects['PY_Dickson_wing_parapet_back_roofstrip_UNVERIFIED']; me=o.data; mw=o.matrix_world; mi=mw.inverted()
assert me.users==1
n=0; mx=0
for v in me.vertices:
    p=mw@v.co; s=p.x-K*p.y
    if 77<p.y<161 and -172.2<=s<=-169.8:
        d=SIN-s; p.x+=d; v.co=mi@p; n+=1; mx=max(mx,abs(d))
me.update()
o['mx_note_ws408']='ws408: east inner edge straightened to x = %.2f + %.2f*y'%(SIN,K)
print('F408b back strip verts moved',n,'max |dx| %.2f'%mx,flush=True)
el=bpy.data.objects['el coping strips Dickson Hall (generic, UNVERIFIED profile)']; m2=el.data; w2=el.matrix_world
bad=[(w2@v.co) for v in m2.vertices if 78.5<(w2@v.co).y<157.5 and (w2@v.co).z>152.3 and -169.8<(w2@v.co).x-K*(w2@v.co).y<-160 or (78.5<(w2@v.co).y<157.5 and (w2@v.co).z>152.3 and -173<(w2@v.co).x-K*(w2@v.co).y<SIN)]
print('F408b el coping verts outside the covered band',len(bad),flush=True)
print('F408b done',flush=True)
