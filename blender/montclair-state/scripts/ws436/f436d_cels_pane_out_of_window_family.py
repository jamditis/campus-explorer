# sbx-cebase: the CELS west entry pane (ws433 f433d, n14) out of the instanced window family.
#
# Coordinator, Dec. 19: black shapes floated in the sky on main from ws433. f433d linked
# CELS_entry_W_pane_UNVERIFIED into the collection CELS_Win_Ground_4lite, which the web export treats as one
# instanced window family: the pane's mesh was exported as that family's instances, a dark quad at about 276 m over
# every CELS ground window. The pane moves to Buildings_context, where the Feliciano entry panes are.
import bpy


def _f436d():
    tag = "FCB_CELS_PANE"
    ob = bpy.data.objects.get("CELS_entry_W_pane_UNVERIFIED")
    dst = bpy.data.collections.get("Buildings_context")
    if ob is None or dst is None:
        raise SystemExit(tag + " missing pane or Buildings_context")
    old = [c.name for c in ob.users_collection]
    if dst.name not in old:
        dst.objects.link(ob)
    for c in list(ob.users_collection):
        if c is not dst:
            c.objects.unlink(ob)
    print(tag, "moved from", old, "to", [c.name for c in ob.users_collection])


_f436d()
