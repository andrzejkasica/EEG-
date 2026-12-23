"""The connection to the board. Pages use only this object, never a source directly."""

import gc
import queue
from dataclasses import dataclass

import numpy as np
from framing import lsb_volts
from PySide6.QtCore import QObject, QTimer, Signal

from .sources import SerialSource, SimulatedSource, Source
from .users import Users

HISTORY_SECONDS = 60
SIMULATED = "Simulated board"
COLLECT_MS = 2000


@dataclass(frozen=True)
class Settings:
    input: str = "electrode"
    gain: int = 24
    rate: int = 250


@dataclass
class Block:
    """Consecutive samples with the same settings."""

    index: np.ndarray  # sample counter
    uv: np.ndarray  # microvolts, shape (samples, channels), unfiltered
    lead_off: list[tuple[int, int]]
    settings: Settings
    new_segment: bool  # the counter restarted: filters and recordings must start again


class History:
    """The last HISTORY_SECONDS of samples, without copying everything for each block."""

    def __init__(self, channels: int, size: int) -> None:
        self._size, self._end = size, 0
        self._data = np.empty((2 * size, channels))

    def add(self, uv: np.ndarray) -> None:
        uv = uv[-self._size :]
        if self._end + len(uv) > len(self._data):
            keep = self.last(self._size).copy()
            self._data[: len(keep)] = keep
            self._end = len(keep)
        self._data[self._end : self._end + len(uv)] = uv
        self._end += len(uv)

    def last(self, count: int) -> np.ndarray:
        return self._data[max(0, self._end - min(count, self._size)) : self._end]


class Session(QObject):
    block = Signal(object)  # Block
    state_changed = Signal()  # connection, settings or counters
    message = Signal(str)  # for the user
    marked = Signal(str)
    dropped = Signal()  # the connection was lost, not closed by the user

    def __init__(self) -> None:
        super().__init__()
        self.source: Source | None = None
        self.settings: Settings | None = None  # None until the first sample
        self.wanted: dict = {}  # settings asked for but not yet seen in the samples
        self.channels = 0
        self.received = 0
        self.lost = 0
        self.locked = False  # a recording is running: settings must not change
        self.measuring = False  # the guide is measuring: no recording may start
        self.users = Users()
        self.history = History(1, 1)
        self._next: int | None = None
        self._timer = QTimer(self, interval=30, timeout=self.poll)
        # Python may collect garbage in any thread. If the source thread destroys old Qt objects while
        # the GUI thread does too, both wait for each other forever. So only the GUI thread collects.
        gc.disable()
        gc.freeze()  # what exists now stays anyway: this keeps the collections short
        self._collector = QTimer(self, interval=COLLECT_MS, timeout=gc.collect)
        self._collector.start()

    # ---- connection
    @property
    def connected(self) -> bool:
        return self.source is not None

    @property
    def simulated(self) -> bool:
        return self.source is not None and self.source.simulated

    def connect_to(self, name: str) -> bool:
        try:
            source = SimulatedSource() if name == SIMULATED else SerialSource(name)
        except OSError as e:
            self.message.emit(explain_port_error(name, e))
            return False
        self.use(source)
        return True

    def use(self, source: Source) -> None:
        self.disconnect_source()
        self.source = source
        source.start()
        self._timer.start()
        self.state_changed.emit()

    def disconnect_source(self) -> None:
        self._timer.stop()
        if self.source:
            self.source.close()
        self.source = self.settings = self._next = None
        self.wanted = {}
        self.channels = self.received = self.lost = 0
        self.state_changed.emit()

    # ---- for pages
    def set_settings(self, **settings) -> bool:
        """input='electrode'|'short'|'test', gain=..., rate=... The samples show when it is active."""
        if not self.source:
            self.message.emit("Connect the board first.")
            return False
        if self.locked:
            self.message.emit("Stop the recording before changing settings.")
            return False
        try:
            self.source.send("SET " + " ".join(f"{k}={v}" for k, v in settings.items()))
        except OSError as e:
            self.message.emit(f"Could not send the settings: {e}")
            return False
        self.wanted = dict(settings)
        self._check_wanted()
        self.state_changed.emit()
        return True

    def mark(self, text: str) -> None:
        """An event at the newest sample, accurate to about 50 ms."""
        if self.source:
            self.source.marker(text)
        self.marked.emit(text)

    def last_seconds(self, seconds: float) -> np.ndarray:
        """Newest samples in uV, shape (samples, channels), unfiltered."""
        rate = self.settings.rate if self.settings else 1
        return self.history.last(int(seconds * rate))

    # ---- incoming samples
    def poll(self) -> None:
        frames = []
        error = None
        while self.source:
            try:
                item = self.source.items.get_nowait()
            except queue.Empty:
                break
            if isinstance(item, Exception):
                error = item
                break
            frames.append(item)
        start = 0
        for i in range(1, len(frames) + 1):
            if i == len(frames) or not _continues(frames[i - 1], frames[i]):
                self._deliver(frames[start:i])
                start = i
        if frames:
            self.state_changed.emit()
        if error:
            self.disconnect_source()
            self.message.emit(f"The connection to the board was lost ({error}). Check the USB cable.")
            self.dropped.emit()

    def _deliver(self, frames: list) -> None:
        first = frames[0]
        settings = Settings(first.input, first.gain, first.rate_sps)
        channels = len(first.samples)
        new = settings != self.settings or channels != self.channels or first.index < (self._next or 0) or not self.received
        if new:
            self.history = History(channels, HISTORY_SECONDS * settings.rate)
            self.settings, self.channels = settings, channels
            self._check_wanted()
        else:
            self.lost += first.index - self._next
        self.lost += frames[-1].index - first.index + 1 - len(frames)
        self._next = frames[-1].index + 1
        self.received += len(frames)
        uv = np.array([f.samples for f in frames], dtype=float) * (lsb_volts(settings.gain) * 1e6)
        self.history.add(uv)
        index = np.array([f.index for f in frames], dtype=np.int64)
        self.block.emit(Block(index, uv, [(f.lead_off_p, f.lead_off_n) for f in frames], settings, new))

    def _check_wanted(self) -> None:
        if self.settings and all(getattr(self.settings, k) == v for k, v in self.wanted.items()):
            self.wanted = {}


def _continues(a, b) -> bool:
    return (
        b.index > a.index
        and (a.input, a.gain, a.rate_sps, len(a.samples)) == (b.input, b.gain, b.rate_sps, len(b.samples))
    )


def explain_port_error(name: str, error: OSError) -> str:
    if error.errno == 13 or "Permission denied" in str(error):
        return (
            f"Linux does not let you open {name} yet. Run this once in a terminal, then log out and in again:\n"
            "sudo usermod -aG dialout $USER"
        )
    if error.errno == 16 or "busy" in str(error).lower():
        return f"{name} is used by another program. Close it (for example receiver.py) and try again."
    return f"Could not open {name}: {error}"
