"""Cut the viewer's sound files (viewer/sound/) from field recordings.

    python tools/sound/cut.py --src DIR [--only NAME ...]

`DIR` keeps the recordings and stays outside the repository: what has an address is downloaded to
it, and the recording of the trains (`TRAINS`), which is not public, is put there by hand. Each
entry of `BEDS` becomes a mono stretch of steady sound that `viewer/sound-bed.js` plays in passages,
each entry of `CLIPS` a file with one or more takes and their places in `viewer/sound/clips.json`.
The sources and their licences are in viewer/sound/CREDITS.md.
Needs ffmpeg (libopus), numpy and scipy.
"""

import argparse
import json
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
import screech
from scipy.ndimage import maximum_filter1d, uniform_filter, uniform_filter1d
from scipy.signal import butter, istft, lfilter, sosfiltfilt, stft

RATE = 48000
OUT = Path(__file__).resolve().parents[2] / "viewer" / "sound"
LOUDNESS = -23.0  # LUFS of every bed
CALL = -20.0  # LUFS of the loudest 0.4 s of every take of a clip
CEILING = -2.0  # dBFS of the highest peak
CREST = (
    17.0,
    14.0,
    11.0,
)  # dB that a sudden noise may stand over the sound round it, first try first
SHELF = [1.0, -1.69065929318241, 0.73248077421585]  # of the loudness filter, at 48 kHz
GAP = 0.15  # silence round each take of a clip: a codec's delay never cuts into one
IA = "https://archive.org/download/"
NPS = "https://www.nps.gov/nps-audiovideo/legacy/mp3/"
TRAINS = "nj-transit.flac"  # no address: the owner's own recording of trains at stations
HB = IA + "ecolore-hamont-bioacoustic-observation-{0}/hamont-bioacoustic-observation-{0}.flac"

