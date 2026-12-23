"""Users and text size."""

from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QInputDialog, QLabel, QMessageBox, QPushButton, QVBoxLayout

from .. import recorder
from ..page import Page

TEXT_SIZES = {"Normal": 1.0, "Large": 1.25, "Very large": 1.5}


class SettingsPage(Page):
    title = "Settings"
    order = 90

    def __init__(self, session) -> None:
        super().__init__(session)
        self.users = session.users
        self.user = QLabel()
        self.add, self.rename, self.remove = QPushButton("Add user…"), QPushButton("Rename…"), QPushButton("Remove…")
        self.size = QComboBox()
        for name, factor in TEXT_SIZES.items():
            self.size.addItem(name, factor)
        self.folder = QLabel(wordWrap=True)
        row = QHBoxLayout()
        for w in (self.user, self.add, self.rename, self.remove):
            row.addWidget(w)
        row.addStretch()
        form = QFormLayout()
        form.addRow("Current user:", row)
        form.addRow("Recordings:", self.folder)
        form.addRow("Text size:", self.size)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(QLabel(
            "Each user has their own recordings folder, pattern settings, electrode results and text size. "
            "The checks of the board itself are shared. Change the user at the top of the window.", wordWrap=True))
        layout.addStretch()

        self.add.clicked.connect(self._add)
        self.rename.clicked.connect(self._rename)
        self.remove.clicked.connect(self._remove)
        self.size.activated.connect(self._size)
        self.users.changed.connect(self._show)
        session.state_changed.connect(self._state)
        self._show()

    def _show(self) -> None:
        self.user.setText(f"<b>{self.users.current}</b>")
        self.folder.setText(str(recorder.FOLDER / self.users.current))
        self.size.setCurrentIndex(max(0, self.size.findData(self.users.get("text_size", 1.0))))
        self._state()

    def _state(self) -> None:
        free = not (self.session.locked or self.session.measuring)
        self.add.setEnabled(free)
        self.rename.setEnabled(free)
        self.remove.setEnabled(free and len(self.users.names) > 1)

    def _size(self) -> None:
        self.users.set("text_size", self.size.currentData())
        self.users.changed.emit()

    def _ask(self, title: str, text: str = "") -> str:
        name, ok = QInputDialog.getText(self, title, "Name:", text=text)
        if not ok:
            return ""
        if problem := self.users.problem(name, old=text):
            self.session.message.emit(problem)
            return ""
        return name

    def _add(self) -> None:
        if name := self._ask("Add user"):
            self.users.add(name)

    def _rename(self) -> None:
        if name := self._ask("Rename user", self.users.current):
            try:
                self.users.rename(name, recorder.FOLDER)
            except OSError as e:
                self.session.message.emit(f"The user was not renamed: {e}")

    def _remove(self) -> None:
        text = f"Remove {self.users.current} and their settings? The recordings stay in {recorder.FOLDER / self.users.current}."
        if QMessageBox.question(self, "Remove user", text) == QMessageBox.StandardButton.Yes:
            self.users.remove()
