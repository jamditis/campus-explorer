# Trailer sound

An original score for the trailer, piano into strings, with real sounds round it: a train, wind, birds,
rain, thunder, a tower bell and night insects. The score is written for this film as notes in
`score.json` and played by a program from recorded instruments: every tone is a recording of a real
piano, string section or drum, brought to pitch and placed in the measured acoustics of a concert hall.
No musicians recorded this piece, no sound is synthesised, and nobody else's music is used. Who recorded
what, and under which licence, is in [CREDITS.md](CREDITS.md); publish its credit block with the film.

The finished mixes lie in `tools/films/grand/` (`wide.m4a`, `tall.m4a`). Recordings, samples and stems stay out of the repository.

| File | What it does |
|---|---|
| `score.json` | The notes: each voice by bar, the loudness curves, drums and cymbal swells, for the wide cut (23 bars) and the tall cut (9 bars) |
| `score.py` | Plays the notes: piano, strings, drums, hall |
| `cues.json` | The real sounds: which recording, where on the bar clock, gain, filters, fades |
| `mix.py` | Puts both together with ducking, sets the loudness, writes WAV, AAC and a report |
| `CREDITS.md` | Every recording used: author, source, licence, credit text |

## The clock

72 beats a minute, 4/4, 24 frames a second. A beat is 20 frames, a bar 80 frames or 3.3333 s; bar `b`
starts at `(b - 1) * 10 / 3` seconds. The wide cut is 23 bars (76.6667 s, 1840 frames), the tall cut 9
bars (30 s, 720 frames). The sound is exactly as long as the picture and fades to silence with it.
Moments the picture has to meet:

| Moment | Bar, beat | Wide | Frame | Tall | Frame |
|---|---|---|---|---|---|
| First piano note | 1, third beat | 1.667 s | 40 | 1.667 s | 40 |
| Train stands (24540 s in the timetable, at the shot's `rate`) | 3, beat 4.6 | 9.688 s | 232 | not heard | |
| Lightning and thunder | wide 10, tall 4, second beat | 30.833 s | 740 | 10.833 s | 260 |
| Second, far thunder | 11, third beat | 35.000 s | 840 | none | |
| Bell | wide 15, tall 5, last beat | 49.167 s | 1180 | 15.833 s | 380 |
| Full orchestra enters | wide 16, tall 5 | 50.000 s | 1200 | 13.333 s | 320 |
| Reveal: cymbal and drums | wide 18, tall 6 | 56.667 s | 1360 | 16.667 s | 400 |
| Second cymbal (wide), bass drum (tall); the top note is a beat later in the wide cut | wide 20, tall 7 | 63.333 s | 1520 | 20.000 s | 480 |
| Piano alone | wide 21, tall 8 | 66.667 s | 1600 | 23.333 s | 560 |
| Last note | wide 23, tall 9 | 73.333 s | 1760 | 26.667 s | 640 |

## The music

The motif is two rising upbeats, a leap to a long note on the bar line, and two steps down:
F# A | E D C# |. It is left open on A in bar 3. In the seasons its long note climbs each bar (F#, A, B, D)
while the bass falls (D, C#, B, B flat), and the snow bar borrows its chord from D minor, which leads into
the storm. In the figures shot it stands a third higher, in F. In the clock shot the violins take it over
while the piano ticks above a held A. The run goes B flat, C, and the reveal lands on D major with the
long note rising D, E, F#. The tune then climbs B, C#, D, E, F# to the top of the piece, the motif's own
F# A E in the last bar of the climax (wide: bar 20, second beat), and the suspended D over the dominant falls
to C#. The strings stop on a chord of D while the picture turns to night; the piano closes alone, and only
its last note brings the motif home.

Dynamics are part of the notes: `curve` sets loudness and touch by bar (soft and loud recordings are
blended), `lean` holds the middle of a bar back by up to 60 ms while the bar lines stay exact. `breath` lifts
the strings' bows before a new section, 150 ms before the reveal, so that the section starts with a real
bow stroke. `ahead` lets the first violins play 35 ms early, because their high notes speak late. `pedal`
names the beats inside a bar where the harmony changes and the piano's pedal with it.

## Rebuild

```sh
# 1. fetch what CREDITS.md names into SRC_DIR: salamander/, vsco/, hall/, and fx/ with the
#    recordings named by key (e.g. fx/train_medford.mp3)
# 2. each cut: WAV (48 kHz, 24-bit), AAC in .m4a, stems, a report; --video also muxes the film
python3 tools/teaser/sound/mix.py SRC_DIR OUT_DIR --cut wide [--video OUT/wide.mp4]
python3 tools/teaser/sound/mix.py SRC_DIR OUT_DIR --cut tall [--video OUT/tall.mp4]
```

Needs ffmpeg (6.x), numpy and scipy, about 3 GB of memory and 3 to 6 minutes for a cut. `--again` keeps the
music from the last run's stems and mixes only the real sounds anew (half a minute). The same input gives
the same samples: small differences in time and touch come from a fixed seed.

The master is set to -16 LUFS integrated with true peak at most -1.5 dBTP (measured with ffmpeg's
`ebur128`; `OUT_DIR/<cut>-sound.json` has the numbers for the WAV and the AAC, and the second of every cue).
The loudness rises from about -25 LUFS at the start to about -10 in the reveal.

## Cue sheet

Each cue puts one moment of a recording on a beat: `at` is `[bar, beat]` (beat 0 is the bar line), `hit`
the second in the recording that sounds there, `from` and `to` the seconds before and after it. `gain` in
dB, `env` gain points in dB round the hit, `hp` / `lp` in Hz, `eq` as `[Hz, dB, Q]`, `rate` speed and pitch
together (the bell is lowered to D, so that it belongs to the chords round it), `pan`, `width`, `fade_in` /
`fade_out` (equal-power). Cues on the bus `place` stand in front and the music dips under them; those on
`beds` are the air behind and dip under the music.
