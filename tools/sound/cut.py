"""Cut the viewer's sound files (viewer/sound/) from public-domain recordings.

    python tools/sound/cut.py --src DIR [--only NAME ...]

`DIR` keeps the downloaded recordings and stays outside the repository. Each entry of `BEDS` becomes
a seamless mono loop, each entry of `CLIPS` a file with one or more takes and their places in
`viewer/sound/clips.json`. The sources and their licences are in viewer/sound/CREDITS.md.
Needs ffmpeg (libopus), numpy and scipy.
"""

import argparse
import json
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfiltfilt, stft

RATE = 48000
OUT = Path(__file__).resolve().parents[2] / "viewer" / "sound"
FADE = 3.0  # seconds of cross-fade that make a loop seamless
GAP = 0.15  # silence round each take of a clip: a codec's delay never cuts into one
IA = "https://archive.org/download/"
NPS = "https://www.nps.gov/nps-audiovideo/legacy/mp3/"

# name: (source, from second, loop length, (high-pass, low-pass) in Hz, kbit/s)
BEDS = {
    "spring": (IA + "aporee_50393_57477/PondLife.flac", 35.4, 37.0, (2200, None), 24),
    "cicadas": (IA + "aporee_61614_70865/STE00320230913210415.flac", 20.0, 22.0, (3300, None), 24),
    "crickets": (
        IA + "aporee_63701_73371/1071ABNEWYORKcicadasandsirenson230904labourdayat0230.flac",
        9.5,
        24.0,
        (2700, None),
        24,
    ),
    "peepers": (IA + "aporee_27503_31706/03Track3leospeepers.mp3", 25.2, 13.6, (700, None), 24),
    "winter": (
        IA + "aporee_27276_31427/VassarFarm1230Feb222015FreshSnowSunnyAfternoon.mp3",
        19.5,
        34.0,
        (900, None),
        24,
    ),
    "leaves": (
        IA + "aporee_37709_43165/HPChouposdacharcadavinha21ago17.mp3",
        62.5,
        20.0,
        (500, None),
        24,
    ),
    "dry": (IA + "aporee_16988_19781/lapai1450.mp3", 10.0, 22.0, (1100, None), 24),
    "hall": (IA + "aporee_39541_45194/ZOOM230001.flac", 25.5, 36.0, (120, 7000), 24),
    "lobby": (
        IA + "aporee_16652_30316/CAgalleriaAcapellaholidayconcertintermission.flac",
        72.0,
        28.0,
        (150, 7000),
        24,
    ),
    "train": (IA + "aporee_50783_57917/03Train3.mp3", 344.4, 5.6, (40, 1700), 24),
}

# name: (source, [(from second, length), ...], (high-pass, low-pass) in Hz,
#        noise gate floor in dB or None)
CLIPS = {
    "robin": (
        NPS + "imr/avElement/yell-YELLAMRO20160506SM3.mp3",
        [(7.8, 6.1), (18.0, 5.3), (26.3, 7.7)],
        (1700, 6000),
        10,
    ),
    "sparrow": (
        IA + "aporee_50393_57477/PondLife.flac",
        [(40.8, 3.9), (52.2, 3.8), (61.1, 3.1)],
        (3950, 7500),
        10,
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
    ),
    "flicker": (NPS + "nri/avElement/nri-NorthernFlickerYOSE.mp3", [(0.1, 4.0)], (1900, None), 8),
    "killdeer": (NPS + "nri/avElement/nri-KILLDEER1.mp3", [(0.05, 3.4)], (1800, None), 10),
    "owl": (IA + "aporee_33635_38699/16092802.mp3", [(88.8, 3.0), (205.7, 2.6)], (290, 470), 14),
    "arrival": (IA + "aporee_50783_57917/03Train3.mp3", [(333.0, 25.0)], (60, None), None),
    "snow": (IA + "aporee_26153_30236/snowwalkchewstreet.flac", [(37.0, 18.0)], (500, None), None),
    "door": (
        IA + "aporee_22827_26494/MuseumFolkwangEingangDoopelturen.mp3",
        [(15.42, 1.0), (23.38, 1.1), (106.9, 1.0), (16.6, 1.0), (98.85, 1.0), (111.0, 1.0)],
        (70, None),
        None,
    ),
}


def fetch(url, folder):
    """The recording's file in `folder`, downloaded once."""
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
    """`x` with its steady background up to `floor_db` lower.

    Each frequency's own quiet level is its background.
    """
    _, _, z = stft(x, RATE, nperseg=2048, noverlap=1536)
    size = np.abs(z)
    noise = np.percentile(size, 30, axis=1, keepdims=True) * 1.8 + 1e-9
    gain = np.clip(1 - (noise / (size + 1e-9)) ** 2, 10 ** (-floor_db / 20), 1)
    kernel = np.ones(5) / 5
    gain = np.apply_along_axis(np.convolve, 1, gain, kernel, mode="same")
    gain = np.apply_along_axis(np.convolve, 0, gain, np.ones(3) / 3, mode="same")
    return istft(z * gain, RATE, nperseg=2048, noverlap=1536)[1][: len(x)]


def level(x, target_db, window=None):
    """`x` at `target_db` RMS (of its loudest `window` seconds when given), peaks under -1 dBFS."""
    if window:
        n = int(window * RATE)
        power = np.convolve(x**2, np.ones(n) / n, mode="same").max()
    else:
        power = np.mean(x**2)
    x = x * 10 ** (target_db / 20) / np.sqrt(power + 1e-12)
    return x * min(1, 10 ** (-1 / 20) / np.abs(x).max())


def loop(x, length, fade):
    """`x` as a seamless loop of `length` seconds.

    What follows its end fades into its start (equal power).
    """
    n, k = int(length * RATE), int(fade * RATE)
    out = x[:n].copy()
    t = np.linspace(0, np.pi / 2, k)
    tail = x[n : n + k]
    out[:k] = out[:k] * np.sin(t) + tail * np.cos(t)
    return out


def edges(x, seconds=0.03):
    """`x` faded in and out."""
    k = int(seconds * RATE)
    ramp = np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    x = x.copy()
    x[:k] *= ramp
    x[-k:] *= ramp[::-1]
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
    wanted = args.only or [*BEDS, *CLIPS]
    for name in (n for n in BEDS if n in wanted):
        url, start, length, cut, kbit = BEDS[name]
        fade = min(FADE, length / 4)
        x = band(read(fetch(url, args.src), start, length + fade + 0.1), *cut)
        write(name, level(loop(x, length, fade), -20), kbit)
    table = OUT / "clips.json"
    clips = json.loads(table.read_text()) if table.exists() else {}
    for name in (n for n in CLIPS if n in wanted):
        url, takes, cut, floor = CLIPS[name]
        path, parts, at, clips[name] = fetch(url, args.src), [np.zeros(int(GAP * RATE))], GAP, []
        for start, length in takes:
            before = min(start, 1.5)
            x = band(read(path, start - before, length + before + 1.5), *cut)
            x = x if floor is None else gate(x, floor)
            x = x[int(before * RATE) :][: int(length * RATE)]
            parts += [edges(level(x, -16, 0.05)), np.zeros(int(GAP * RATE))]
            clips[name].append([round(at, 3), round(len(x) / RATE, 3)])
            at += len(x) / RATE + GAP
        write(name, np.concatenate(parts), 32)
    table.write_text(json.dumps(dict(sorted(clips.items()))) + "\n")


if __name__ == "__main__":
    main()