# name: (source, from second, length, (high-pass, low-pass) in Hz, kbit/s), or for a sound that
# swells and fades in its recording: (source, [(from second, length), ...], None, ...), the
# stretches at one level, each faded into the next
BEDS = {
    "birds": (IA + "aporee_72177_84281/081626OldTownRoadExt.mp3", 38.5, 62.0, (1800, 12000), 32),
    "insects": (IA + "aporee_33186_38154/16082202mp3.mp3", 434.0, 40.0, (2000, 9000), 32),
    "traffic": (IA + "aporee_48508_55214/birdswithdistantroad.flac", 25.0, 45.0, (90, 1500), 24),
    "wind": (
        IA + "nps-yell-sounds-soundscapes/03-Soundscape---Lower-Geyser-Basin-Strong-Wind.mp3",
        150.0,
        60.0,
        (80, 4000),
        24,
    ),
    "spring": (IA + "aporee_50393_57477/PondLife.flac", 20.0, 60.0, (2200, 12000), 32),
    "cicadas": (
        IA + "aporee_61614_70865/STE00320230913210415.flac",
        8.0,
        45.0,
        (3300, 9000),
        32,
    ),
    "crickets": (
        IA + "aporee_63701_73371/1071ABNEWYORKcicadasandsirenson230904labourdayat0230.flac",
        9.5,
        36.0,
        (2700, 9000),
        32,
    ),
    "peepers": (IA + "aporee_27503_31706/03Track3leospeepers.mp3", 8.0, 34.0, (700, 7000), 32),
    "winter": (
        IA + "aporee_27276_31427/VassarFarm1230Feb222015FreshSnowSunnyAfternoon.mp3",
        3.0,
        58.0,
        (900, 8000),
        32,
    ),
    "leaves": (
        IA + "aporee_37709_43165/HPChouposdacharcadavinha21ago17.mp3",
        62.0,
        35.0,
        (450, 9000),
        32,
    ),
    "dry": (IA + "aporee_16988_19781/lapai1450.mp3", 62.0, 45.0, (900, 10000), 32),
    "room": (
        IA + "aporee_70256_81861/AmsterdamFilmacademyStaircaseBinaural.wav",
        1.5,
        31.0,
        (70, 3000),
        24,
    ),
    "vent": (
        IA + "aporee_21178_24604/ClujHotelTranssylvaniaZimmerVentilation.mp3",
        64.0,
        18.0,
        (90, 3000),
        24,
    ),
    # the wheels of a train, and its locomotive
    "train": (TRAINS, [(107.6, 4.8), (28.0, 3.5), (149.7, 2.8)], None, (70, 9000), 21),
    "engine": (TRAINS, [(54.5, 4.1), (95.1, 2.6)], None, (45, 6000), 21),
    # soft rain on leaves, single drops under trees near the ear, a heavy shower, and rain on a
    # window as it is heard in a room
    "rain": (
        IA + "aporee_58350_66941/Langelandsoundofrainonleaves.mp3",
        44.0,
        70.0,
        (150, 8500),
        48,
    ),
    "drops": (IA + "aporee_34166_39273/Oct27Rain112116857PM.mp3", 8.0, 60.0, (250, 8000), 48),
    "downpour": (
        IA + "aporee_58354_66946/HeavyRain20221003201957.mp3",
        18.0,
        50.0,
        (90, 5500),
        48,
    ),
    "pane": (
        IA + "aporee_51783_60423/739UNIKRAKOWDekertaraindropsontheroofwindowglass2104030063.wav",
        15.0,
        60.0,
        (120, 7000),
        40,
    ),
    "crowd": (
        IA + "aporee_65154_75249/football20240903162614.mp3",
        29.2,
        17.5,
        (180, 3500),
        24,
    ),
    "rink": (IA + "aporee_64255_74139/PatinoirePteMatchHockey.mp3", 18.0, 40.0, (120, 5000), 24),
    # running water: a brook from a footbridge, and a fountain near by
    "brook": (IA + "aporee_27334_31487/BrookMP3.mp3", 20.0, 18.0, (150, 8000), 28),
    "fountain": (
        IA + "aporee_25048_29047/ScienceComplexWaterFountain.wav",
        120.0,
        18.0,
        (150, 9000),
        28,
    ),
}

