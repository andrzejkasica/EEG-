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
        self.recording = recorder.Recording(session)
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
        self.where = QLabel(wordWrap=True)
        layout.addWidget(self.where)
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
        self.recording.changed.connect(self._progress)
        self.recording.finished.connect(self._finished)
        session.state_changed.connect(self._state)
        session.users.changed.connect(self._user)
        self._user()
        self._state()

    def _user(self) -> None:
        self.where.setText(f"Recordings are saved in {recorder.FOLDER / self.session.users.current}, unfiltered, with the current board settings.")

    def _open_folder(self) -> None:
        folder = recorder.FOLDER / self.session.users.current
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    @property
    def recorder(self) -> recorder.Recorder | None:
        return self.recording.recorder

    def _state(self) -> None:
        self.button.setEnabled(bool(self.recorder) or self.session.settings is not None)
        self.mark.setEnabled(bool(self.recorder))

    def toggle(self) -> None:
        if self.recorder:
            self.recording.stop()
        elif self.recording.start(self.name.text(), self.notes.toPlainText()):
            if self._shortcut is None:  # on the window, so F8 also works on the other pages
                self._shortcut = QShortcut(QKeySequence("F8"), self.window(), self._mark)
            self.markers.clear()
            self.button.setText("Stop recording")

    def _finished(self, reason: str, text: str) -> None:
        self.button.setText("Start recording")
        self.status.setText(text if reason == recorder.STOPPED_BY_USER else f"Recording ended because {reason}. {text}")

    def _progress(self) -> None:
        r = self.recorder
        self.status.setText(f"● Recording: {r.seconds:.0f} s, {r.samples} samples, {r.lost} lost")

    def _mark(self) -> None:
        if self.recorder:
            self.session.mark(self.marker.text().strip() or "event")

    def _marked(self, text: str) -> None:
        if self.recorder:
            self.markers.addItem(f"{self.recorder.seconds:8.1f} s   {text}")
            self.markers.scrollToBottom()

    def may_close(self) -> str | None:
        return "A recording is running." if self.recorder else None

    def shutdown(self) -> None:
        self.recording.stop("the app was closed")
