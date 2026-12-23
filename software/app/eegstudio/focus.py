"""Full-screen circle with a countdown, to look at while the brain signal is measured."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget


class FocusScreen(QWidget):
    cancelled = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EEG Studio: measuring")
        self._text, self._number = "", 0
        self._open = False
        button = QPushButton("Cancel (Esc)")
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(self.cancelled)
        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)

    def begin(self) -> None:
        self._open = True
        self.showFullScreen()
        self.activateWindow()

    def finish(self) -> None:
        self._open = False
        self.hide()

    def show_state(self, text: str, number: int) -> None:
        """number: 3, 2, 1 during the countdown, 0 while measuring (nothing moves then)."""
        if (text, number) != (self._text, self._number):
            self._text, self._number = text, number
            self.update()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.cancelled.emit()

    def closeEvent(self, event) -> None:
        if self._open:
            self.cancelled.emit()
        event.accept()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#181818"))
        w, h = self.width(), self.height()
        size = min(w, h) * 0.3
        circle = QRectF((w - size) / 2, (h - size) / 2, size, size)
        p.setPen(QPen(QColor("#e8e8e8"), max(3.0, size / 40)))
        p.drawEllipse(circle)
        font = QFont(self.font())
        if self._number:
            font.setPixelSize(int(size * 0.5))
            p.setFont(font)
            p.drawText(circle, Qt.AlignmentFlag.AlignCenter, str(self._number))
        else:  # a small point to look at
            p.setBrush(QColor("#e8e8e8"))
            dot = size / 20
            p.drawEllipse(QRectF((w - dot) / 2, (h - dot) / 2, dot, dot))
        font.setPixelSize(max(20, int(h * 0.045)))
        p.setFont(font)
        p.drawText(QRectF(w * 0.05, 0, w * 0.9, (h - size) / 2), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._text)
