"""Decodes what test_ads_task sent and checks the settings changes with the real PC code."""

import itertools
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "software/acquisition"))
from framing import Decoder  # noqa: E402

dec = Decoder()
frames = dec.feed(pathlib.Path(sys.argv[1]).read_bytes())
runs = []
for f in frames:
    if f.index == 0:
        runs.append([])
    runs[-1].append(f)
    assert f.samples == [1000, 2000, 3000, 4000]
settings = [{(f.input, f.gain, f.rate_sps) for f in r} for r in runs]
assert settings == [
    {("electrode", 24, 250)},
    {("short", 12, 1000)},  # command
    {("short", 12, 1000)},  # chip stopped: power-cycled, settings kept
    {("test", 12, 1000)},  # command changes only the input
], settings
assert (dec.lost, dec.skipped_bytes, dec.restarts) == (0, 0, 3)
assert 250 <= len(runs[0]) <= 256 and 970 <= len(runs[1]) <= 1000, [len(r) for r in runs]
print("settings change cleanly:", [len(list(g)) for _, g in itertools.groupby(frames, lambda f: f.input)])
