import csv
import json
import pathlib
import tempfile
import unittest

import numpy as np

from eegstudio import checks, dsp
from eegstudio.recorder import Recorder
from eegstudio.session import Block, History, Settings

RATE = 250
rng = np.random.default_rng(1)


def noise(rms, seconds=10, channels=4):
    return rng.normal(0, rms, (seconds * RATE, channels))


def sine(hz, amplitude, seconds=10):
    return amplitude * np.sin(2 * np.pi * hz * np.arange(seconds * RATE) / RATE)[:, None]


class Dsp(unittest.TestCase):
    def test_filter_removes_mains_and_offset_and_keeps_alpha(self):
        out = dsp.LiveFilter(RATE, 1)(sine(10, 20) + sine(50, 200) + 50_000)[3 * RATE :]
        self.assertAlmostEqual(out.std(), 20 / 2**0.5, delta=0.7)
        self.assertLess(abs(out.mean()), 0.5)

    def test_filter_gives_the_same_result_in_blocks(self):
        x = noise(5) + 1000
        whole, f = dsp.LiveFilter(RATE, 4)(x), dsp.LiveFilter(RATE, 4)
        np.testing.assert_allclose(np.concatenate([f(b) for b in np.array_split(x, 77)]), whole)

    def test_filter_at_every_rate(self):
        for rate in (250, 500, 1000, 2000, 4000):
            out = dsp.LiveFilter(rate, 1)(np.full((rate * 5, 1), 187_000.0))
            self.assertLess(abs(out).max(), 1, rate)

    def test_band_rms(self):
        self.assertAlmostEqual(dsp.band_rms(sine(10, 20), RATE, 8, 12)[0], 20 / 2**0.5, delta=0.3)

    def test_history_keeps_the_newest(self):
        h = History(1, 100)
        for i in range(0, 1000, 7):
            h.add(np.arange(i, i + 7)[:, None])
            np.testing.assert_array_equal(h.last(500)[:, 0], np.arange(max(0, i + 7 - 100), i + 7))
        h.add(np.arange(5000, 5300)[:, None])
        self.assertEqual((len(h.last(100)), h.last(1)[0, 0]), (100, 5299))


class Checks(unittest.TestCase):
    def good(self, result):
        return [g for _, _, g in result.rows]

    def test_noise(self):
        x = noise(0.14) + [100, -50, 20, 3000]
        self.assertTrue(checks.noise(x, RATE).ok)
        x[:, 2] *= 1
        x[:, 2] += noise(2.9)[:, 2]
        result = checks.noise(x, RATE)
        self.assertEqual((result.ok, self.good(result)), (False, [True, True, False, True]))
        self.assertIn("Only channel 3", result.hints[0])
        self.assertIn("All channels", checks.noise(noise(3), RATE).hints[0])

    def test_test_signal(self):
        t = np.arange(8 * RATE) / RATE
        wave = np.where((t * checks.TEST_SIGNAL_HZ) % 1 < 0.5, 1875, -1875)[:, None] * np.ones(4) + noise(0.14, 8)
        self.assertTrue(checks.test_signal(wave, RATE).ok)
        self.assertIn("reference", checks.test_signal(wave * 0.8, RATE).hints[0])
        self.assertIn("differ", checks.test_signal(wave * [1, 1, 0, 1], RATE).hints[0])
        self.assertIn("No channel", checks.test_signal(wave * 0, RATE).hints[0])
        self.assertFalse(checks.test_signal(np.repeat(wave, 2, axis=0), RATE).ok)  # half the frequency

    def test_input_path(self):
        x = noise(0.3) + sine(50, 5) + 100
        self.assertTrue(checks.input_path(x, RATE).ok)
        x[:, 1] += noise(4)[:, 1]
        result = checks.input_path(x, RATE)
        self.assertEqual(self.good(result), [True, False, True, True])
        self.assertIn("J4 pin 3, R26, C56, U10, U3 pin 14", result.hints[0])
        self.assertIn("reference path", checks.input_path(noise(9), RATE).hints[0])

    def test_input_parts_match_the_schematic(self):
        self.assertEqual(checks.input_parts(0), "J4 pin 1, R25, C55, U10, U3 pin 16")
        self.assertEqual(checks.input_parts(7), "J4 pin 15, R32, C62, U11, U3 pin 2")

    def test_contact(self):
        x = noise(10) + 5000
        x[:, 3] = noise(0.2)[:, 3]
        self.assertTrue(checks.contact(x, RATE).ok)
        x[:, 0] = 187_499
        x[:, 1:2] += sine(50, 300)
        result = checks.contact(x, RATE)
        self.assertEqual(self.good(result), [False, False, True, True])
        self.assertIn("not connected", result.rows[0][1])
        self.assertIn("50 Hz", result.rows[1][1])
        self.assertFalse(checks.contact(noise(0.2), RATE).ok)  # everything tied to REF is no electrode

    def test_alpha(self):
        opened = noise(5, 15)
        closed = noise(5, 15) + sine(10, 20, 15) * [1, 0, 0, 0]
        result = checks.alpha(opened, closed, RATE)
        self.assertEqual((result.ok, self.good(result)), (True, [True, False, False, False]))
        self.assertFalse(checks.alpha(opened, noise(5, 15), RATE).ok)


class Recording(unittest.TestCase):
    def test_file_contents(self):
        settings = Settings("electrode", 24, 250)
        uv = np.arange(8.0).reshape(2, 4)
        with tempfile.TemporaryDirectory() as folder:
            r = Recorder("a/b ../c", "gel, żółty", True, pathlib.Path(folder))
            r.add(Block(np.array([100, 101]), uv, [(0, 0), (1, 2)], settings, False))
            r.mark("blink")
            r.mark("again")
            r.add(Block(np.array([104, 105]), uv, [(0, 0)] * 2, settings, False))  # 102, 103 lost
            r.close()
            self.assertEqual(r.path.parent, pathlib.Path(folder))
            rows = list(csv.DictReader(r.path.read_text(encoding="utf-8").splitlines()))
            info = json.loads(r.path.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual([row["index"] for row in rows], ["100", "101", "104", "105"])
        self.assertEqual([row["time_s"] for row in rows], ["0.000000", "0.004000", "0.016000", "0.020000"])
        self.assertEqual([row["marker"] for row in rows], ["", "", "blink; again", ""])
        self.assertEqual((rows[1]["ch4_uV"], rows[1]["lead_off_n"]), ("7.0000", "2"))
        self.assertEqual((info["samples"], info["lost_samples"], info["notes"], info["simulated"]), (4, 2, "gel, żółty", True))
        self.assertEqual(info["markers"], [{"time_s": 0.016, "text": "blink"}, {"time_s": 0.016, "text": "again"}])
