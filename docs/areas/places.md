# Places, front doors, arrival

This file says how the area works now. The text of the area is here, not in `docs/STATE-MACHINES.md`.

## Arrival in Bloomfield

The visitor arrives on the west platform of Bloomfield station, south of the station house, and looks north along the platform with the station house on the right. `PLATFORM` in `tools/town/bloomfield/own.py` makes the spot, and `platform` in `viewer/bloomfield.json` holds it.

## Model date

In Bloomfield the info panel shows `modelDate` of `viewer/bloomfield.json`, which the town build writes. `viewer/away.js` sets it on the way in and clears it on the way out.
