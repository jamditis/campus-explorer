# ws301 probe C: compare datablock name lists of ws299d and ws301b (libraries.load listing only, nothing loaded) to explain the +10 MB.
import bpy
L={}
for f in ['montclair_state_ws299d.blend','montclair_state_ws301b.blend']:
    with bpy.data.libraries.load('/workspace/nj-scenes/montclair-state/'+f) as (a,b):
        L[f]={k:set(getattr(a,k)) for k in dir(a) if not k.startswith('_') and isinstance(getattr(a,k),list)}
A,B=L['montclair_state_ws299d.blend'],L['montclair_state_ws301b.blend']
for k in sorted(A):
    add=B.get(k,set())-A[k]; rem=A[k]-B.get(k,set())
    if add or rem: print('P301C',k,'added',sorted(add)[:20],'removed',sorted(rem)[:20])
print('P301C done')
