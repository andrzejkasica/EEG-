"""Record samples to CSV with markers and notes."""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QVBoxLayout,
)

from .. import recorder
from ..page import Page


class RecordPage(Page):
    title = "Record"
    order = 30

    def __init__(self, session) -> None:
        super().__init__(session)
        self.recorder: recorder.Recorder | None = None
        self.name = QLineEdit(placeholderText="for example: eyes-closed-test")
        self.notes = QPlainTextEdit(placeholderText="Electrode positions, what you did, anything unusual")
        self.notes.setMaximumHeight(110)
        self.button = QPushButton("Start recording")
        self.button.setObjectName("primary")
        self.folder = QPushButton("Open folder")
        self.marker = QLineEdit("event")
        self.mark = QPushButton("Add marker (F8)")
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.markers = QListWidget()

        form = QFormLayout()
        form.addRow("Name:", self.name)
        form.addRow("Notes:", self.notes)
        buttons = QHBoxLayout()
        buttons.addWidget(self.button)
        buttons.addWidget(self.folder)
        buttons.addStretch()
        row = QHBoxLayout()
        row.addWidget(QLabel("Marker:"))
        row.addWidget(self.marker)
        row.addWidget(self.mark)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Recordings are saved in {recorder.FOLDER}, unfiltered, with the current board settings."))
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.status)
        layout.addLayout(row)
        layout.addWidget(self.markers, 1)

        self.button.clicked.connect(self.toggle)
        self.folder.clicked.connect(self._open_folder)
        self.mark.clicked.connect(self._mark)
        self._shortcut: QShortcut | None = None
        session.marked.connect(self._marked)
        session.state_changed.connect(self._state)
        self._state()

    def _open_folder(self) -> None:
        recorder.FOLDER.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(recorder.FOLDER)))

    def _state(self) -> None:
        if self.recorder and not self.session.connected:
            self._stop("the connection was lost")
        self.button.setEnabled(bool(self.recorder) or self.session.settings is not None)
        self.mark.setEnabled(bool(self.recorder))

    def toggle(self) -> None:
        if self.recorder:
            self._stop("stopped by the user")
            return
        try:
            self.recorder = recorder.Recorder(self.name.text(), self.notes.toPlainText(), self.session.simulated)
        except OSError as e:
            self.status.setText(f"Could not create the file: {e}")
            return
        if self._shortcut is None:  # on the window, so F8 also works on the other pages
            self._shortcut = QShortcut(QKeySequence("F8"), self.window(), self._mark)
        self.session.locked = True
        self.markers.clear()
        self.button.setText("Stop recording")
        self.session.state_changed.emit()

    def _stop(self, reason: str) -> None:
        done, self.recorder = self.recorder, None
        self.session.locked = False
        self.button.setText("Start recording")
        try:
            done.close(reason)
            text = f"Saved {done.samples} samples ({done.seconds:.1f} s, {done.lost} lost) to {done.path}"
        except OSError as e:
            text = f"The end of the recording could not be saved: {e}"
        if reason != "stopped by the user":
            text = f"Recording ended because {reason}. {text}"
        self.status.setText(text)
        self.session.state_changed.emit()

    def _mark(self) -> None:
        if self.recorder:
            self.session.mark(self.marker.text().strip() or "event")

    def _marked(self, text: str) -> None:
        if self.recorder:
            self.recorder.mark(text)
            self.markers.addItem(f"{self.recorder.seconds:8.1f} s   {text}")
            self.markers.scrollToBottom()

    def on_block(self, block) -> None:
        if not self.recorder:
            return
        if block.new_segment and self.recorder.samples:
            self._stop("the board restarted or its settings changed")
            return
        try:
            self.recorder.add(block)
        except OSError as e:
            self._stop(f"the file could not be written ({e})")
            return
        r = self.recorder
        self.status.setText(f"● Recording: {r.seconds:.0f} s, {r.samples} samples, {r.lost} lost")

    def may_close(self) -> str | None:
        return "A recording is running." if self.recorder else None

    def shutdown(self) -> None:
        if self.recorder:
            self._stop("the app was closed")
