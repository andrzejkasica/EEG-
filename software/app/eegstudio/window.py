"""Main window: menu of pages on the left, connection and status at the top."""

import pyqtgraph as pg
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from .page import load_pages
from .session import SIMULATED, Session
from .sources import find_boards

STYLE = """
QWidget { font-size: 11pt; }
#menu { font-size: 12pt; border: none; }
#menu::item { padding: 10px 14px; }
#heading { font-size: 17pt; font-weight: bold; }
#prompt { font-size: 14pt; font-weight: bold; }
#primary { padding: 8px 22px; font-weight: bold; }
#message { padding: 8px; background: #fff3cd; color: #4a3b00; }
"""
INPUT_NAMES = {"electrode": "electrodes", "short": "inputs shorted", "test": "test signal"}


class MainWindow(QMainWindow):
    def __init__(self, session: Session) -> None:
        super().__init__()
        pg.setConfigOptions(antialias=False)
        self.session = session
        self.setWindowTitle("EEG Studio")
        self.resize(1150, 780)
        self.setStyleSheet(STYLE)

        self.status = QLabel()
        self.devices = QComboBox()
        self.devices.setMinimumWidth(180)
        self.button = QPushButton()
        top = QHBoxLayout()
        top.addWidget(self.status, 1)
        top.addWidget(self.devices)
        top.addWidget(self.button)

        self.message = QLabel(objectName="message", wordWrap=True)
        self.message.setTextInteractionFlags(self.message.textInteractionFlags().TextSelectableByMouse)
        self.message.hide()
        self._hide_message = QTimer(self, singleShot=True, interval=20_000, timeout=self.message.hide)

        self.menu = QListWidget(objectName="menu")
        self.menu.setFixedWidth(150)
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
        session.state_changed.connect(self._state)
        session.message.connect(self.show_message)
        self._scan = QTimer(self, interval=1000, timeout=self.scan)
        self._scan.start()
        self.scan()
        self._state()

    def connect_at_start(self, simulated: bool) -> None:
        boards = find_boards()
        if simulated or boards:
            self.devices.setCurrentText(SIMULATED if simulated else boards[0])
            self._toggle()

    def scan(self) -> None:
        """Keeps the device list up to date; a newly plugged board gets selected."""
        if self.session.connected:
            return
        names = [*find_boards(), SIMULATED]
        old = [self.devices.itemText(i) for i in range(self.devices.count())]
        if names != old:
            self.devices.clear()
            self.devices.addItems(names)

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