# name: (source, [(from second, length), ...], (high-pass, low-pass) in Hz,
#        noise gate floor in dB or None, (fade in, fade out) in seconds when not 0.03)
CLIPS = {
    "robin": (
        NPS + "imr/avElement/yell-YELLAMRO20160506SM3.mp3",
        [(7.8, 6.1), (18.0, 5.3), (26.3, 7.7)],
        (1700, 6000),
        16,
    ),
    "sparrow": (
        IA + "aporee_50393_57477/PondLife.flac",
        [(40.8, 3.9), (52.2, 3.8), (61.1, 3.1)],
        (3950, 7500),
        16,
    ),
    "jay": (
        IA + "aporee_34263_39390/lakeside.mp3",
        [(92.7, 2.1), (100.5, 2.3), (107.1, 2.8)],
        (2300, None),
        12,
    ),
    "crow": (IA + "aporee_54704_62561/OUTRO024.mp3", [(10.9, 1.5)], (950, 5000), 12),
    "redwing": (
        NPS + "imr/avElement/yell-YELLredwingedblackbird20150427.mp3",
        [(4.7, 1.3), (9.7, 1.1), (16.0, 1.8)],
        (1800, None),
        10,
    ),
    "geese": (
        NPS + "imr/avElement/yell-YELLCAGE20160914T04ms.mp3",
        [(8.3, 8.6)],
        (250, None),
        None,
        (0.3, 1.8),
    ),
    "flicker": (
        NPS + "nri/avElement/nri-NorthernFlickerYOSE.mp3",
        [(0.1, 4.0)],
        (1900, None),
        8,
        (0.05, 0.9),
    ),
    "killdeer": (
        NPS + "nri/avElement/nri-KILLDEER1.mp3",
        [(0.05, 3.4)],
        (1800, None),
        10,
        (0.03, 0.3),
    ),
    "owl": (
        IA + "aporee_33635_38699/16092802.mp3",
        [(88.8, 3.0), (205.7, 2.6)],
        (290, 470),
        14,
        (0.15, 0.4),
    ),
    "trainbell": (TRAINS, [(146.38, 2 * 0.735)], (1700, 9000), 12),  # two strokes, see ROUND
    # brakes that squeal, then two times the air that leaves them
    "trainbrake": (
        TRAINS,
        [(153.2, 2.3), (160.25, 1.2), (161.45, 1.15)],
        (200, None),
        None,
        (0.12, 0.6),
    ),
    "trainhorn": (
        TRAINS,
        [(102.48, 1.95), (194.38, 2.35), (225.62, 2.1)],
        (250, 9000),
        None,
        (0.06, 0.3),
    ),
    # near, at a middle distance, far off: weather-sound.js takes one by the distance of a strike
    "thunder": (
        IA + "aporee_28772_33142/MKEStorm201507180748.mp3",
        [(47.9, 24.0)],
        (25, None),
        None,
        (0.02, 9.0),
    ),
    "roll": (NPS + "nri/avElement/nri-Thunder.mp3", [(2.2, 26.0)], (25, 1800), None, (0.3, 9.0)),
    "rumble": (
        NPS + "imr/avElement/yell-Thunderandbirds140704.mp3",
        [(8.0, 20.0), (146.0, 20.0)],
        (25, 900),
        None,
        (2.0, 8.0),
    ),
    "wren": (
        HB.format(2234),
        [(5.85, 1.4), (9.1, 1.4), (12.3, 1.5), (19.1, 2.0)],
        (1900, 4200),
        20,
        (0.1, 0.3),
    ),
    "nuthatch": (
        HB.format(3782),
        [(8.2, 1.7), (21.6, 1.9), (25.9, 3.0)],
        (1850, 2400),
        20,
        (0.1, 0.3),
    ),
    "woodpecker": (HB.format(3678), [(2.85, 1.5)], (5600, 8600), 20, (0.05, 0.2)),
    "crows": (HB.format(1004), [(3.3, 4.1), (13.5, 2.4)], (1050, 2000), 18, (0.1, 0.4)),
    "bell": (
        IA + "aporee_26438_30528/HassBellTower.mp3",
        [(74.9, 5.5)],
        (180, 4500),
        14,
        (0.03, 3.5),
    ),
    "hawk": (
        HB.format(3924),
        [(15.35, 1.7), (7.9, 1.5)],
        (1500, 8000),
        8,
        (0.1, 0.4),
    ),
    "practice": (
        IA + "aporee_71918_83986/ESCALERAS20260428123628.flac",
        [(33.0, 45.0), (82.0, 48.0)],
        (160, 5000),
        None,
        (1.0, 2.0),
    ),
    "singers": (
        IA + "aporee_13789_16096/tiranaconservatory.mp3",
        [(41.0, 38.0)],
        (200, 5000),
        None,
        (1.0, 2.0),
    ),
    "door": (
        IA + "aporee_22827_26494/MuseumFolkwangEingangDoopelturen.mp3",
        [(15.42, 1.0), (23.38, 1.1), (106.9, 1.0), (16.6, 1.0), (98.85, 1.0), (111.0, 1.0)],
        (70, None),
        None,
    ),
}


# clips that go round without a seam: a whole number of strokes, faded into themselves, and a little
# of the other end before and after, so that the delay of a codec does not open a gap
ROUND = {"trainbell"}
SEAM = 0.1  # seconds

# name: takes that are made in code, not recorded
MADE = {"screech": screech.takes}


def fetch(url, folder):
    """The recording's file in `folder`, downloaded once if it has an address."""
    if "://" not in url:
        return folder / url
    path = folder / url.rsplit("/", 1)[1]
    if not path.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "reference-check/1.0"})
        with urllib.request.urlopen(request, timeout=120) as reply:
            path.write_bytes(reply.read())
    return path


