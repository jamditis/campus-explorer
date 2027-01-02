# Town buildings, station and tracks

What the build of a town (`tools/town/build.py`) checks of its buildings and its railway before it writes the files. A whole town with a fault gets all its files and the exit code 1; one square (`square.py`) is written whatever the checks find.

- A part that hangs in the air (`loose.py`), a closed body inside out (`outward.py`), a gap at the foot of what stands on a cut in the ground that the place's `gaps.json` does not list (`gaps.py`).
- A metre of track under which a walker sees through the bank, where no street or walk runs below (`hanging.py`). Each bed stands on walls that go 1 m under the ground beside it. Where a platform or another deck stands beside the bed, its wall ends at the bed.

Bloomfield station: `bloomfield/station.py` (platforms, roofs, pavilion, house), `stationbridge.py` (the bridge over Washington Street and the disused deck) and `stationstairs.py` (the four stairs, the piers and signs that close the platforms' ends, the iron fences). All three use one frame: `s` metres south along the tracks, `v` metres toward the street.
