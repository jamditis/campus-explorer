# sbx-cebase: name the Finley Hall walls as inferred.
#
# f426a gives "Finley Hall walls" real openings whose layout, sill and head levels are inferred from photos, not measured
# (its custom property windows_modelled says so). AGENTS.md rule 2 puts UNVERIFIED in the object name too, so model
# inspection and the exported tile (node names) do not present the new facade as measured. No script after ws426 and no
# viewer or exporter code looks the object up by its old name (git grep, Dec. 19); scripts before ws426 still do.
import bpy

TAG = "FCB_FINLEY_NAME"
OLD, NEW = "Finley Hall walls", "Finley Hall walls (ws426 openings UNVERIFIED)"
o = bpy.data.objects.get(OLD)
if o is None:
    if bpy.data.objects.get(NEW) is None:
        raise SystemExit(f"{TAG} ERROR missing {OLD}")
    print(TAG, "already named", NEW)
else:
    o.name = NEW
    if o.name != NEW:
        raise SystemExit(f"{TAG} ERROR name taken, got {o.name}")
    print(TAG, OLD, "->", NEW)