def read(path, start, length):
    """`length` seconds of a recording from `start`, mono."""
    command = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", str(path)]
    raw = subprocess.run(
        [*command, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(raw.stdout, np.float32).astype(np.float64)


def band(x, high, low):
    """`x` without what lies under `high` and over `low` hertz."""
    if high:
        x = sosfiltfilt(butter(4, high, "highpass", fs=RATE, output="sos"), x)
    if low:
        x = sosfiltfilt(butter(4, low, "lowpass", fs=RATE, output="sos"), x)
    return x


def gate(x, floor_db):
    """`x` with the steady noise behind the call taken down, tone by tone, by `floor_db` at most.

    The noise of each tone is what its quiet moments have. Without this a far bird brings a patch
    of hiss that starts and stops with it.
    """
    _, _, z = stft(x, RATE, nperseg=1024, noverlap=768)
    power = uniform_filter(np.abs(z) ** 2, (3, 7))
    noise = uniform_filter1d(np.percentile(power, 30, axis=1), 5)[:, None]
    keep = np.clip(1 - 2.5 * noise / (power + 1e-20), 10 ** (-floor_db / 20), 1)
    y = istft(z * uniform_filter(keep, (3, 5)), RATE, nperseg=1024, noverlap=768)[1]
    return np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]


def loudness(x, loudest=False):
    """The loudness of `x`, or of its loudest 0.4 s, in LUFS (ITU-R BS.1770-4)."""
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], SHELF, x)
    y = lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y)
    size, step = int(0.4 * RATE), int(0.1 * RATE)
    total = np.concatenate([[0.0], np.cumsum(y**2)])
    at = np.arange(0, max(1, len(y) - size), step)
    power = (total[np.minimum(at + size, len(y))] - total[at]) / size
    if loudest:
        return -0.691 + 10 * np.log10(power.max() + 1e-12)
    power = power[power > 10 ** ((-70 + 0.691) / 10)]
    if not len(power):
        return -np.inf
    return -0.691 + 10 * np.log10(power[power > power.mean() / 10].mean())


