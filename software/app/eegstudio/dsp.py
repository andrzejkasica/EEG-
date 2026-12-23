"""Signal calculations. No GUI. Arrays have shape (samples, channels), in microvolts."""

import numpy as np
from scipy import signal

MAINS_HZ = 50.0


class LiveFilter:
    """Filters block by block and keeps its state, so there are no steps between blocks."""

    def __init__(self, rate: int, channels: int, notch: bool = True, low: float | None = 0.5, high: float | None = 45.0):
        sections = []
        if low:
            sections.append(signal.butter(2, low, "highpass", fs=rate, output="sos"))
        if high and high < rate / 2:
            sections.append(signal.butter(4, high, "lowpass", fs=rate, output="sos"))
        if notch:
            for f in (MAINS_HZ, 2 * MAINS_HZ):
                if f < rate / 2:
                    sections.append(signal.tf2sos(*signal.iirnotch(f, 25, fs=rate)))
        self._sos = np.vstack(sections) if sections else None
        self._state = None
        self._channels = channels

    def __call__(self, uv: np.ndarray) -> np.ndarray:
        if self._sos is None or not len(uv):
            return uv
        if self._state is None:  # start settled on the first sample: no jump from the DC offset
            self._state = signal.sosfilt_zi(self._sos)[:, :, None] * uv[0]
        out, self._state = signal.sosfilt(self._sos, uv, axis=0, zi=self._state)
        return out


def spectrum(uv: np.ndarray, rate: int, seconds: float = 2.0) -> tuple[np.ndarray, np.ndarray]:
    """Frequencies and amplitude density in uV/sqrt(Hz)."""
    n = min(len(uv), int(seconds * rate))
    f, power = signal.welch(uv, rate, nperseg=n, axis=0, detrend="constant")
    return f, np.sqrt(power)


def band_rms(uv: np.ndarray, rate: int, low: float, high: float) -> np.ndarray:
    f, density = spectrum(uv, rate)
    band = (f >= low) & (f <= high)
    return np.sqrt((density[band] ** 2).sum(axis=0) * (f[1] - f[0]))


def square_wave(uv: np.ndarray, rate: int) -> tuple[np.ndarray, np.ndarray]:
    """Peak-to-peak (between the two flat levels) and frequency in Hz of each channel."""
    middle = (uv.max(axis=0) + uv.min(axis=0)) / 2
    size, freq = [], []
    for ch in range(uv.shape[1]):
        x, high = uv[:, ch], uv[:, ch] > middle[ch]
        size.append(np.median(x[high]) - np.median(x[~high]) if high.any() and not high.all() else 0.0)
        edges = np.flatnonzero(~high[:-1] & high[1:])
        freq.append((len(edges) - 1) * rate / (edges[-1] - edges[0]) if len(edges) > 1 else 0.0)
    return np.array(size), np.array(freq)
