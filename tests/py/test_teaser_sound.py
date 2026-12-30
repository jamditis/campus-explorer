"""The pure parts of tools/teaser/sound: notes, clock, cues, fades, ducking, credits."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOUND = ROOT / "tools" / "teaser" / "sound"
sys.path.insert(0, str(SOUND))

import mix  # noqa: E402
import score  # noqa: E402

SCORE = json.loads((SOUND / "score.json").read_text())
CUES = json.loads((SOUND / "cues.json").read_text())


class Master(unittest.TestCase):
    def run_master(self, loudness):
        """master() with a meter that reads what it is told, and a limiter that only counts."""
        limited, kept = [], (mix.limit, mix.measure, mix.write_wav, mix.os.remove)
        reads = iter(loudness)
        mix.limit = lambda x, tp: (limited.append((float(x[0, 0]), tp)), (x, 0.0))[1]
        mix.measure = lambda path: {"integrated_lufs": next(reads)}
        mix.write_wav, mix.os.remove = (lambda *a, **k: None), (lambda path: None)
        try:
            return mix.master(np.ones((4, 2), np.float32), ".", -16.0, -1.5)[1], limited
        finally:
            mix.limit, mix.measure, mix.write_wav, mix.os.remove = kept

    def test_the_limiter_works_even_when_the_loudness_is_right_at_once(self):
        notes, limited = self.run_master([-16.0])
        self.assertEqual(limited, [(1.0, -1.85)])
        self.assertEqual(notes["gain_db"], 0)

    def test_gain_until_the_loudness_is_met(self):
        notes, limited = self.run_master([-22.0, -16.5, -16.02])
        self.assertEqual(len(limited), 3)
        self.assertAlmostEqual(notes["gain_db"], 6.5)


class Notes(unittest.TestCase):
    def test_note_names(self):
        self.assertEqual(score.midi("C4"), 60)
        self.assertEqual(score.midi("Bb1"), score.midi("A#1"))
        self.assertEqual(score.midi("F#6"), 90)

    def test_a_bar_is_read_with_its_rests_and_chords(self):
        got, beats = score.parse_bar("-:2 F#4:1 D3+A3:1")
        self.assertEqual(got, [(2.0, 1.0, (66,)), (3.0, 1.0, (50, 57))])
        self.assertEqual(beats, 4)

    def test_every_bar_is_full_and_inside_the_cut(self):
        for name, cut in SCORE["cuts"].items():
            for voice, bars in cut["parts"].items():
                self.assertIn(voice, SCORE["voices"])
                for bar, text in bars.items():
                    self.assertAlmostEqual(score.parse_bar(text)[1], 4, msg=f"{name} {voice} {bar}")
                    self.assertTrue(1 <= int(bar) <= cut["bars"])

    def test_the_piece_ends_alone_on_d(self):
        for cut in SCORE["cuts"].values():
            last = str(cut["bars"])
            left = {v for v, bars in cut["parts"].items() if last in bars}
            self.assertEqual(left, {"pm", "pa"})
            self.assertEqual(score.parse_bar(cut["parts"]["pm"][last])[0][0][2][0] % 12, 2)


class Clock(unittest.TestCase):
    def test_bar_lines_and_length(self):
        self.assertAlmostEqual(score.seconds(18, 0), 56.6667, places=4)
        for name, length in (("wide", 76.6667), ("tall", 30)):
            got = SCORE["cuts"][name]["bars"] * 240 / SCORE["tempo"]
            self.assertAlmostEqual(got, length, places=4)

    def test_leaning_holds_the_middle_back_and_never_a_bar_line(self):
        lean = {"3": 60}
        self.assertEqual(score.seconds(3, 0, lean=lean), score.seconds(3, 0))
        self.assertEqual(score.seconds(3, 4, lean=lean), score.seconds(4, 0))
        self.assertAlmostEqual(score.seconds(3, 2, lean=lean) - score.seconds(3, 2), 0.06)

    def test_the_strings_breathe_only_before_the_bars_named(self):
        cut = {"breath": {"18": 150}}
        self.assertAlmostEqual(score.breath(cut, score.seconds(18, 0)), 0.15)
        self.assertEqual(score.breath(cut, score.seconds(17, 0)), 0)
        self.assertEqual(score.breath(cut, score.seconds(18, 1)), 0)

    def test_the_pedal_changes_with_the_harmony(self):
        cut = {"pedal": {"22": [2]}}
        self.assertAlmostEqual(score.pedal_up(cut, 22, 0), score.seconds(22, 2))
        self.assertAlmostEqual(score.pedal_up(cut, 22, 2), score.seconds(23, 0))
        self.assertAlmostEqual(score.pedal_up(cut, 21, 0), score.seconds(22, 0))

    def test_thunder_and_bell_stand_where_the_picture_expects_them(self):
        want = {
            ("wide", "thunder"): 30.8333,
            ("wide", "bell"): 49.1667,
            ("tall", "thunder"): 10.8333,
            ("tall", "bell"): 15.8333,
        }
        for (cut, name), at in want.items():
            cue = next(c for c in CUES["cuts"][cut] if c["id"] == name)
            self.assertAlmostEqual(mix.cue_times(cue)[1], at, places=4)


class Signal(unittest.TestCase):
    def test_equal_power_fades_sum_to_unit_power(self):
        a, b = mix.fade_curve(480, "in"), mix.fade_curve(480, "out")
        self.assertTrue(np.allclose(a**2 + b**2, 1.0, atol=1e-6))
        self.assertLess(a[0], 0.01)

    def test_envelope_interpolates_in_db(self):
        g = mix.envelope([[0, 0], [1, -20]], 48001)
        self.assertAlmostEqual(float(g[0]), 1.0, places=5)
        self.assertAlmostEqual(float(g[24000]), 10 ** (-10 / 20), places=4)

    def test_duck_dips_only_while_key_is_loud(self):
        key = np.zeros(48000 * 3, np.float32)
        key[48000 : 48000 + 4800] = 0.5
        g = mix.duck_gain(key, 6.0)
        self.assertAlmostEqual(float(g[1000]), 1.0, places=4)
        self.assertLess(float(g[48000 + 4000]), 10 ** (-3 / 20))
        self.assertGreater(float(g[-1]), 0.99)
        self.assertGreaterEqual(float(g.min()), 10 ** (-6 / 20) - 1e-4)

    def test_off_pitch_finds_a_flat_note(self):
        t = np.arange(96000) / 48000
        tone = np.sin(2 * np.pi * 440 * 2 ** (-12 / 1200) * t)
        self.assertAlmostEqual(score.off_pitch(tone, 440, (1,)), -12, delta=1)

    def test_a_slow_slide_is_straightened_and_vibrato_kept(self):
        t = np.arange(48000 * 4) / 48000
        cents = -30 * np.exp(-t) + 15 * np.sin(2 * np.pi * 6 * t)
        tone = np.sin(2 * np.pi * np.cumsum(880 * 2 ** (cents / 1200)) / 48000)
        got = score.steady(np.stack([tone, tone], 1).astype(np.float32), 880)[:, 0]
        self.assertLess(abs(score.off_pitch(got[9600:33600], 880, (1,))), 3)
        phase = np.unwrap(
            np.angle(np.fft.ifft(np.where(np.arange(len(got)) < len(got) // 2, np.fft.fft(got), 0)))
        )
        wave = np.diff(phase[::480]) * 100 / (2 * np.pi)
        self.assertGreater(np.ptp(1200 * np.log2(wave[50:300] / 880)), 20)


class CueSheet(unittest.TestCase):
    def test_every_cue_has_a_bus_and_lies_in_its_cut(self):
        for name, cues in CUES["cuts"].items():
            end = SCORE["cuts"][name]["bars"] * 10 / 3
            for c in cues:
                t0, at, t1 = mix.cue_times(c)
                self.assertIn(c["bus"], mix.BUSES, c)
                self.assertTrue(-1e-6 <= t0 + 1.5 and t0 <= at < t1 <= end + 1e-3, c)

    def test_every_source_is_credited(self):
        text = (SOUND / "CREDITS.md").read_text()
        for cues in CUES["cuts"].values():
            for c in cues:
                self.assertIn(f"`{c['key']}`", text)


if __name__ == "__main__":
    unittest.main()