def tame(x, crest_db):
    """`x` with its sudden peaks at most `crest_db` over the sound round them."""
    round_it = np.sqrt(np.maximum(0, uniform_filter1d(x**2, RATE // 2)) + 1e-12)
    over = np.abs(x) / (round_it * 10 ** (crest_db / 20))
    gain = 1 / np.maximum(1, maximum_filter1d(over, int(0.006 * RATE)))
    smooth = np.hanning(int(0.006 * RATE))
    return x * np.convolve(gain, smooth / smooth.sum(), mode="same")


def master(x, target=LOUDNESS, loudest=False):
    """`x` at `target` LUFS, its sudden peaks tamed until they stay under the ceiling."""
    for crest in CREST:
        y = tame(x, crest)
        y = y * 10 ** ((target - loudness(y, loudest)) / 20)
        if np.abs(y).max() <= 10 ** (CEILING / 20):
            break
    return y * min(1, 10 ** (CEILING / 20) / np.abs(y).max())


def even(x):
    """`x` without its slow swells; what comes and goes in a second or two, as bogies do, stays."""
    round_it = np.sqrt(np.maximum(0, uniform_filter1d(x**2, 5 * RATE // 2)) + 1e-12)
    return x * np.median(round_it) / round_it


def joined(path, stretches, cut, fade=0.5):
    """Stretches of a recording one after the other, equally loud, each faded into the next."""
    k, out = int(fade * RATE), None
    for start, length in stretches:
        x = even(band(read(path, start - 0.5, length + 1), *cut)[RATE // 2 :][: int(length * RATE)])
        x *= 10 ** ((LOUDNESS - loudness(x)) / 20)
        if out is not None:
            t = np.linspace(0, np.pi / 2, k)
            x[:k] = x[:k] * np.sin(t) + out[-k:] * np.cos(t)
            x = np.concatenate([out[:-k], x])
        out = x
    return out


def closed(x):
    """`x`, longer by SEAM than a round, as a round with SEAM of its other end on each side."""
    k = int(SEAM * RATE)
    t = np.linspace(0, np.pi / 2, k)
    body = x[:-k].copy()
    body[:k] = body[:k] * np.sin(t) + x[-k:] * np.cos(t)
    return np.concatenate([body[-k:], body, body[:k]])


def edges(x, fade_in=0.03, fade_out=0.03):
    """`x` faded in and out over so many seconds."""
    x = x.copy()
    for part, seconds in ((x, fade_in), (x[::-1], fade_out)):
        k = min(int(seconds * RATE), len(x))
        part[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return x


def write(name, x, kbit):
    """`x` as `name`.webm (Opus) and `name`.m4a (AAC)."""
    raw = x.astype(np.float32).tobytes()
    for suffix, codec in (
        (".webm", ["libopus", "-vbr", "on"]),
        (".m4a", ["aac", "-movflags", "+faststart"]),
    ):
        source = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-i",
            "-",
        ]
        target = [
            "-c:a",
            *codec,
            "-b:a",
            f"{kbit}k",
            "-map_metadata",
            "-1",
            str(OUT / (name + suffix)),
        ]
        subprocess.run([*source, *target], input=raw, check=True)


def recorded(url, takes, cut, floor, folder):
    """The takes of a clip out of its recording."""
    path = fetch(url, folder)
    for start, length in takes:
        before = min(start, 1.5)
        x = band(read(path, start - before, length + before + 1.5), *cut)
        x = x if floor is None else gate(x, floor)
        yield x[int(before * RATE) :][: int(length * RATE)]


def main():
    """Cut every file asked for and write the clips' table."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--src", type=Path, required=True, help="folder of the downloaded recordings"
    )
    parser.add_argument("--only", nargs="*", default=None, help="names to cut (default: all)")
    args = parser.parse_args()
    args.src.mkdir(parents=True, exist_ok=True)
    wanted = args.only or [*BEDS, *CLIPS, *MADE]
    for name in (n for n in BEDS if n in wanted):
        url, start, length, cut, kbit = BEDS[name]
        path = fetch(url, args.src)
        if isinstance(start, list):
            x = joined(path, start, cut)
        else:
            x = band(read(path, start - 0.5, length + 1), *cut)[RATE // 2 :][: int(length * RATE)]
        write(name, master(x), kbit)
    table = OUT / "clips.json"
    old = json.loads(table.read_text()) if table.exists() else {}
    clips = {name: takes for name, takes in old.items() if name in CLIPS or name in MADE}
    for name in (n for n in [*CLIPS, *MADE] if n in wanted):
        parts, at, clips[name] = [np.zeros(int(GAP * RATE))], GAP, []
        fades = CLIPS[name][4:] if name in CLIPS else ()
        if name in ROUND:
            url, takes, cut, floor = CLIPS[name]
            for x in recorded(url, [(a, n + SEAM) for a, n in takes], cut, floor, args.src):
                x = closed(master(even(x), CALL, loudest=True))
                parts += [x, np.zeros(int(GAP * RATE))]
                clips[name].append([round(at + SEAM, 3), round(len(x) / RATE - 2 * SEAM, 3)])
                at += len(x) / RATE + GAP
            write(name, np.concatenate(parts), 32)
            continue
        for x in recorded(*CLIPS[name][:4], args.src) if name in CLIPS else MADE[name]():
            parts += [
                edges(master(x, CALL, loudest=True), *(fades[0] if fades else ())),
                np.zeros(int(GAP * RATE)),
            ]
            clips[name].append([round(at, 3), round(len(x) / RATE, 3)])
            at += len(x) / RATE + GAP
        write(name, np.concatenate(parts), 32)
    table.write_text(json.dumps(dict(sorted(clips.items()))) + "\n")


if __name__ == "__main__":
    main()
