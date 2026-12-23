"""The guide: one step at a time, with checks. The content is in guide_steps.py."""

import json
import math
from datetime import datetime
from html import escape

import numpy as np
from PySide6.QtCore import QRegularExpression, Qt, QTimer
from PySide6.QtGui import QKeySequence, QRegularExpressionValidator, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QProgressBar, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from .. import sound
from ..checks import Result
from ..focus import FocusScreen
from ..guide_steps import STEPS, Step
from ..page import Page
from ..sources import bootloader_present, find_boards
from ..users import DATA
from ..widgets import Confirmation

PROGRESS_FILE = DATA / "guide.json"
SETTLE_SECONDS = 1.0
COUNTDOWN_S = 3
FIELD_WIDTH = 160
VOLTAGE = QRegularExpression(r"[-−+]?\d{0,2}([.,]\d{0,3})?")  # at most two digits before the point
TIMEOUT_MS = 10_000


class Measurement:
    """Collects the samples of each phase, counted in samples, not in clock time."""

    def __init__(self, step: Step, session) -> None:
        self.step, self.session = step, session
        self.data: list[np.ndarray] = []
        self.phase = 0
        self.rate = step.settings["rate"]
        self.lost_before = session.lost
        self.started = False
        self._restart()

    def _restart(self) -> None:
        self.parts: list[np.ndarray] = []
        self.count = 0
        self.countdown = COUNTDOWN_S * self.rate if self.step.focus else 0  # samples left
        if self.started and not self.countdown:
            self._mark()

    def _mark(self) -> None:
        self.session.mark(self.step.phases[self.phase].marker)

    def add(self, uv: np.ndarray) -> bool:
        """Returns True when the last phase is complete."""
        if not self.started:
            self.started = True
            self._restart()
            return False  # this block was sampled before the phase began
        if self.countdown:
            self.countdown = max(0, self.countdown - len(uv))
            if not self.countdown:
                self._mark()
            return False
        skip, need = int(SETTLE_SECONDS * self.rate), int(self.step.phases[self.phase].seconds * self.rate)
        self.parts.append(uv)
        self.count += len(uv)
        if self.count < skip + need:
            return False
        self.data.append(np.concatenate(self.parts)[skip : skip + need])
        self.phase += 1
        if self.phase == len(self.step.phases):
            return True
        self._restart()
        return False

    @property
    def seconds_to_start(self) -> int:
        return math.ceil(self.countdown / self.rate)

    @property
    def progress(self) -> float:
        total = (SETTLE_SECONDS + self.step.phases[min(self.phase, len(self.step.phases) - 1)].seconds) * self.rate
        return min(1.0, self.count / total)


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
        self._factor = 1.0

        self.list = QListWidget()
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

        self.focus_screen: FocusScreen | None = None
        self.escape: QShortcut | None = None
        self._looking = QTimer(self, interval=1000, timeout=self._show_connection)
        self._looking.start()
        self.timeout = QTimer(self, singleShot=True, interval=TIMEOUT_MS, timeout=self._timed_out)
        self.button.clicked.connect(lambda: self.cancel() if self.measurement else self.run())
        self.back.clicked.connect(lambda: self.list.setCurrentRow(self.list.currentRow() - 1))
        self.next.clicked.connect(lambda: self.list.setCurrentRow(self.list.currentRow() + 1))
        self.list.currentRowChanged.connect(self._show_step)
        session.state_changed.connect(self._state)
        session.users.changed.connect(self._user)
        self._kind = None
        done = [s.key for s in STEPS if self._passed(s)]
        first_open = next((i for i, s in enumerate(STEPS) if s.key not in done), 0)
        self.list.setCurrentRow(first_open)
        self._state()

    # ---- results
    @property
    def results(self) -> dict:
        """Of the simulated board, or of the real board together with the current user's electrode steps."""
        return self.rehearsal if self.session.simulated else {**self.saved, **self.session.users.get("guide", {})}

    def _load(self) -> dict:
        try:
            data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _passed(self, step: Step) -> bool:
        return self.results.get(step.key, {}).get("ok", False)

    def missing_before(self, step: Step) -> list[str]:
        """Electrical steps that must pass before electrodes may be used."""
        return [s.title for s in STEPS if not s.electrodes and not self._passed(s)] if step.electrodes else []

    def finish(self, result: Result, values: dict | None = None) -> None:
        step = self.step
        entry = {
            "ok": result.ok, "date": datetime.now().isoformat(timespec="seconds"), "summary": result.summary,
            "rows": result.rows, "hints": result.hints, "values": values or {},
        }
        if self.session.simulated:
            self.rehearsal[step.key] = entry
        elif step.electrodes:  # belongs to the person, not to the board
            users = self.session.users
            users.set("guide", {**users.get("guide", {}), step.key: entry})
        else:
            self.saved[step.key] = entry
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
            field.setValidator(QRegularExpressionValidator(VOLTAGE, field))
            field.setFixedWidth(round(FIELD_WIDTH * self._factor))
            field.setText(self.results.get(step.key, {}).get("values", {}).get(r.key, ""))
            form.addRow(r.label, field)
            self.fields[r.key] = field
        old.parentWidget().layout().replaceWidget(old, self.inputs)
        old.hide()
        old.deleteLater()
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
        for widget in (self.inputs, self.list, self.back, self.next):
            widget.setEnabled(not busy)  # so that a wrong click does not end the measurement
        if not busy:
            self.back.setEnabled(self.step is not STEPS[0])
            self.next.setEnabled(self.step is not STEPS[-1])
        self.button.setEnabled(busy or not missing and all(b.isChecked() for b in self.boxes))
        again = self.step.key in self.results
        self.button.setText(
            "Cancel (Esc)" if busy else ("Measure again" if again else "Measure") if self.step.phases else "Check")
        if missing:
            self.prompt.setText("Locked for safety. These steps must pass first: " + ", ".join(missing) + ".")
        elif not busy:
            self.prompt.setText("")
            self._show_connection()
        self.prompt.setVisible(bool(self.prompt.text()))
        entry = None if busy else self.results.get(self.step.key)
        self.result.setText(self._html(entry) if entry else "")

    def set_text_size(self, factor: float) -> None:
        self._factor = factor
        self.list.setFixedWidth(round(230 * factor))
        for field in self.fields.values():
            field.setFixedWidth(round(FIELD_WIDTH * factor))

    def _user(self) -> None:
        self.cancel()
        self._refresh()

    def _show_connection(self) -> None:
        """Steps 3 and 4 show all the time what the app finds on USB."""
        if self.measurement or not (self.step.usb_check or self.step.stream_check) or not self.isVisible():
            return
        s = self.session
        if s.simulated:
            text = "● The simulated board is connected"
        elif s.connected:
            text = f"● Connected to {s.source.name}" + ("" if s.settings else ", waiting for samples…")
        elif boards := find_boards():
            text = f"◌ Board found: {boards[0]}"
        elif bootloader_present():
            text = "◌ The board is in the bootloader, ready to load the firmware"
        else:
            text = "○ No board on USB yet. Plug it in…"
        self.prompt.setText(text)
        self.prompt.show()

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
        self.session.measuring = True
        self.session.state_changed.emit()
        if self.escape is None:
            self.escape = QShortcut(QKeySequence("Esc"), self.window(), self.cancel)
        self.escape.setEnabled(True)
        if self.step.focus:
            sound.play()
            if self.focus_screen is None:
                self.focus_screen = FocusScreen()
                self.focus_screen.cancelled.connect(self.cancel)
            self.focus_screen.show_state("Get ready…", 0)
            self.focus_screen.begin()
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
            self._cancel()
            sound.play()
            if self.session.lost - m.lost_before > 0.01 * sum(map(len, m.data)):
                self.finish(Result(False, "Too many samples were lost.", hints=["Connect the board without a hub and measure again."]))
            else:
                self.finish(m.step.check(*m.data, m.rate))
            self._back_to_electrodes()
            return
        if m.phase != phase:
            sound.play()
        prompt = m.step.phases[m.phase].prompt
        if self.focus_screen and m.step.focus:
            self.focus_screen.show_state(prompt, m.seconds_to_start)
        self.prompt.setText(f"{prompt} ({m.seconds_to_start})" if m.seconds_to_start else prompt)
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

    def cancel(self) -> None:
        """By the user: nothing is saved, an earlier result stays."""
        if self.measurement:
            self._cancel()
            self._back_to_electrodes()
            self._refresh()

    def _cancel(self) -> None:
        if self.measurement is None:
            return
        self.measurement = None
        self.timeout.stop()
        self.escape.setEnabled(False)
        if self.focus_screen:
            self.focus_screen.finish()
        self.session.measuring = False
        self.session.state_changed.emit()

    def shutdown(self) -> None:
        self._cancel()
        if self.focus_screen:
            self.focus_screen.close()

    def _timed_out(self) -> None:
        self._abort("No samples with the requested settings came from the board. Reconnect it and measure again.")
