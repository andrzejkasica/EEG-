"""Pattern recording: shows cues in random order and saves them as markers with the signal.

Markers of one trial: "ready", "cue: NAME", "end". "cancelled" instead of "end" means that the
trial was interrupted; it is repeated later.
"""

import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSpinBox,
    QStackedWidget, QVBoxLayout, QWidget,
)

from ..page import Page
from ..recorder import STOPPED_BY_USER, Recording

BREAK_EVERY = 20  # trials
PAUSE_SPREAD = 0.5  # the pause varies by this many seconds, so that the next cue cannot be anticipated


def parse_cues(text: str) -> list[str]:
    """Comma-separated names, without duplicates. ';' separates markers in the CSV, so it is not allowed."""
    names = (" ".join(part.replace(";", " ").split()) for part in text.split(","))
    return list(dict.fromkeys(n for n in names if n))


def make_order(cues: list[str], repeats: int) -> list[str]:
    """Every cue once per round, each round shuffled: random, but balanced also if stopped early."""
    return [cue for _ in range(repeats) for cue in random.sample(cues, len(cues))]


class PatternsPage(Page):
    title = "Patterns"
    order = 40

    def __init__(self, session) -> None:
        super().__init__(session)
        self.recording = Recording(session)
        self.todo: list[str] = []
        self.done = self.total = 0
        self.phase = ""  # "", "ready", "cue", "pause" or "break"

        self.cues = QLineEdit("left hand, right hand, rest")
        self.repeats = QSpinBox(minimum=1, maximum=200, value=20)
        self.ready_s = self._seconds(2.0, 0.5)
        self.cue_s = self._seconds(4.0, 0.5)
        self.pause_s = self._seconds(2.0, 1.0)
        self.name = QLineEdit("patterns")
        self.notes = QPlainTextEdit(placeholderText="Electrode positions (for hands: C3 and C4), real or imagined movement")
        self.notes.setMaximumHeight(80)
        self.safe = QCheckBox("Nothing is connected to J2, J3 or J5 (they bypass the isolation)")
        self.start = QPushButton("Start", objectName="primary")
        self.summary = QLabel(wordWrap=True)
        self.result = QLabel(wordWrap=True)
        form = QFormLayout()
        for label, widget in (
            ("Cues, separated by commas:", self.cues), ("Trials per cue:", self.repeats), ("Get ready:", self.ready_s),
            ("Cue shown:", self.cue_s), ("Pause (varies by ±0.5 s):", self.pause_s), ("Name:", self.name), ("Notes:", self.notes),
        ):
            form.addRow(label, widget)
        setup = QWidget()
        column = QVBoxLayout(setup)
        column.addWidget(QLabel(
            "The app shows one cue at a time. Do or imagine it for as long as it is shown. "
            "Sit still, and blink only during the pauses.", wordWrap=True))
        column.addLayout(form)
        column.addWidget(self.summary)
        column.addWidget(self.safe)
        column.addWidget(self.start, 0, Qt.AlignmentFlag.AlignLeft)
        column.addWidget(self.result)
        column.addStretch()

        self.big = QLabel(alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True)
        self.big.setStyleSheet("font-size: 54pt; font-weight: bold; background: #202020; color: white;")
        self.count = QLabel()
        self.go_on = QPushButton("Continue", objectName="primary")
        self.stop = QPushButton("Stop")
        row = QHBoxLayout()
        row.addWidget(self.count, 1)
        row.addWidget(self.go_on)
        row.addWidget(self.stop)
        run = QWidget()
        column = QVBoxLayout(run)
        column.addWidget(self.big, 1)
        column.addLayout(row)

        self.views = QStackedWidget()
        self.views.addWidget(setup)
        self.views.addWidget(run)
        QVBoxLayout(self).addWidget(self.views)

        self.timer = QTimer(self, singleShot=True, timerType=Qt.TimerType.PreciseTimer, timeout=self._next_phase)
        self.start.clicked.connect(self.begin)
        self.go_on.clicked.connect(self._ready)
        self.stop.clicked.connect(lambda: self.recording.stop())
        self.recording.finished.connect(self._finished)
        self.safe.toggled.connect(self._state)
        self.cues.textChanged.connect(self._state)
        for box in (self.repeats, self.ready_s, self.cue_s, self.pause_s):
            box.valueChanged.connect(self._state)
        session.state_changed.connect(self._state)
        self._state()

    @staticmethod
    def _seconds(value: float, minimum: float) -> QDoubleSpinBox:
        return QDoubleSpinBox(minimum=minimum, maximum=30, value=value, singleStep=0.5, decimals=1, suffix=" s")

    def _state(self) -> None:
        cues = parse_cues(self.cues.text())
        trials = len(cues) * self.repeats.value()
        minutes = trials * (self.ready_s.value() + self.cue_s.value() + self.pause_s.value()) / 60
        if len(cues) < 2:
            self.summary.setText("Enter at least two different cues. A \"rest\" cue is useful for comparison.")
        else:
            self.summary.setText(f"{trials} trials, about {minutes:.0f} minutes plus a break after every {BREAK_EVERY} trials.")
        self.start.setEnabled(len(cues) >= 2 and self.safe.isChecked() and self.session.settings is not None)

    # ---- one run
    def begin(self) -> None:
        settings = self.session.settings
        if settings and settings.input != "electrode":
            self.session.message.emit("The board does not measure the electrodes now. Set Input to Electrodes in Live view.")
            return
        cues = parse_cues(self.cues.text())
        protocol = {
            "cues": cues, "trials_per_cue": self.repeats.value(), "ready_s": self.ready_s.value(),
            "cue_s": self.cue_s.value(), "pause_s": self.pause_s.value(), "pause_spread_s": PAUSE_SPREAD,
        }
        if not self.recording.start(self.name.text(), self.notes.toPlainText(), {"protocol": protocol}):
            return
        self.todo = make_order(cues, self.repeats.value())
        self.done, self.total = 0, len(self.todo)
        self.result.clear()
        self.views.setCurrentIndex(1)
        self._ready()

    def _show(self, phase: str, text: str, seconds: float | None) -> None:
        self.phase = phase
        self.big.setText(text)
        self.go_on.setVisible(phase == "break")
        self.count.setText(f"{self.done} of {self.total} trials done")
        if seconds is None:
            self.timer.stop()
        else:
            self.timer.start(round(seconds * 1000))

    def _ready(self) -> None:
        self._show("ready", "+", self.ready_s.value())
        self.session.mark("ready")

    def _next_phase(self) -> None:
        if self.phase == "ready":
            self._show("cue", self.todo[0], self.cue_s.value())
            self.session.mark(f"cue: {self.todo[0]}")
        elif self.phase == "cue":
            self.todo.pop(0)
            self.done += 1
            self._show("pause", "", self.pause_s.value() + random.uniform(-PAUSE_SPREAD, PAUSE_SPREAD))
            self.session.mark("end")
        elif not self.todo:
            self.recording.stop("all trials are done")
        elif self.done % BREAK_EVERY == 0:
            self._show("break", "Break", None)
        else:
            self._ready()

    def hideEvent(self, event) -> None:
        """The cue cannot be seen: take a break and repeat the current trial later."""
        super().hideEvent(event)
        if self.phase in ("ready", "cue"):
            self.todo.insert(random.randrange(len(self.todo)), self.todo.pop(0))
            self.session.mark("cancelled")
        if self.phase and self.todo:
            self._show("break", "Break", None)

    def _finished(self, reason: str, text: str) -> None:
        self.timer.stop()
        self.phase = ""
        self.views.setCurrentIndex(0)
        start = f"{self.done} of {self.total} trials done."
        if reason not in (STOPPED_BY_USER, "all trials are done"):
            start = f"Recording ended because {reason}. {start}"
        self.result.setText(f"{start} {text}")

    def may_close(self) -> str | None:
        return "A pattern recording is running." if self.phase else None

    def shutdown(self) -> None:
        self.recording.stop("the app was closed")
