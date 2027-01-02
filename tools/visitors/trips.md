# Blind test: the old trip against the new one

Old: commit 5ba32a2ac (`run/old.json`, tried: works over the live models, strips `pictures/old-try/`, sheet `run/old-trip.jpg`).
New: the branch of hlo-astra-trip (`node over.mjs BRANCH run/new.json`).
Tool: `VISIT_FILM=1 node bridge.mjs NAME halo phone|desk run/old.json|run/new.json`: a picture every 0.4 s from each press on, without a gap while the visitor thinks.

Six fresh visitors. Each has two screens, A and B, and does the same trip on both. They are not told that one is older.

| Visitor | Screen | A | B | Trips on each |
| --- | --- | --- | --- | --- |
| ada | phone | old | new | first page, Montclair; by the menu to Bloomfield |
| bo | computer | new | old | first page, Bloomfield; by the menu to Montclair |
| cai | phone | new | old | first page, Bloomfield; by the menu to Montclair and back |
| dee | phone | old | new | first page, find University Hall; by the menu to Bloomfield |
| eli | computer | old | new | a link to the library in Bloomfield; by the menu to Montclair |
| fay | phone | new | old | first page, Montclair; by the menu to Bloomfield, with Skip |

Asked, in these words: "What happened in each, step by step? Which one makes more sense? What looked wrong?"

To know when reading: the old first visit has no train, only a loading screen of about 10 s. Its train runs between the towns: the real train at the real station from outside, then a fade to the platform.
Open one pair of screens at a time: a screen that stands idle for 90 s is closed while others wait.
