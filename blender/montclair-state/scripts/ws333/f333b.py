# ws333 f333b (merge208 CHAIN, on ws333a): f333a clamped the remapped 'facade' v at -0.6 (as the generator did), but on the
# transition strips the wall foot sits 0.6-1.1 m lower than the north base, so the clamp bent the v ramp and the glass of the
# junction window ran ~0.4 m below its sill (dark slot in the NE close-up). Exact v = z - 136.34 on those strips' loops.
import bpy
TAG='F333B'; OB=bpy.data.objects
def wx(y): return 48.53+(y-49.3)*0.2303
w=OB['Life Hall walls']; me=w.data; M=w.matrix_world; uv=me.uv_layers['facade'].data; nf=0; mn=9
for p in me.polygons:
    c=M@p.center
    if 70.36<c.y<73.08 and abs(c.x-wx(c.y))<0.4 and abs(p.normal.x)>0.9:
        for l in p.loop_indices:
            z=(M@me.vertices[me.loops[l].vertex_index].co).z; uv[l].uv[1]=z-136.34; mn=min(mn,z-136.34)
        nf+=1
print(TAG,'faces',nf,'min v %.2f'%mn,flush=True); assert 6<=nf<=10
