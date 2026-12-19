# Ambient sound: sources and licences

The viewer's ambient sound (`viewer/sound.js`) plays four loops cut from field recordings made by people with
microphones. Every recording is in the public domain: the Public Domain Mark 1.0, chosen by the uploader on
radio aporee ::: maps and kept on the Internet Archive, or a work of the US government. None needs a credit;
they are credited here anyway. Each licence was checked on the item's own page on 2026-11-29, the day the files
were fetched.

| File | Recording | Recordist (as listed) | Source | Licence |
|---|---|---|---|---|
| `birds` | "Town of Fishkill, New York - Morning birds in Fishkill" (2026-05-16, sunrise), file `081626OldTownRoadExt.mp3`, 64 to 97 s | plenilunix | https://archive.org/details/aporee_72177_84281 | Public Domain Mark 1.0 |
| `insects` | "Downe, NJ, USA - night field crossing" (2016-08-22, 9:30 pm), file `16082202mp3.mp3`, 434 to 461 s | soma611 | https://archive.org/details/aporee_33186_38154 | Public Domain Mark 1.0 |
| `traffic` | "Lithuania, the hum of highway" (2020-04-18), file `birdswithdistantroad.flac`, 148 to 175 s | alas23/sala | https://archive.org/details/aporee_48508_55214 | Public Domain Mark 1.0 |
| `wind` | "Soundscape - Lower Geyser Basin (Strong Wind)", Yellowstone National Park Sound Library (2015-03-21), file `03-Soundscape---Lower-Geyser-Basin-Strong-Wind.mp3`, 170 to 197 s | NPS / Peter Comley | https://archive.org/details/nps-yell-sounds-soundscapes | Public domain, work of the US government (17 U.S.C. 105) |

Public Domain Mark: https://creativecommons.org/publicdomain/mark/1.0/. The Yellowstone sound library page
(https://www.nps.gov/yell/learn/photosmultimedia/soundlibrary.htm) asks for a credit to the "National Park
Service" where appropriate: this file gives it.

## How the loops are made

Each loop is mono, cut from the stretch of its recording with the steadiest level and fewest sudden sounds
(scanned second by second), filtered, levelled to -20 dBFS RMS (peaks under -1 dBFS) and made seamless by
cross-fading the 3 s after its end into its start (equal power). Filters: birds and insects high-passed at 900 Hz
and 1.2 kHz (no wind rumble or traffic under them); traffic low-passed at 650 Hz (the birds in that recording
go, the distant road stays); wind low-passed at 1 kHz.

Each loop is stored twice: Opus in WebM (`.webm`, 24 kbit/s for birds and insects, 16 kbit/s for traffic and
wind) and AAC in MP4 (`.m4a`, same rates) for browsers without Opus (Safari on iOS); both at 48 kHz.

| Loop | Length | `.webm` | `.m4a` |
|---|---|---|---|
| birds | 30 s | 90,335 B | 87,891 B |
| insects | 24 s | 81,040 B | 77,429 B |
| traffic | 24 s | 55,555 B | 54,251 B |
| wind | 24 s | 53,418 B | 53,634 B |
| all eight files | | | 553,553 B |

A browser loads one format: 280 kB (Opus) or 273 kB (AAC), and only after the sound is turned on.

The sounds of the finds (`viewer/finds-moments.js`: the bell, the piano, footsteps, the crowd, the rink, the hawk's call and the train) are synthesised in the browser from oscillators and noise; they use no recording.
