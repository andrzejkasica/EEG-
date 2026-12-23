"""Main window: menu of pages on the left, connection and status at the top."""

import pyqtgraph as pg
from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import (
    QApplication, QComboBox, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMessageBox, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from .page import load_pages
from .session import SIMULATED, Session
from .sources import find_boards


def style(factor: float, dark: bool) -> str:
    def pt(size: float) -> str:
        return f"{size * factor:g}pt"
    message = "background: #4a3b00; color: #ffe9a8;" if dark else "background: #fff3cd; color: #4a3b00;"
    return f"""
QWidget {{ font-size: {pt(11)}; }}
#menu {{ font-size: {pt(12)}; border: none; }}
#menu::item {{ padding: 10px 14px; }}
#heading {{ font-size: {pt(17)}; font-weight: bold; }}
#prompt {{ font-size: {pt(14)}; font-weight: bold; }}
#primary {{ padding: 8px 22px; font-weight: bold; }}
QCheckBox::indicator {{ width: {round(16 * factor)}px; height: {round(16 * factor)}px; }}
#message {{ padding: 8px; {message} }}
"""


INPUT_NAMES = {"electrode": "electrodes", "short": "inputs shorted", "test": "test signal"}


class MainWindow(QMainWindow):
    def __init__(self, session: Session) -> None:
        super().__init__()
        pg.setConfigOptions(antialias=False)
        self.session = session
        self.setWindowTitle("EEG Studio")
        self.resize(1150, 780)
        self._style = None
        self._known: list[str] = []  # boards seen by the last scan
        self._waiting = ""  # a new board, connected at the next scan

        self.status = QLabel()
        self.devices = QComboBox()
        self.devices.setMinimumWidth(180)
        self.button = QPushButton()
        top = QHBoxLayout()
        self.user = QComboBox()
        self.user.setToolTip("Current user. Add users on the Settings page.")
        top.addWidget(self.status, 1)
        top.addWidget(self.user)
        top.addWidget(self.devices)
        top.addWidget(self.button)

        self.message = QLabel(objectName="message", wordWrap=True)
        self.message.setTextInteractionFlags(self.message.textInteractionFlags().TextSelectableByMouse)
        self.message.hide()
        self._hide_message = QTimer(self, singleShot=True, interval=20_000, timeout=self.message.hide)

        self.menu = QListWidget(objectName="menu")
        self.stack = QStackedWidget()
        self.pages = load_pages(session)
        for page in self.pages:
            self.menu.addItem(page.title)
            self.stack.addWidget(page)
        self.menu.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.menu.setCurrentRow(0)

        middle = QHBoxLayout()
        middle.addWidget(self.menu)
        middle.addWidget(self.stack, 1)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addLayout(top)
        layout.addWidget(self.message)
        layout.addLayout(middle, 1)
        self.setCentralWidget(root)

        self.button.clicked.connect(self._toggle)
        self.user.activated.connect(lambda: session.users.select(self.user.currentText()))
        session.users.changed.connect(self._user)
        session.state_changed.connect(self._state)
        session.message.connect(self.show_message)
        session.dropped.connect(self._forget_boards)
        self._scan = QTimer(self, interval=1000, timeout=self.scan)
        self._scan.start()
        self.scan()
        self._waiting = ""  # connect_at_start decides about boards that were there already
        self._user()
        self._state()

    def _user(self) -> None:
        users = self.session.users
        self.user.clear()
        self.user.addItems(users.names)
        self.user.setCurrentText(users.current)
        self._apply_style()

    def _apply_style(self) -> None:
        dark = QApplication.palette().window().color().lightness() < 128
        factor = float(self.session.users.get("text_size", 1.0))
        if (factor, dark) == self._style:
            return
        self._style = (factor, dark)
        self.setStyleSheet(style(factor, dark))
        self.menu.setFixedWidth(round(150 * factor))
        for page in self.pages:
            page.set_text_size(factor)

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and self._style:  # dark mode was switched
            QTimer.singleShot(0, self._apply_style)

    def connect_at_start(self, simulated: bool) -> None:
        boards = find_boards()
        if simulated or boards:
            self.devices.setCurrentText(SIMULATED if simulated else boards[0])
            self._toggle()

    def _forget_boards(self) -> None:
        """So that the lost board connects again as soon as it is back."""
        self._known = []

    def scan(self) -> None:
        """Keeps the device list up to date and connects a newly plugged board."""
        boards = find_boards()
        new = [b for b in boards if b not in self._known]
        self._known = boards
        if self.session.connected:
            self._waiting = ""
            if new and self.session.simulated:
                self.show_message("Your board was found. Disconnect the simulated board, then connect it.")
            return
        names = [*boards, SIMULATED]
        old = [self.devices.itemText(i) for i in range(self.devices.count())]
        if names != old:
            self.devices.clear()
            self.devices.addItems(names)
        if self._waiting in boards:
            self.devices.setCurrentText(self._waiting)
            self._waiting = ""
            self._toggle()
        else:  # one more second, so that Linux can set the port's permissions first
            self._waiting = new[0] if new else ""

    def _toggle(self) -> None:
        if self.session.connected:
            if self._ask_about_running_work("Disconnect"):
                self.session.disconnect_source()
        else:
            self.message.hide()
            self.session.connect_to(self.devices.currentText())

    def _state(self) -> None:
        s = self.session
        self.button.setText("Disconnect" if s.connected else "Connect")
        self.devices.setEnabled(not s.connected)
        self.user.setEnabled(not (s.locked or s.measuring))
        if not s.connected:
            text = "○ Not connected"
        elif s.settings is None:
            text = "◌ Waiting for samples…"
        else:
            text = (
                f"● {s.source.name}   {s.channels} channels   {s.settings.rate}/s   gain {s.settings.gain}   "
                f"{INPUT_NAMES[s.settings.input]}   {s.lost} lost"
            )
        self.status.setText(text)

    def show_message(self, text: str) -> None:
        self.message.setText(text)
        self.message.show()
        self._hide_message.start()

    def _ask_about_running_work(self, action: str) -> bool:
        reasons = [r for p in self.pages if (r := p.may_close())]
        if not reasons:
            return True
        answer = QMessageBox.question(self, "EEG Studio", f"{' '.join(reasons)} {action} anyway? What was recorded so far is kept.")
        return answer == QMessageBox.StandardButton.Yes

    def closeEvent(self, event) -> None:
        if not self._ask_about_running_work("Close"):
            event.ignore()
            return
        for page in self.pages:
            page.shutdown()
        self.session.disconnect_source()
        event.accept()
