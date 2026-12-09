# ws341 f341b: f340a raised faces 67-73 of the Cole walls to 142.93 but left the top loops' facade-UV v inconsistent (7.1-10.4 for the
# same height), which sheared the procedural windows into jagged dark shards on the court-facing end wall. Re-derive v = z - 132.51
# (the base this wall's bottom loops already use) for every loop of faces 64-78 that is off by more than 0.15 m.
import bpy
TAG='F341B'; o=bpy.data.objects['Susan A. Cole Hall walls']; me=o.data; M=o.matrix_world; uv=me.uv_layers['facade'].data
n=0
for f in range(64,79):
    for l in me.polygons[f].loop_indices:
        z=(M@me.vertices[me.loops[l].vertex_index].co).z; v=z-132.51
        if abs(uv[l].uv[1]-v)>0.15: print(TAG,'face',f,'loop',l,'v',round(uv[l].uv[1],2),'->',round(v,2)); uv[l].uv[1]=v; n+=1
me.update(); print(TAG,'loops fixed',n,flush=True); assert n<=40
