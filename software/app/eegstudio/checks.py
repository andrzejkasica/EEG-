"""Pass/fail rules of the guide. Each check gets raw microvolts and returns a Result."""

from dataclasses import dataclass, field

import numpy as np

from . import dsp

# Datasheet SBAS499C tables 1-4: typical noise at gain 24, inputs shorted, uV RMS
TYPICAL_NOISE_UV = {250: 0.14, 500: 0.20, 1000: 0.28, 2000: 0.40, 4000: 0.56}
TEST_SIGNAL_UV = 2 * 1000 * 4.5 / 2.4  # +/-1 mV x VREF/2.4: 3750 uV peak to peak
TEST_SIGNAL_HZ = 2.048e6 / 2**21
FULL_SCALE_UV = 4.5e6 / 24


def input_parts(ch: int) -> str:
    """Parts in the path of channel ch (0 = channel 1). Same numbers on rev A and B."""
    return f"J4 pin {2 * ch + 1}, R{25 + ch}, C{55 + ch}, U{10 + ch // 4}, U3 pin {16 - 2 * ch}"


@dataclass
class Result:
    ok: bool
    summary: str
    rows: list[tuple[str, str, bool]] = field(default_factory=list)  # channel, value, good
    hints: list[str] = field(default_factory=list)


def noise(uv: np.ndarray, rate: int) -> Result:
    limit = 2 * TYPICAL_NOISE_UV[rate]
    rms = uv.std(axis=0)
    good = rms <= limit
    rows = [(f"ch{i + 1}", f"{r:.3f} µV RMS", bool(g)) for i, (r, g) in enumerate(zip(rms, good))]
    hints = []
    if not good.any():
        hints = [
            "All channels are noisy, so look at what they share: the reference capacitors C41/C42, the VCAP "
            "capacitors C43-C47 and the ±2.5 V supplies (C31-C37).",
            "Move the board away from chargers and power supplies and measure again.",
        ]
    elif not good.all():
        bad = ", ".join(str(i + 1) for i in np.flatnonzero(~good))
        hints = [
            f"Only channel {bad} is noisy. The inputs are shorted inside U3 here, so the input resistors and "
            "capacitors are not the cause. Inspect the solder joints of U3 and measure again."
        ]
    typical = TYPICAL_NOISE_UV[rate]
    return Result(bool(good.all()), f"Typical is {typical} µV RMS, the limit here is {limit:.2f}.", rows, hints)


def test_signal(uv: np.ndarray, rate: int) -> Result:
    size, freq = dsp.square_wave(uv, rate)
    good = (abs(size / TEST_SIGNAL_UV - 1) < 0.1) & (abs(freq / TEST_SIGNAL_HZ - 1) < 0.1)
    rows = [(f"ch{i + 1}", f"{s / 1000:.2f} mV, {f:.2f} Hz", bool(g)) for i, (s, f, g) in enumerate(zip(size, freq, good))]
    hints = []
    if not good.all():
        if (size < 0.1 * TEST_SIGNAL_UV).all():
            hints.append("No channel shows the test signal: check the VCAP capacitors C43-C47 and the reference at C41 (4.5 V against −2V5).")
        elif (abs(size / size.mean() - 1) < 0.03).all():
            hints.append("All channels are wrong by the same amount: check the reference voltage at C41 (4.5 V against −2V5).")
        else:
            hints.append("The channels differ: inspect the solder joints of U3.")
    return Result(bool(good.all()), f"Expected {TEST_SIGNAL_UV / 1000:.2f} mV peak to peak at {TEST_SIGNAL_HZ:.2f} Hz.", rows, hints)


def input_path(uv: np.ndarray, rate: int) -> Result:
    """All inputs joined at J4: offset must be small and noise low after removing 50 Hz."""
    offset = uv.mean(axis=0)
    rms = _filtered(uv, rate).std(axis=0)
    good = (rms <= 1.0) & (abs(offset) < 5000)
    rows = [
        (f"ch{i + 1}", f"{r:.2f} µV RMS, offset {o / 1000:+.2f} mV", bool(g))
        for i, (r, o, g) in enumerate(zip(rms, offset, good))
    ]
    hints = [f"Channel {i + 1}: check the jumper, then {input_parts(i)}." for i in np.flatnonzero(~good)]
    if not good.any():
        hints = ["All channels fail, so check the reference path first: J4 pin 17, R33, U12.", "Check that the jumper wires reach REF and GND."]
    return Result(bool(good.all()), "The limit is 1 µV RMS (1-45 Hz) and 5 mV offset.", rows, hints)


def contact(uv: np.ndarray, rate: int) -> Result:
    offset = uv.mean(axis=0)
    mains = dsp.band_rms(uv, rate, 49, 51)
    rms = _filtered(uv, rate).std(axis=0)
    rows, hints, good_count, bad_count = [], [], 0, 0
    for i in range(uv.shape[1]):
        if abs(offset[i]) > 0.8 * FULL_SCALE_UV:
            text, good = "not connected", False
        elif rms[i] < 0.5:
            text, good = "unused (tied to REF)", True
        elif mains[i] > 50:
            text, good = f"poor contact, {mains[i]:.0f} µV of 50 Hz", False
        elif rms[i] > 100:
            text, good = f"unstable, {rms[i]:.0f} µV", False
        else:
            text, good = f"good, {rms[i]:.0f} µV signal, {mains[i]:.0f} µV of 50 Hz", True
            good_count += 1
        bad_count += not good
        rows.append((f"ch{i + 1}", text, good))
    if bad_count:
        hints.append("Press the marked electrodes again, add gel, and keep still.")
        if bad_count == uv.shape[1]:
            hints.append("All are bad, so start with the REF and BIAS electrodes: every channel needs them.")
        hints.append("Connect the J4 pin of every unused channel to REF (pin 17). An open input disturbs the others.")
    return Result(bad_count == 0 and good_count > 0, f"{good_count} electrode(s) with good contact.", rows, hints)


def alpha(eyes_open: np.ndarray, eyes_closed: np.ndarray, rate: int) -> Result:
    """Alpha waves (8-12 Hz) grow when the eyes close: the classic proof that this is EEG."""
    a, b = dsp.band_rms(eyes_open, rate, 8, 12), dsp.band_rms(eyes_closed, rate, 8, 12)
    ratio = b / np.maximum(a, 1e-3)
    good = (ratio >= 1.5) & (b > 0.5)
    rows = [(f"ch{i + 1}", f"{x:.1f} → {y:.1f} µV ({r:.1f}×)", bool(g)) for i, (x, y, r, g) in enumerate(zip(a, b, ratio, good))]
    hints = []
    if not good.any():
        hints = [
            "Alpha is strongest at the back of the head (positions O1, O2, Oz). Try an electrode there.",
            "Relax and do not squeeze the eyes shut. About one person in ten shows little alpha.",
        ]
    return Result(bool(good.any()), "One channel at 1.5× or more is enough.", rows, hints)


def _filtered(uv: np.ndarray, rate: int) -> np.ndarray:
    return dsp.LiveFilter(rate, uv.shape[1], low=1.0)(uv)[2 * rate :]  # skip the filter's settling
