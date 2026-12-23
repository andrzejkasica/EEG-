"""Writes recordings: NAME.csv with unfiltered samples and NAME.json with notes and markers."""

import csv
import json
import pathlib
import re
from datetime import datetime

from .session import Block

FOLDER = pathlib.Path.home() / "EEG-recordings"


class Recorder:
    def __init__(self, name: str, notes: str, simulated: bool, folder: pathlib.Path | None = None) -> None:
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
        self._info = {"name": name, "notes": notes, "started": now.isoformat(timespec="seconds"), "simulated": simulated, "markers": []}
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
