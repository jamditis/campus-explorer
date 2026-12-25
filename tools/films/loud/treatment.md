# Loud: treatment (tall 1080x1920 first, wide 1920x1080 on the same clock)

**In one sentence:** the campus is a drum kit. Everything round on it (a centre circle, a lawn, a clock face, a headlight) is a drum head seen from above, every cut is a stroke, and every word is a skin that jumps when it is hit.

**Arc:** a held breath - "Red Hawks" - the campus - a held breath - "Montclair State" - the campus again, bigger - crest. The film never says that it is quiet, loud or fast (the owner's wish of 24 December 2026): the picture and the drums do. A held breath over one white circle; the drop throws the camera into the sky; seasons, weather, trains and hours change on the beat; one still, silent picture; then the same again bigger and faster; a roll that closes the picture quarter by quarter into red and white, the field of the university's shield, and on the last hit that field falls into the crest.

**What no other version has:** the straight-down view, circles matched to circles, a word that fills the width of the phone at every size, flat crest red (#d21437) as the only graphic colour, cuts down to 5 frames. No fade, no dissolve, no serif, no wet road at night, no figure group, no Alumni Green from the side, no slow glide except the break.

**Type:** Anybody (SIL Open Font License 1.1), weight 900; a word stretched far beyond the axis gets lighter, down to 640, so its letters stay open. Its width axis (50 to 150) is the instrument: a word always has the frame's full width; on the stroke it is thrown up to three times its height, falls back in about 6 frames, and stands. White on dark and blue, crest red on snow and pale sky, ink on rain cloud. Sentence case with a full stop.

**How words behave** (mode in `shots.json`): `slam` thrown and falling back; `behind` the same, but standing behind the skyline or the steel; `rails` rows pulled on by one letter a beat, against each other (rows that ran without a stop failed the flash check); `panel` a red panel with a counter that ticks on eighths (the only number in the film; the owner: a number stays only when it tells people something about the campus, so the count of the lamps is gone); `window` a red card, the letters are the view.

**Safe for eyes:** never more than three opposing light changes in a second, no flashing red. The film stage checks it with `flash.py`.

## Shot list (beat = 10 frames, bar = 40; frames from 0)
| bar.beat | frames | picture | camera | light, season, weather | word | hit |
|---|---|---|---|---|---|---|
| 1.1-2.4 | 0-79 | centre circle of the soccer field, straight down | still, 4 % push | morning, October, clear | none | one single sound at 1.1; from 2.3 half a second and more of nothing |
| 3.1-3.4 | 80-119 | the same circle falls away until the whole campus lies below | straight up, 40 m to 900 m, turning | same | "Red Hawks" on 3.1, thrown again on 3.3 | **the drop**, full band; crash on 3.1 |
| 4.1-4.4 | 120-159 | four drum heads, one a beat, circle on circle: round lawn, roundel of the Alumni Green, clock face, train headlight | straight down, straight down, long lens, head on | day, day, afternoon, dusk | none | one tenor drum a beat, falling in pitch |
| 5.1-5.4 | 160-199 | the round lawn by Feliciano from above through a year | one camera, a quarter turn in all | April, July, October, January | "Spring" "Summer" "Autumn" "Winter" | snare on each beat |
| 6.1-6.2 | 200-219 | rain straight at the lens (the streaks are lifted in finish, or a phone would not show them) | looking up | overcast, rain | "Rain" | rim roll |
| 6.3-6.4 | 220-239 | storm over the north of the campus, from the air; lightning on the first frames | slow drift, 100 m up | night storm, rain | "Storm" on the horizon, rain in front of it | **thunder and crash on 6.3** |
| 7.1-7.4 | 240-279 | a train at rail height comes straight on | between the rails, speed lines | late sun, autumn | "Trains" in rows that jerk against each other on each beat, red on the sky, white on the ground | bass line enters; horn on 7.4 if wanted |
| 8.1-8.4 | 280-319 | whip onto the side of the train, car after car | running with it | same | same rows go on to 8.2 | whip (noise sweep) lands on 8.1; hits 8.1, 8.3 |
| 9.1-9.4 | 320-359 | the TV tower through one day | one camera from its foot, straight cuts on one frame | sunrise, noon, dusk, night with its red lamps | "Sunrise" "Noon" "Dusk" "Night" behind the steel | four hits, bell on 9.4 |
| 10.1-10.2 | 360-379 | over the football field, low and fast | drone at 3 m | afternoon | "Fields" | hit 10.1 |
| 10.3-10.4 | 380-399 | along the red tile roofs and their cupolas | drone | summer morning | "Rooftops" in red behind the cupolas | hit 10.3, fill 10.4, **then everything out** |
| 11.1-12.4 | 400-479 | the break: the sun as a huge disc behind Manhattan, over the campus trees | long lens, nearly still | winter sunrise | none | drums out; one held tone; riser only from 12.3 |
| 13.1-13.4 | 480-519 | flat red card; the letters are the only windows on the campus; on 13.3 we fly through the "o" of Montclair and the campus is alone | fast flight | noon, summer | "Montclair State" | **second drop on 13.1**, second blow on 13.3 |
| 14.1-14.4 | 520-559 | five arches, arch on arch: Cole Hall's window, the gate, the Kasser arcade, the amphitheatre's rows from above, the arcade in a row | still, matched, punched | five lights | none | 14.1, 14.2, 14.3, 14.4 and the eighth after it |
| 15.1-15.4 | 560-599 | eight fronts, five frames each, over a red panel | still | eight lights | counter to "About 60 buildings." (there from frame 590) | eighths, flam on 15.4 |
| 16.1-16.4 | 600-639 | day turns into night over the Alumni Green | from above, coming down | low sun, sunset on 16.3, lamps and lit windows on 16.4: a whole evening in one bar | "Day" on 16.1 for two beats, no word at sunset, "Night" on 16.4 | rising line, hit 16.4 |
| 17.1-17.4 | 640-679 | two trains pass, straight down; whip; the lit windows of a night train at its side | from above, then low | afternoon, then night | "On time" (they run by the real timetable) | hits 17.1, 17.3, whip into 17.3 |
| 18.1-18.2 | 680-699 | a run to the door of Susan A. Cole Hall | eye height, speed lines | spring | "Walk it" | hit 18.1 |
| 18.3-18.4 | 700-719 | under the Red Hawk's raised wing; on 18.4 the flight itself | from below, then drone, banked | gold | "Fly it" white, red from 18.4 | hits 18.3, 18.4 |
| 19.1-19.4 | 720-759 | the whole campus and the land to the horizon | the biggest move of the film | last sun | "Your campus" red, on the horizon | **biggest hit 19.1**, again 19.3 |
| 20.1-20.4 | 760-799 | the round lawn again, a quarter of the frame at a time: summer, autumn, winter, night; then the quarters close to white, red, red, white | one camera | July, October, January, an October night | none | **snare on all eight eighths, crescendo** |
| 21.1-22.4 | 800-879 | the field, with the crest's white ground round it, falls until its quarters lie on the shield's own quarters; then the crest itself stands there; name, line, address | flat | - | "Montclair State University" | **last hit on 21.1**, ruff at frames 803, 805, 807, a small tick at 810; ring out, silence by 879 |

## The words, frame by frame (strips in `samples/`; +n = frames after the stroke; heights are capitals, as a share of the frame's width)
1. **"Red Hawks"** (3.1) two lines in the tall cut, one in the wide cut; +0 already near full height and the picture blown outward from the centre; +1 the peak, 0.78 a line, almost the whole frame; then it falls by about a third of what is left each frame; +8 almost at rest, 0.40 a line. On 3.3 it is hit again, three quarters as hard. The baseline moves down on the stroke because the word grows from its middle.
2. **"Noon"** (9.2) foot fixed on one line behind the steel, only the top flies up: +1 peak 0.85, +7 at rest 0.30, +10 cut to "Dusk" with the camera on the same spot.
3. **"Trains"** (7.1) three rows; on each beat they are pulled 0.15 of the width, odd against even, 5 frames with the speed dying away, then 5 frames still.
4. **"Montclair State"** (13.1) red card, two lines, letters open: +1 peak 0.76 a line, +8 at rest 0.44. On 13.3 (+20) the red eye of the "o" falls away in two frames and the card flies at us through the open round; four to six frames later the picture stands alone.
5. **"About 60 buildings."** (15.1) panel still; the figure starts at 8, slows down and reaches 60 at +30; each front change (every 5 frames) lifts the three lines by a tenth for 2 frames.

6. **"Day" "Night"** (16.1, 16.4) +1 peak 1.0, at rest 0.42 and 0.40; the grade goes from day to night with the light (frames 14 to 29 of the shot).

**Whip** (7.4 to 8.1): 4 frames out, 4 frames in, the shift doubling and the blur as long as the shift; the cut lies at the fastest point, on the beat; the words are not whipped. **Match cut** (4.1 to 4.4): the circle's centre and radius are measured in both pictures and laid on each other, so it stays put while everything round it changes; it grows 5 % and turns a little through each beat.

## What the rough cut changed (24 December 2026)
- 16.1-16.4: an afternoon and an evening in one bar instead of dusk only, so that "Day" is true; the grade turns with the light.
- 15.1-15.4: Russ Hall, Dickson Hall and Sprague Library stand in for a bare wall of University Hall, a railing at the Kasser Theater and Blanton Hall (the ground there has changed; the old camera stood in it).
- 14.1: the camera of Cole Hall's window aims lower; before, the picture ended above the door and showed its own mirrored edge.
- 6.3: only the lightning stands before "Storm"; the bolt lives half a second. 6.1: "Rain" is a little narrower, clear of the dark eaves.
- 21.1: the four quarters land on the shield, not on the whole tile.
- 3.1: a zoom blur follows the rise (shutter open for 0.6 of a frame) and pale roofs are bent down to 0.56 until frame 34 of the shot: roofs rushing past flashed more often than the flash rule allows. After it `rough/check.py` finds the whole film within the rule (worst 20 percent of the picture, the limit is 25; our own check, not a certified one).
- 18.1: "Walk it" is red, not white: the last six frames stand before Susan A. Cole Hall's pale front, where white was hard to read.
