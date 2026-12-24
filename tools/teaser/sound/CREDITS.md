# Trailer soundtrack: credits and licences

The music was written for this film (`score.json`) and is played by a program from the recorded instruments
below. The other sounds are recordings of real places and events. `mix.py` cuts, filters, fades, pans and sums
them; the piano, strings and drums are also brought to pitch, and the bell is lowered by a semitone.

Each licence was checked on the source's own page on 2026-12-24, the day the files were fetched.

Three sources need the credit given for them (CC BY 3.0 and 4.0). Everything else is in the public domain
(CC0 or the Public Domain Mark) and is credited anyway.

## Credit block to publish with the film

Put this text in the video description, or on the end card, wherever the film is published:

> Piano: Salamander Grand Piano V3 by Alexander Holm, CC BY 3.0
> (https://creativecommons.org/licenses/by/3.0/), adapted. Strings and drums: VSCO 2 Community Edition by
> Versilian Studios, CC0. Hall: impulse responses of the Arvedi Auditorium, Cremona, by F. Miotello, G. Greco,
> P. Ostan, F. Del Gaudio, L. Comanducci, R. Malvermi, M. Pezzoli and F. Antonacci, CC BY 4.0
> (https://creativecommons.org/licenses/by/4.0/, https://doi.org/10.5281/zenodo.20098848), adapted.
>
> "Aronow Pl, Mahwah, NJ - Nocturnal Insect Chorus" by SoundHunter, radio aporee ::: maps
> (https://archive.org/details/aporee_54306_62112), CC BY 3.0, excerpted and filtered. Other field recordings by
> Bagel_Sandwich, plenilunix and Peter Cusack, radio aporee ::: maps, and sound effects from the USC School of
> Cinematic Arts libraries, via the Internet Archive.

## Instruments and hall

| Folder | What | Author | Source | Licence |
|---|---|---|---|---|
| `salamander/` | Salamander Grand Piano V3 (Yamaha C5, 16 velocity layers; layers 4, 6, 8, 10 and 12 used), 44.1 kHz 16-bit | Alexander Holm | https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html, file `SalamanderGrandPianoV3+20161209_44khz16bit.tar.xz` | CC BY 3.0 (on the page and in the archive's README) |
| `vsco/` | VSCO 2 Community Edition: violin, viola and cello sections, solo violin, solo contrabass, timpani, bass drum, cymbals | Versilian Studios (Sam Gossner, Simon Dalzell and others) | https://versilian-studios.com/vsco-community/, files from https://github.com/sgossner/VSCO-2-CE (commit 44030090) | CC0 1.0 (on the page and in the repository's `LICENSE`) |
| `hall/` | "The Sound of the Violin's Home: A Higher-Order Room Impulse Response Dataset of the Arvedi Auditorium", `rir-S0` to `rir-S4` at seats A405 and A414 | Miotello, Greco, Ostan, Del Gaudio, Comanducci, Malvermi, Pezzoli, Antonacci | https://doi.org/10.5281/zenodo.20098848 | CC BY 4.0 |

## Real sounds

Keys are the names used in `cues.json` and the file names in `SRC_DIR/fx/`.

| Key | Recording | Author (as listed) | Source | Licence |
|---|---|---|---|---|
| `train_medford` | "West Medford, Medford, MA, USA - outbound Lowell commuter rail arrives" (2012-05-17) | Bagel_Sandwich | https://archive.org/details/aporee_13660_15930 | Public Domain Mark |
| `dawn_fishkill` | "Town of Fishkill, New York - Morning birds in Fishkill" | plenilunix | https://archive.org/details/aporee_72177_84281 | Public Domain Mark |
| `bell_nottingham` | "Cheapside, Nottingham NG1, UK - The impressive Exchange bell strikes 12, trams pass by" (2018-01-06) | Peter Cusack | https://archive.org/details/aporee_39079_44636 | Public Domain Mark |
| `insects_mahwah` | "Aronow Pl, Mahwah, NJ 07430, USA - Nocturnal Insect Chorus" (2021-08-23) | SoundHunter | https://archive.org/details/aporee_54306_62112 | CC BY 3.0 |
| `rain_heavy` | R10-04 Heavy Rain and Wind | USC School of Cinematic Arts, Red Library | https://archive.org/details/Red_Library_Nature_Rain | CC0 1.0 |
| `thunder_clap` | R30-28 Classic Thunder Clap | USC School of Cinematic Arts, Red Library | https://archive.org/details/Red_Library_Nature_Rain | CC0 1.0 |
| `wind_winter` | R27-28 Big Cold Winter Wind | USC School of Cinematic Arts, Red Library | https://archive.org/details/Red_Library_Nature_Wind | CC0 1.0 |
| `thunder_dull` | THUN Thunderclap; strong but dull | USC School of Cinematic Arts, SSE Library | https://archive.org/details/SSE_Library_WEATHER | CC0 1.0 |
| `thunder_far` | THUN Thunder; long distant rolling sound | USC School of Cinematic Arts, SSE Library | https://archive.org/details/SSE_Library_WEATHER | CC0 1.0 |
| `train_50mph` | TRNClak Train wheel clicks at 50 mph | USC School of Cinematic Arts, SSE Library | https://archive.org/details/SSE_Library_TRAINS | CC0 1.0 |

The train, the bell and the birds were recorded elsewhere: they stand for the sounds of the campus and are
not recordings of it.
