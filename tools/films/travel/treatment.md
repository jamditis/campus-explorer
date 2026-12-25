# Old travel film ("travel"): treatment

**The idea in one sentence.** A small, well-mannered travel film about a real place, shot from a tripod, in which a painted card promises something and the next picture proves it with a straight face.

**The arc.** A 1 (bars 1-8): we arrive; the hill. A 2 (9-16): the sights; the train, the locals, the diner. B (17-24): a new reel in other light; the empty seats in three weathers, the lamps. A 3 (25-32): New York far away, the one thing the film has kept quiet about ("This film contains no people."), the seven white figures half a year later, exactly where they were, and the address. The figures are the running joke: 12, 13, 14 and 29.

**What makes it unlike the others.** Nothing flies: eight places for one tripod; five are locked, one pans, two zoom, which was the amateur's luxury. The rhythm is card, stop, picture. 4:3 in a round-cornered gate, 18 pictures a second, faded colour, painted letters. The first film is moved by the land, the loud one by the cut, the night one by the road; this one by a dry word.

**Words.** Sentence case. Every line is true of the model: the train's minute, the seven figures, the empty rows, the evening (the lamps do come on by themselves), no people. No date and no claim to be old.

Clock: 120 a minute, beat 12 frames, bar 48. Places x east, y north, z up, metres; all numbers in `shots.json`.

| bar.beat | frames | picture | words (first seen) | camera, light, season, weather | sound at the cut |
|---|---|---|---|---|---|
| 1.1 1.2 1.3 1.4 | 0 12 24 36 | cards: 4 pines, 3 arches, 2 cupolas, 1 hawk | none | the lamp of the projector comes up in the first 7 frames | projector; rim click on each beat |
| 2.1 | 48-143 | card: the campus rises behind the hill, a train rolls in | A visit to Montclair State University | | tune; button on 3.1 |
| 4.1 | 144-191 | card: the letters climb the slope | A campus on a hill. | | climbing run |
| 5.1 | 192-287 | University Hall over the woods, New York on the horizon | | from (-703, 636, 173), 15 degrees, slow pan right 8 degrees; late October, low sun from the right | the band, top note on 5.1 |
| 7.1 | 288-383 | the slope below Morehead Hall from the side, camera level: the ground repeats the painted hill | 7.3 The hill is included. | from (8, -100), locked; October morning | stop on 7.3; two dry notes in 8 |
| 9.1 | 384-431 | card: the painted clock jumps to 5:41 on 9.3 and the train is there | The train runs to the timetable. | | tick, tick, chord on 9.3 |
| 10.1 | 432-527 | empty platform, long lens; the 5:41 comes in and stands on the last picture; the clock on the tower above it says 5:41 | | from (-4, 1235, 110.6), 16 degrees, locked; July, clock 6.5 times as fast (train 6263, 17:40:34 to 17:41:00) | wheels on brushes; two-note horn 11.3, 11.4; it stands on 12.1 |
| 12.1 | 528-575 | card: seven white figures, very small type | 12.2 The locals are quiet. | | full stop on 12.1, then nothing |
| 13.1 | 576-623 | Street Crossing, all seven; nothing moves | | from (-171.2, -76.6, 131.7), 40 degrees; July, clear | one bass note |
| 14.1, 14.3 | 624, 648 | the same tripod: four of them; one face | | 15 degrees, then 5 | one piano note each |
| 15.1 | 672-767 | the sign of the diner; zoom out 15.2 to 16.3; the diner | 15.3 There is also a diner. | from (-40, 349, 142.2), 6 to 33 degrees; July | band back on 15.1; dry notes 16.3&, 16.4 |
| 17.1 | 768-815 | card, burnt by a light leak from 17 less 9 frames on; the hawk turns its head on 17.3 | Good seats are available. | reel change | splice click on 17.1; vibraphone |
| 18.1, 19.1, 20.1 | 816, 864, 912 | the amphitheater three times, the camera nailed down: sun, rain, snow | 19.1 to 20.4 In any weather. | from (-190, -2, 142), 46 degrees; July, October, January | each cut on the bar; rain; hush |
| 21.1 | 960-1007 | card; the last lamp lights on 21.4 | Stay for; 21.3 the evening. | | ting on 21.4 |
| 22.1 | 1008-1151 | dusk over the Alumni Green: the lamps come on by themselves | | from (-62, -62, 153), 46 degrees; October, 5:50 to 6:26 p.m. in six seconds | bridge ends on a held chord |
| 25.1 | 1152-1199 | card: signpost with hawk | New York is over there. | | tune comes home |
| 26.1 | 1200-1295 | Cole Hall's cupolas, one long zoom from 26.2 to 27.4 over them to Midtown | | from (-215, -20, 170), 18 to 3.6 degrees; October, last sun | band, warm |
| 28.1 | 1296-1343 | card: an empty bench; a leaf lands on 28.4 | This film contains no people. | | stop; soft tap on 28.4 |
| 29.1 | 1344-1391 | the seven again, same camera as 13, snow, lamps on | The locals have not moved. | January dusk, snow | the bass note of 13.1 again |
| 30.1 | 1392-1535 | end card: the paper campus, a hawk on its way; the crest untouched on its tile | Montclair State University; 30.3 Open at all hours. Bring a browser.; 31.1 jamditis.github.io/campus-explorer | the projector's lamp goes down in the last 18 frames | tag 30.1 to 31.4, last chord 32.1, projector runs out |

**The look** (`look.py`): reds to brick, greens to olive, blues to turquoise; blacks lifted to warm brown, whites cream; soft towards the corners; a red glow round the brightest spots; grain that changes with each of the 18 pictures; about 1 to 2 px of gate weave behind a gate that stands still; dust, most in bar 1; a scratch now and then; one light leak, at bar 17. Sky shots carry the old darker-at-the-top filter.

**Type and drawing** (`gouache.py`, `cards.py`): Boogaloo by John Vargas Beltran (SIL Open Font License 1.1), each letter set by hand a little off its line and painted with dry edges. All drawings are ours, made of flat shapes by the program.
