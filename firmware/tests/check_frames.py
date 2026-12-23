"""Decodes what test_usb_stream wrote, with the real PC code. Args: file, frames the firmware dropped."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "software/acquisition"))
from framing import Decoder  # noqa: E402

data = pathlib.Path(sys.argv[1]).read_bytes()
BASE = 0x01FEFF00  # first counter value in test_usb_stream.c
dec = Decoder()
frames = [f for i in range(0, len(data), 11) for f in dec.feed(data[i : i + 11])]
four = [f for f in frames if len(f.samples) == 4]
eight = [f for f in frames if len(f.samples) == 8]
assert dec.skipped_bytes == 0 and len(four) + len(eight) == len(frames)
assert dec.lost == int(sys.argv[2]) > 0, (dec.lost, sys.argv[2])
assert dec.restarts == 1
assert four[0].index == BASE + 5
assert four[-1].index == BASE + 420  # 421 was waiting when the port closed: must not be sent
assert [f.index for f in eight] == list(range(50))
assert (four[0].rate_sps, four[0].gain) == (250, 24) and (eight[0].rate_sps, eight[0].gain) == (1000, 12)
assert (four[0].input, eight[0].input) == ("electrode", "test")
for f in frames:
    i = f.index - (BASE if f in four else 0)
    want = [-0x800000 + i if n & 1 else 0x7FFFFF - i * (n + 1) for n in range(len(f.samples))]
    assert f.samples == want, f
    assert (f.lead_off_p, f.lead_off_n) == (i & 255, i >> 8 & 255)
print("firmware frames decode correctly on the PC side")
