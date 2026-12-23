"""Live view: scrolling channels, spectrum and board settings."""

import numpy as np
import pyqtgraph as pg
from framing import GAINS, INPUTS, RATES_SPS
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .. import dsp
from ..page import Page
from ..session import History

INPUT_NAMES = {"electrode": "Electrodes", "short": "Shorted (noise)", "test": "Test signal"}
SECONDS = (2, 5, 10, 20)
SCALES = (1, 5, 10, 20, 50, 100, 200, 500, 1000, 5000)
MAX_POINTS = 2000


class LivePage(Page):
    title = "Live view"
    order = 20

    def __init__(self, session) -> None:
        super().__init__(session)
        self._filter = None
        self._shown = History(1, 1)  # filtered samples
        self._curves: list = []
        self._spectra: list = []

        self.notch = QCheckBox("Remove 50 Hz", checked=True)
        self.band = QCheckBox("Only 0.5-45 Hz", checked=True)
        self.seconds = QComboBox()
        for s in SECONDS:
            self.seconds.addItem(f"{s} s", s)
        self.seconds.setCurrentIndex(1)
        self.scale = QComboBox()
        self.scale.addItem("Automatic", None)
        for s in SCALES:
            self.scale.addItem(f"{s} µV" if s < 1000 else f"{s // 1000} mV", s)
        self.input = QComboBox()
        for code in INPUTS.values():
            self.input.addItem(INPUT_NAMES[code], code)
        self.gain, self.rate = QComboBox(), QComboBox()
        for g in GAINS.values():
            self.gain.addItem(str(g), g)
        for r in sorted(RATES_SPS.values()):
            self.rate.addItem(f"{r}/s", r)
        self.apply = QPushButton("Apply")

        view = QHBoxLayout()
        for w in (self.notch, self.band, QLabel("Time:"), self.seconds, QLabel("Per channel:"), self.scale):
            view.addWidget(w)
        view.addStretch()
        board = QHBoxLayout()
        for w in (QLabel("Input:"), self.input, QLabel("Gain:"), self.gain, QLabel("Rate:"), self.rate, self.apply):
            board.addWidget(w)
        board.addStretch()

        self.plot = pg.PlotWidget()
        self.plot.setLabel("bottom", "Time", units="s")
        self.plot.showGrid(x=True, alpha=0.25)
        self.plot.setMouseEnabled(False, False)
        self.plot.hideButtons()
        self.freq = pg.PlotWidget()
        self.freq.setLabel("bottom", "Frequency (Hz)")
        self.freq.setLabel("left", "µV/√Hz")
        self.freq.setLogMode(y=True)
        self.freq.showGrid(x=True, y=True, alpha=0.25)
        self.info = QLabel("Connect a board, or choose the simulated board.")

        layout = QVBoxLayout(self)
        layout.addLayout(view)
        layout.addLayout(board)
        layout.addWidget(self.info)
        layout.addWidget(self.plot, 3)
        layout.addWidget(self.freq, 2)

        self.notch.toggled.connect(self._restart)
        self.band.toggled.connect(self._restart)
        self.apply.clicked.connect(self._apply)
        session.state_changed.connect(self._state)
        self._timer = QTimer(self, interval=40, timeout=self._draw)
        self._timer.start()
        self._ticks = 0
        self._state()

    def _apply(self) -> None:
        self.session.set_settings(
            input=self.input.currentData(), gain=self.gain.currentData(), rate=self.rate.currentData()
        )

    def _state(self) -> None:
        self.apply.setEnabled(self.session.connected and not self.session.locked)
        if not self.session.connected:
            self.info.setText("Connect a board, or choose the simulated board.")
        elif self.session.settings is None:
            self.info.setText("Waiting for samples…")
        else:
            self.info.setText("Waiting for the new settings…" if self.session.wanted else "")

    def _restart(self) -> None:
        """Filter the stored samples again after a filter was switched."""
        s = self.session
        if s.settings is None:
            return
        self._new_filter(s.settings.rate, s.channels)
        self._shown.add(self._filter(s.last_seconds(max(SECONDS))))

    def _new_filter(self, rate: int, channels: int) -> None:
        low, high = (0.5, 45.0) if self.band.isChecked() else (None, None)
        self._filter = dsp.LiveFilter(rate, channels, self.notch.isChecked(), low, high)
        self._shown = History(channels, max(SECONDS) * rate)

    def on_block(self, block) -> None:
        if block.new_segment or self._filter is None:
            s = block.settings
            for box, value in ((self.input, s.input), (self.gain, s.gain), (self.rate, s.rate)):
                box.setCurrentIndex(box.findData(value))
            self._new_filter(s.rate, block.uv.shape[1])
        self._shown.add(self._filter(block.uv))

    def _make_curves(self, count: int) -> None:
        self.plot.clear()
        self.freq.clear()
        colors = [pg.intColor(i, max(count, 6), minValue=220) for i in range(count)]
        self._curves = [self.plot.plot(pen=pg.mkPen(c, width=1)) for c in colors]
        self._spectra = [self.freq.plot(pen=pg.mkPen(c, width=1)) for c in colors]

    def _draw(self) -> None:
        settings = self.session.settings
        if not self.isVisible() or settings is None:
            return
        window = self.seconds.currentData()
        data = self._shown.last(window * settings.rate)
        if len(data) < 2:
            return
        count = data.shape[1]
        if len(self._curves) != count:
            self._make_curves(count)
        center = np.median(data, axis=0)
        spread = np.percentile(np.abs(data - center), 99.5, axis=0).max()
        step = self.scale.currentData() or min((s for s in SCALES if s >= 2.2 * spread), default=2.2 * spread)
        every = max(1, len(data) // MAX_POINTS)
        t = np.arange(-len(data), 0)[::every] / settings.rate
        for i, curve in enumerate(self._curves):
            curve.setData(t, (data[::every, i] - center[i]) / step - i)
        self.plot.setXRange(-window, 0, padding=0)
        self.plot.setYRange(-count + 0.4, 0.6, padding=0)
        self.plot.getAxis("left").setTicks([[(-i, f"ch{i + 1}") for i in range(count)]])
        name = f"{step:g} µV" if step < 1000 else f"{step / 1000:g} mV"
        self.plot.setTitle(f"Distance between channels: {name}", size="9pt")

        self._ticks += 1
        raw = self.session.last_seconds(8)
        if self._ticks % 10 == 0 and len(raw) >= 2 * settings.rate:
            f, density = dsp.spectrum(raw, settings.rate)
            keep = (f >= 0.5) & (f <= min(125, settings.rate / 2))
            for i, curve in enumerate(self._spectra):
                curve.setData(f[keep], np.maximum(density[keep, i], 1e-4))
