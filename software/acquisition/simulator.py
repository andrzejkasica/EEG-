"""Fakes the EEG board so receiver.py can be tried without hardware.

Writes raw framed bytes to stdout — pipe into receiver.py:
    python3 simulator.py 200 | python3 receiver.py        # 200 samples, 4 channels
    python3 simulator.py 200 8 | python3 receiver.py      # 8 channels
"""

import math
import random
import sys

from framing import Frame, encode_frame, lsb_volts

FULL_SCALE_CODE = 2**23 - 1


def generate_sample_volts(t: float, channel: int) -> float:
    """Rough alpha-band-ish EEG signal (~20uV) plus noise, phase-offset per channel."""
    alpha = 20e-6 * math.sin(2 * math.pi * 10 * t + channel)
    noise = random.gauss(0, 5e-6)
    return alpha + noise


def frame_stream(num_frames: int, channels: int = 4, rate_sps: int = 250, gain: int = 24):
    for n in range(num_frames):
        t = n / rate_sps
        samples = []
        for ch in range(channels):
            volts = generate_sample_volts(t, ch)
            code = int(round(volts / lsb_volts(gain)))
            code = max(-FULL_SCALE_CODE - 1, min(FULL_SCALE_CODE, code))
            samples.append(code)
        yield encode_frame(Frame(n, samples, rate_sps, gain))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    channels = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    out = sys.stdout.buffer
    for frame in frame_stream(n, channels):
        out.write(frame)
    out.flush()
