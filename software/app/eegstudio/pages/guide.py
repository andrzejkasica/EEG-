"""The guide: one step at a time, with checks. The content is in guide_steps.py."""

import json
import os
import pathlib
from datetime import datetime
from html import escape

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QProgressBar, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from ..checks import Result
from ..guide_steps import STEPS, Step
from ..page import Page
from ..sources import bootloader_present, find_boards

PROGRESS_FILE = (
    pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share") / "eeg-studio/guide.json"
)
SETTLE_SECONDS = 1.0
TIMEOUT_MS = 10_000


class Measurement:
    """Collects the samples of each phase, counted in samples, not in clock time."""

    def __init__(self, step: Step, session) -> None:
        self.step, self.session = step, session
        self.data: list[np.ndarray] = []
        self.phase = 0
        self.rate = step.settings["rate"]
        self.parts: list[np.ndarray] = []
        self.count = 0
        self.lost_before = session.lost
        self.started = False

    def begin_phase(self) -> None:
        self.parts, self.count, self.started = [], 0, True
        self.session.mark(self.step.phases[self.phase].marker)

    def add(self, uv: np.ndarray) -> bool:
        """Returns True when the last phase is complete."""
        if not self.started:
            self.begin_phase()
            return False  # this block was sampled before the phase began
        skip, need = int(SETTLE_SECONDS * self.rate), int(self.step.phases[self.phase].seconds * self.rate)
        self.parts.append(uv)
        self.count += len(uv)
        if self.count < skip + need:
            return False
        self.data.append(np.concatenate(self.parts)[skip : skip + need])
        self.phase += 1
        if self.phase == len(self.step.phases):
            return True
        self.begin_phase()
        return False

    @property
    def progress(self) -> float:
        total = (SETTLE_SECONDS + self.step.phases[min(self.phase, len(self.step.phases) - 1)].seconds) * self.rate
        return min(1.0, self.count / total)


