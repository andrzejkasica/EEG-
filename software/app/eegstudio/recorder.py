"""Writes recordings: NAME.csv with unfiltered samples and NAME.json with notes and markers."""

import csv
import json
import pathlib
import re
from datetime import datetime

from PySide6.QtCore import QObject, Signal

from .session import Block, Session

FOLDER = pathlib.Path.home() / "EEG-recordings"


class Recorder:
    def __init__(self, name: str, notes: str, simulated: bool, folder: pathlib.Path | None = None, extra: dict | None = None) -> None:
        folder = folder or FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        now = datetime.now()
        safe = re.sub(r"[^\w-]+", "-", name.strip()).strip("-") or "recording"
        stem, n = f"{now:%Y-%m-%d_%H-%M-%S}_{safe}", 1
        while (folder / f"{stem}.csv").exists():  # two recordings within one second
            n += 1
            stem = f"{now:%Y-%m-%d_%H-%M-%S}_{safe}-{n}"
        self.path = folder / f"{stem}.csv"
        self._file = open(self.path, "x", newline="", encoding="utf-8")
        self._csv = csv.writer(self._file)
        self._info = {"name": name, "notes": notes, "started": now.isoformat(timespec="seconds"), "simulated": simulated, **(extra or {}), "markers": []}
        self._pending: list[str] = []
        self._first: int | None = None
        self._last = 0
        self.samples = 0
        self.lost = 0
        self.seconds = 0.0

    def mark(self, text: str) -> None:
        """Goes into the row of the next sample."""
        self._pending.append(text)

    def add(self, block: Block) -> None:
        s = block.settings
        if self._first is None:
            self._first = int(block.index[0])
            self._last = self._first - 1
            channels = block.uv.shape[1]
            self._info |= {"input": s.input, "gain": s.gain, "rate_sps": s.rate, "channels": channels, "filtered": False}
            self._csv.writerow(["time_s", "index", *(f"ch{i + 1}_uV" for i in range(channels)), "lead_off_p", "lead_off_n", "marker"])
        for i, index in enumerate(map(int, block.index)):
            time_s = (index - self._first) / s.rate
            marker = "; ".join(self._pending)
            if self._pending:
                self._info["markers"] += [{"time_s": round(time_s, 4), "text": t} for t in self._pending]
                self._pending = []
            self._csv.writerow([f"{time_s:.6f}", index, *(f"{v:.4f}" for v in block.uv[i]), *block.lead_off[i], marker])
            self.lost += index - self._last - 1
            self._last = index
            self.samples += 1
            self.seconds = time_s

    def close(self, reason: str = "stopped by the user") -> None:
        self._file.close()
        self._info |= {"samples": self.samples, "lost_samples": self.lost, "seconds": round(self.seconds, 3), "ended": reason}
        text = json.dumps(self._info, indent=2, ensure_ascii=False)
        self.path.with_suffix(".json").write_text(text + "\n", encoding="utf-8")


STOPPED_BY_USER = "stopped by the user"


class Recording(QObject):
    """A recording that follows the session, for use by pages. Only one can run at a time.

    It ends by itself if the connection is lost, the board restarts or the file cannot be written.
    """

    changed = Signal()  # more samples were saved
    finished = Signal(str, str)  # reason, text for the user

    def __init__(self, session: Session) -> None:
        super().__init__()
        self.session = session
        self.recorder: Recorder | None = None
        session.block.connect(self._add)
        session.marked.connect(self._mark)
        session.state_changed.connect(self._state)

    def start(self, name: str, notes: str, extra: dict | None = None) -> bool:
        s = self.session
        if s.locked:
            s.message.emit("Another recording is already running.")
            return False
        if s.measuring:
            s.message.emit("Finish or cancel the measurement in the guide first.")
            return False
        if s.settings is None or s.wanted:
            s.message.emit("Wait until samples with the chosen settings arrive.")
            return False
        try:
            self.recorder = Recorder(name, notes, s.simulated, FOLDER / s.users.current, {"user": s.users.current, **(extra or {})})
        except OSError as e:
            s.message.emit(f"Could not create the file: {e}")
            return False
        s.locked = True
        s.state_changed.emit()
        return True

    def stop(self, reason: str = STOPPED_BY_USER) -> None:
        done, self.recorder = self.recorder, None
        if done is None:
            return
        self.session.locked = False
        try:
            done.close(reason)
            text = f"Saved {done.samples} samples ({done.seconds:.1f} s, {done.lost} lost) to {done.path}"
        except OSError as e:
            text = f"The end of the recording could not be saved: {e}"
        self.finished.emit(reason, text)
        self.session.state_changed.emit()

    def _state(self) -> None:
        if self.recorder and not self.session.connected:
            self.stop("the connection was lost")

    def _mark(self, text: str) -> None:
        if self.recorder:
            self.recorder.mark(text)

    def _add(self, block: Block) -> None:
        if not self.recorder:
            return
        if block.new_segment and self.recorder.samples:
            self.stop("the board restarted or its settings changed")
            return
        try:
            self.recorder.add(block)
        except OSError as e:
            self.stop(f"the file could not be written ({e})")
            return
        self.changed.emit()
