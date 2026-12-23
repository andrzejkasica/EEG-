"""A clear tone, for when the eyes are closed. The desktop's own beep is often switched off."""

import math
import pathlib
import shutil
import struct
import tempfile
import wave

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QApplication

_file: pathlib.Path | None = None


def _tone() -> pathlib.Path:
    global _file
    if _file is None or not _file.exists():
        rate, seconds = 44100, 0.6
        n = int(rate * seconds)
        fade = [min(1.0, i / 800, (n - i) / 800) for i in range(n)]
        data = [int(12000 * fade[i] * math.sin(2 * math.pi * 660 * i / rate)) for i in range(n)]
        _file = pathlib.Path(tempfile.mkdtemp(prefix="eeg-studio-")) / "tone.wav"
        with wave.open(str(_file), "wb") as f:
            f.setparams((1, 2, rate, n, "NONE", ""))
            f.writeframes(struct.pack(f"<{n}h", *data))
    return _file


def play() -> None:
    for player in ("pw-play", "paplay", "aplay"):
        if path := shutil.which(player):
            try:
                QProcess.startDetached(path, [str(_tone())])
                return
            except OSError:
                break
    QApplication.beep()
