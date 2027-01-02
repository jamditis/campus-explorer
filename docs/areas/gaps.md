# Implicit, duplicated and contradictory state

## List

Each line: what decides a state without naming it, where, and the issue.

| Kind | Where | What | Issue |
|---|---|---|---|
| Implicit | `build_web.sh:125` | Whether supersede runs depends on `sw_*.glb` existing | none: the sw tiles always exist while scripted areas do |
| Implicit | `viewer/ui.js:71-72` | The "tap again" confirmation is a DOM attribute and a 4 s timer | none: page-only, no other reader |
