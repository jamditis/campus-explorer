# TRIED AND DROPPED in ws399, not applied to main (trial renders/test/20261214-1845: inner edge still steps, saw-tooth faces on the west hip). Kept for the record.
# ws399 f399b: apply geo399b's constant-width hip band z values (scripts/ws399/mh399b_z.json) to the scanned roof mesh(es).
# Vertex count/topology unchanged; only z of roof-only vertices moves (eave pieces and outline untouched).
import bpy, json, os
J=os.environ.get('RIMZ','/workspace/nj-scenes/montclair-state/scripts/ws399/mh399b_z.json')
for J1 in J.split(':'):
    for n,zs in json.load(open(J1)).items():
        o=bpy.data.objects[n]; me=o.data; inv=o.matrix_world.inverted(); mw=o.matrix_world
        for k,z in zs.items():
            v=me.vertices[int(k)]; w=mw@v.co; w.z=z; v.co=inv@w
        me.update()
        print('F399B',n,'moved',len(zs),flush=True)
