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
| 7.1 | 288-383 | the slope below Morehead Hall from the side, camera level: the ground repeats the painted hill | 7.3 The hill is included. | from (16.5, -106), locked; October morning | stop on 7.3; two dry notes in 8 |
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

## The vertical film (1080 x 1920)

Made as if the tall screen were the only one: its own places, tripods, lenses and painted posters. Shared with the 4:3 film: the music, the story, the words and their timing, every cut and stop, the crest and what the end card says. Plan: the second half of `plan.py`, which checks that cuts and words are the same (`cuts.tall` in `shots.json`); cards: `cards_tall.py`; everything runs with `CUT=tall`.

**What a tall frame is for.** Things that stand: a hill from its foot to its top, a stair, a clock tower over a train, a radio tower over a diner, a lamp, a cupola with a city on it. The cards are travel posters: the letters in the upper half, the painting climbs under them, plain ground at the foot.

**Phone.** Nothing that matters and no words above y 269 or below y 1536; words end before x 950 below y 960; smallest letters 44 px. No speck, hair or scratch of the print lies on a word.

| bar | frames | picture | upper third | lower third | camera |
|---|---|---|---|---|---|
| 1 | 0 12 24 36 | posters: 4 pines up a bank, a tower of 3 arches, a near and a far cupola, 1 hawk on a pole | sun and tops | plain ground | |
| 2-3 | 48-143 | poster: A visit to Montclair State University | the four lines of the title | a road winds up to the campus, the train rolls in under it | |
| 4 | 144-191 | poster: A campus on a hill. The line climbs the whole slope from the foot to the top | sun; the campus on the top | the dark side of the hill with pines | |
| 5-6 | 192-287 | from the lawn in the valley up over the woods to University Hall | sky, New York on the horizon behind the roofs | meadow and path at the foot of the hill, gone at the end of the tilt | (-703, 636, 173), 17 degrees, slow tilt up |
| 7-8 | 288-383 | the long stair up the bank below Morehead Hall at noon, when the shadow of the rail draws the steps; the words stand on them in dark ink. The hill is included. | old trees and the wall at the top | the first steps, right in front of the lens | (42, -82.3, 116.8), 44 degrees, locked |
| 9 | 384-431 | poster: The train runs to the timetable. | the station clock, 5:40, then 5:41 | the train, there on the minute | |
| 10-11 | 432-527 | empty track; the 5:41 comes in and stands when the clock says so | clock tower, behind it the TV tower | platform edge and rails, at the end the engine's nose | (-4.5, 1222, 110.6), 28 degrees, locked |
| 12 | 528-575 | poster: The locals are quiet. Very small type in a very large arch | empty wall | seven white figures on a crossing | |
| 13 | 576-623 | through an arch of the arcade: all seven | the round of the arch, the Kasser Theater in it | pavement with the shadow of the arch | (-169, -97.2, 132), 52 degrees, locked |
| 14, 14.3 | 624, 648 | the same tripod: one from head to foot; one face | head; brow | shoes; chest | 13, then 2.2 degrees |
| 15-16 | 672-767 | the diner's sign; zoom out; the TV tower stands up behind it. There is also a diner. | first the tower's girders, then the whole tower and the words | first the letters DINER, then the front with its steps | (-9.6, 355.7, 141.7), 8.6 to 44 degrees |
| 17 | 768-815 | poster: Good seats are available. | the words over the trees | rows of stone, one aisle straight up, a hawk has a seat | |
| 18 19 20 | 816 864 912 | the amphitheater three times, the camera nailed down: sun, rain, snow. In any weather. | tall trees and sky | the edge of the stage and the first row | (-150, 2, 135.7), 44 degrees, locked |
| 21 | 960-1007 | poster: Stay for the evening. | the words among stars | a path of lamps; the nearest lights last | |
| 22-24 | 1008-1151 | one lamp from foot to globe at dusk, behind it the strings of lights and the Kasser Theater; they come on by themselves, and the globe burns full on 23.1, when the tune comes back; a dark filter over the evening sky lets one see the globe switch on | evening sky and the globe | the foot of the lamp and the brick circle | (-93.6, -47.9, 136.1), 44 degrees, locked, time lapse |
| 25 | 1152-1199 | poster: New York is over there. | the hawk on its post, the sign | hills; the city before a red sun | |
| 26-27 | 1200-1295 | Cole Hall's middle cupola with Midtown right over it; slow zoom in on the two | sky and the skyline | red roofs, at the end the cupola alone | (-205, -31, 163.5), locked place, zoom |
| 28 | 1296-1343 | poster: This film contains no people. | the words; the leaf starts here | the empty bench; the leaf lands on 28.4 | |
| 29 | 1344-1391 | the arch of bar 13 in snow. The locals have not moved. | the words on the dusky wall | snow and the seven | as bar 13 |
| 30-32 | 1392-1535 | poster: crest, Montclair State University, Open at all hours. Bring a browser., jamditis.github.io/campus-explorer | crest and name | the campus on its hill before the sun | |