class Confirmation(QWidget):
    """A checkbox whose text wraps."""

    def __init__(self, text: str, changed) -> None:
        super().__init__()
        self.box = QCheckBox()
        self.box.setAccessibleName(text)
        self.box.toggled.connect(changed)
        label = QLabel(text, wordWrap=True)
        label.mousePressEvent = lambda _event: self.box.toggle()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.addWidget(self.box, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(label, 1)


class GuidePage(Page):
    title = "Guide"
    order = 10

    def __init__(self, session) -> None:
        super().__init__(session)
        self.saved = self._load()  # results on the real board
        self.rehearsal: dict = {}  # results on the simulated board, not saved
        self.step = STEPS[0]
        self.measurement: Measurement | None = None
        self.boxes: list[QCheckBox] = []
        self.fields: dict[str, QLineEdit] = {}

        self.list = QListWidget()
        self.list.setFixedWidth(230)
        self.list.addItems([""] * len(STEPS))
        self.heading = QLabel(objectName="heading")
        self.text = QLabel(wordWrap=True, textFormat=Qt.TextFormat.RichText)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.inputs = QWidget()
        self.prompt = QLabel(objectName="prompt", wordWrap=True)
        self.bar = QProgressBar(textVisible=False)
        self.button = QPushButton(objectName="primary")
        self.result = QLabel(wordWrap=True, textFormat=Qt.TextFormat.RichText)
        self.back, self.next = QPushButton("← Back"), QPushButton("Next →")

        body = QWidget()
        column = QVBoxLayout(body)
        for w in (self.heading, self.text, self.inputs, self.prompt, self.bar):
            column.addWidget(w)
        row = QHBoxLayout()
        row.addWidget(self.button)
        row.addStretch()
        column.addLayout(row)
        column.addWidget(self.result)
        column.addStretch()
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(body)
        nav = QHBoxLayout()
        nav.addWidget(self.back)
        nav.addStretch()
        nav.addWidget(self.next)
        right = QVBoxLayout()
        right.addWidget(scroll)
        right.addLayout(nav)
        layout = QHBoxLayout(self)
        layout.addWidget(self.list)
        layout.addLayout(right)

        self.timeout = QTimer(self, singleShot=True, interval=TIMEOUT_MS, timeout=self._timed_out)
        self.button.clicked.connect(self.run)
        self.back.clicked.connect(lambda: self.list.setCurrentRow(self.list.currentRow() - 1))
        self.next.clicked.connect(lambda: self.list.setCurrentRow(self.list.currentRow() + 1))
        self.list.currentRowChanged.connect(self._show_step)
        session.state_changed.connect(self._state)
        self._kind = None
        done = [s.key for s in STEPS if self._passed(s)]
        first_open = next((i for i, s in enumerate(STEPS) if s.key not in done), 0)
        self.list.setCurrentRow(first_open)
        self._state()

    # ---- results
    @property
    def results(self) -> dict:
        return self.rehearsal if self.session.simulated else self.saved

    def _load(self) -> dict:
        try:
            return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _passed(self, step: Step) -> bool:
        return self.results.get(step.key, {}).get("ok", False)

    def missing_before(self, step: Step) -> list[str]:
        """Electrical steps that must pass before electrodes may be used."""
        return [s.title for s in STEPS if not s.electrodes and not self._passed(s)] if step.electrodes else []

    def finish(self, result: Result, values: dict | None = None) -> None:
        step = self.step
        self.results[step.key] = {
            "ok": result.ok, "date": datetime.now().isoformat(timespec="seconds"), "summary": result.summary,
            "rows": result.rows, "hints": result.hints, "values": values or {},
        }
        if not self.session.simulated:
            try:
                PROGRESS_FILE.parent.mkdir(parents=True, exist_ok=True)
                PROGRESS_FILE.write_text(json.dumps(self.saved, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError as e:
                self.session.message.emit(f"Could not save the guide's progress: {e}")
        self._refresh()

    # ---- display
    def _show_step(self, row: int) -> None:
        if self.measurement:
            self._cancel()
            self._back_to_electrodes()
        self.step = step = STEPS[row]
        self.heading.setText(f"Step {row + 1} of {len(STEPS)}: {step.title}")
        self.text.setText(step.text)
        old, self.inputs = self.inputs, QWidget()
        form = QFormLayout(self.inputs)
        rows = [Confirmation(t, self._refresh) for t in step.confirm]
        for row_widget in rows:
            form.addRow(row_widget)
        self.boxes = [r.box for r in rows]
        self.fields = {}
        for r in step.readings:
            field = QLineEdit(placeholderText=f"{r.low:g} to {r.high:g} V")
            field.setMaximumWidth(160)
            field.setText(self.results.get(step.key, {}).get("values", {}).get(r.key, ""))
            form.addRow(r.label, field)
            self.fields[r.key] = field
        old.parentWidget().layout().replaceWidget(old, self.inputs)
        old.hide()
        old.deleteLater()
        self.button.setText("Measure" if step.phases else "Check")
        self.back.setEnabled(row > 0)
        self.next.setEnabled(row < len(STEPS) - 1)
        self._refresh()

    def _state(self) -> None:
        kind = (self.session.connected, self.session.simulated)
        if kind != self._kind:  # the simulated board has its own progress
            self._kind = kind
            self._cancel()
            self._refresh()

    def _refresh(self) -> None:
        for i, s in enumerate(STEPS):
            entry = self.results.get(s.key)
            icon = "○" if entry is None else "✓" if entry["ok"] else "✗"
            self.list.item(i).setText(f"{icon}  {i + 1}. {s.title}")
        busy = self.measurement is not None
        missing = self.missing_before(self.step)
        self.bar.setVisible(busy)
        self.button.setEnabled(not busy and not missing and all(b.isChecked() for b in self.boxes))
        if missing:
            self.prompt.setText("Locked for safety. These steps must pass first: " + ", ".join(missing) + ".")
        elif not busy:
            self.prompt.setText("")
        self.prompt.setVisible(bool(self.prompt.text()))
        entry = None if busy else self.results.get(self.step.key)
        self.result.setText(self._html(entry) if entry else "")

    @staticmethod
    def _html(entry: dict) -> str:
        color, word = ("#2e9e5b", "✓ Passed") if entry["ok"] else ("#d64545", "✗ Not passed yet")
        rows = "".join(
            f"<tr><td>{escape(name)}&nbsp;&nbsp;</td><td>{escape(value)}&nbsp;&nbsp;</td>"
            f"<td style='color:{'#2e9e5b' if good else '#d64545'}'>{'✓' if good else '✗'}</td></tr>"
            for name, value, good in entry["rows"]
        )
        hints = "".join(f"<li>{escape(h)}</li>" for h in entry["hints"])
        return (
            f"<p style='color:{color}'><b>{word}</b></p><p>{escape(entry['summary'])}</p><table>{rows}</table>"
            + (f"<p><b>What to check:</b></p><ul>{hints}</ul>" if hints else "")
            + f"<p><small>{escape(entry['date'].replace('T', ' '))}</small></p>"
        )

    # ---- checks
    def run(self) -> None:
        step = self.step
        if step.readings:
            self._check_readings()
        elif step.usb_check:
            self._check_usb()
        elif step.stream_check:
            self._check_stream()
        elif step.phases:
            self._measure()
        else:
            self.finish(Result(True, "Confirmed by you."))

    def _check_readings(self) -> None:
        rows, hints, values = [], [], {}
        for r in self.step.readings:
            text = values[r.key] = self.fields[r.key].text().strip()
            try:
                value = float(text.replace(",", ".").replace("−", "-"))
            except ValueError:
                self.session.message.emit(f"Enter a number in volts for {r.label}.")
                return
            good = r.low <= value <= r.high
            rows.append((r.label, f"{value:g} V", good))
            if not good:
                sign = " Is the minus sign missing?" if r.low <= -value <= r.high else ""
                hints.append(f"{r.label} should be {r.low:g} to {r.high:g} V. {r.hint}{sign}")
        self.finish(Result(not hints, "All voltages are in range." if not hints else "Unplug USB before you repair anything.", rows, hints), values)

    def _check_usb(self) -> None:
        if self.session.connected or find_boards():
            self.finish(Result(True, "The board answers on USB."))
        elif bootloader_present():
            self.finish(Result(False, "The board is in the bootloader.", hints=[
                "Load the firmware now with flash_usb.sh. If you already did, remove the bridge on JP1 and replug USB."]))
        else:
            self.finish(Result(False, "No board found on USB.", hints=[
                "Try another USB cable: some only charge.",
                "Was the firmware loaded, and is JP1 open?",
                "Check the crystal Y1 (C48, C49), U9 and the USB resistors R21-R24."]))

    def _check_stream(self) -> None:
        s = self.session
        if s.settings is None:
            hints = ["Press Connect at the top right."] if not s.connected else [
                "Wait 5 seconds and check again.",
                "D2 on: check the soldering of U3 and its SPI lines, then the ±2.5 V supplies.",
                "Neither D1 nor D2: the firmware does not run. Load it again."]
            self.finish(Result(False, "No samples yet.", hints=hints))
            return
        good = s.lost * 1000 <= s.received
        self.finish(Result(good, f"{s.channels} channels, {s.settings.rate} samples per second.",
                           [("Samples", f"{s.received} received, {s.lost} lost", good)],
                           [] if good else ["Connect the board directly to the computer, without a hub."]))

    def _measure(self) -> None:
        if not self.session.connected:
            self.session.message.emit("Connect the board first (top right).")
            return
        if not self.session.set_settings(**self.step.settings):
            return
        self.measurement = Measurement(self.step, self.session)
        self.prompt.setText("Switching the board…")
        self.bar.setValue(0)
        self.timeout.start()
        self._refresh()

    def on_block(self, block) -> None:
        m = self.measurement
        if m is None:
            return
        wanted = m.step.settings
        if any(getattr(block.settings, k) != v for k, v in wanted.items()):
            if m.started:
                self._abort("The board changed its settings during the measurement. Measure again.")
            return
        if block.new_segment and m.started:
            self._abort("The board restarted during the measurement. Measure again.")
            return
        self.timeout.start()
        phase = m.phase
        if m.add(block.uv):
            self.timeout.stop()
            self.measurement = None
            QApplication.beep()
            if self.session.lost - m.lost_before > 0.01 * sum(map(len, m.data)):
                self.finish(Result(False, "Too many samples were lost.", hints=["Connect the board without a hub and measure again."]))
            else:
                self.finish(m.step.check(*m.data, m.rate))
            self._back_to_electrodes()
            return
        if m.phase != phase:
            QApplication.beep()
        self.prompt.setText(m.step.phases[m.phase].prompt)
        self.prompt.show()
        self.bar.setValue(int(100 * m.progress))

    def _back_to_electrodes(self) -> None:
        """So that nobody records shorted inputs by mistake after a check."""
        s = self.session
        if s.connected and not s.locked and (s.wanted or s.settings and s.settings.input != "electrode"):
            s.set_settings(input="electrode")

    def _abort(self, text: str) -> None:
        self._cancel()
        self._refresh()
        self.session.message.emit(text)

    def _cancel(self) -> None:
        self.measurement = None
        self.timeout.stop()

    def _timed_out(self) -> None:
        self._abort("No samples with the requested settings came from the board. Reconnect it and measure again.")
