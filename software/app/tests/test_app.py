"""The whole app without a screen, with the simulated board and with a fake serial board."""

import json
import os
import pathlib
import tempfile
import time
import unittest
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from test_receiver import FakeBoard  # software/acquisition

from eegstudio import page as page_module
from eegstudio import recorder
from eegstudio.guide_steps import STEPS
from eegstudio.pages import guide as guide_module
from eegstudio.session import Session
from eegstudio.sources import SerialSource, SimulatedSource
from eegstudio.window import MainWindow

app = QApplication.instance() or QApplication([])
STEP = {s.key: i for i, s in enumerate(STEPS)}


class AppTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        for target, value in (
            (mock.patch.object(recorder, "FOLDER", self.folder), None),
            (mock.patch.object(guide_module, "PROGRESS_FILE", self.folder / "guide.json"), None),
            (mock.patch.object(guide_module, "find_boards", lambda: []), None),
            (mock.patch.object(guide_module, "bootloader_present", lambda: False), None),
        ):
            target.start()
            self.addCleanup(target.stop)
        self.session = Session()
        self.window = MainWindow(self.session)
        self.window.show()
        self.addCleanup(self.close)
        self.guide, self.live, self.record = self.window.pages[:3]
        self.messages = []
        self.session.message.connect(self.messages.append)

    def close(self):
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.window.close()

    def wait(self, condition, seconds=15):
        end = time.monotonic() + seconds
        while not condition():
            self.assertLess(time.monotonic(), end, f"timeout; messages: {self.messages}")
            QTest.qWait(10)

    def simulate(self, **options):
        source = SimulatedSource(**{"speed": 40, **options})
        self.session.use(source)
        self.wait(lambda: self.session.settings)
        return source

    def fake_board(self, **options):
        board = FakeBoard(**options)
        board.start()

        def stop():
            board.stop = True
            board.join()
        self.addCleanup(stop)
        self.session.use(SerialSource(board.port))
        return board

    def run_step(self, key, values=None):
        g = self.guide
        g.list.setCurrentRow(STEP[key])
        for box in g.boxes:
            box.setChecked(True)
        for name, text in (values or {}).items():
            g.fields[name].setText(text)
        self.assertTrue(g.button.isEnabled(), key)
        g.results.pop(key, None)
        g.button.click()
        self.wait(lambda: key in g.results or (self.messages and not g.measurement))
        return g.results.get(key)

    VOLTS = {"5v": "5.1", "3v3": "3,31", "-5v": "-4.9", "2v5": "2.5", "-2v5": "−2.5"}

    # ---- guide
    def test_whole_guide_on_a_good_board(self):
        self.simulate()
        for step in STEPS:
            entry = self.run_step(step.key, self.VOLTS if step.readings else None)
            self.assertTrue(entry["ok"], (step.key, entry))
        self.assertFalse((self.folder / "guide.json").exists(), "a rehearsal must not count for the real board")
        self.session.disconnect_source()
        self.assertEqual(self.guide.results, {})

    def test_noisy_channel_is_found_and_input_goes_back(self):
        self.simulate().noisy_channel = 2
        entry = self.run_step("noise")
        self.assertEqual([good for _, _, good in entry["rows"]], [True, True, False, True])
        self.wait(lambda: self.session.settings and self.session.settings.input == "electrode")

    def test_electrodes_are_locked_until_everything_passed(self):
        self.simulate()
        self.guide.list.setCurrentRow(STEP["contact"])
        for box in self.guide.boxes:
            box.setChecked(True)
        self.assertFalse(self.guide.button.isEnabled())
        self.guide.results.update({s.key: {"ok": True, "rows": [], "hints": [], "summary": "", "date": ""} for s in STEPS if not s.electrodes})
        self.guide._refresh()
        self.assertTrue(self.guide.button.isEnabled())
        self.guide.boxes[0].setChecked(False)
        self.assertFalse(self.guide.button.isEnabled(), "needs the safety confirmation")

    def test_wrong_voltages_and_saved_progress(self):
        entry = self.run_step("supplies", {**self.VOLTS, "5v": "5.6", "-5v": "4.9"})
        self.assertFalse(entry["ok"])
        self.assertIn("R43", entry["hints"][0])
        self.assertIn("minus sign", entry["hints"][1])
        self.assertIsNone(self.run_step("supplies", {**self.VOLTS, "5v": "abc"}))
        self.messages.clear()
        self.assertTrue(self.run_step("supplies", self.VOLTS)["ok"])
        self.assertTrue(json.loads((self.folder / "guide.json").read_text())["supplies"]["ok"])
        again = MainWindow(Session())
        self.assertTrue(again.pages[0]._passed(STEPS[STEP["supplies"]]))
        again.close()

    def test_leaving_a_step_stops_its_measurement(self):
        self.simulate(speed=1)
        self.guide.list.setCurrentRow(STEP["noise"])
        self.guide.button.click()
        self.wait(lambda: self.guide.measurement.started)
        self.guide.next.click()
        self.assertIsNone(self.guide.measurement)
        self.wait(lambda: self.session.settings.input == "electrode")

    def test_disconnect_during_a_measurement(self):
        self.simulate(speed=1)
        self.guide.list.setCurrentRow(STEP["noise"])
        self.guide.button.click()
        self.wait(lambda: self.guide.measurement.started)
        self.window.button.click()
        self.assertIsNone(self.guide.measurement)
        self.assertFalse(self.session.connected)

    # ---- serial board
    def test_serial_board_settings_and_unplug(self):
        board = self.fake_board()
        self.wait(lambda: self.session.received > 50)
        self.assertEqual((self.session.channels, self.session.lost), (4, 0))
        self.assertTrue(self.session.set_settings(input="short", gain=12, rate=500))
        self.wait(lambda: not self.session.wanted)
        self.assertEqual(board.commands, ["SET input=short gain=12 rate=500"])
        self.assertEqual(self.session.settings.gain, 12)
        board.stop = True
        board.join()
        os.close(board.slave)
        os.close(board.master)
        self.wait(lambda: not self.session.connected)
        self.assertIn("connection to the board was lost", self.messages[0])

    def test_board_that_ignores_settings(self):
        with mock.patch.object(guide_module, "TIMEOUT_MS", 500):
            self.guide.timeout.setInterval(500)
            self.fake_board(obey=False)
            self.wait(lambda: self.session.settings)
            self.guide.list.setCurrentRow(STEP["noise"])
            self.guide.button.click()
            self.wait(lambda: self.messages)
        self.assertIn("requested settings", self.messages[0])
        self.assertNotIn("noise", self.guide.results)

    def test_missing_port_gives_a_message(self):
        self.assertFalse(self.session.connect_to("/dev/does-not-exist"))
        self.assertEqual(len(self.messages), 1)

    def test_no_permission_explains_the_fix(self):
        with mock.patch("eegstudio.session.SerialSource", side_effect=PermissionError(13, "Permission denied")):
            self.session.connect_to("/dev/ttyACM0")
        self.assertIn("dialout", self.messages[0])

    # ---- recording
    def test_recording_with_a_marker_key_on_another_page(self):
        self.simulate(speed=1)
        self.window.menu.setCurrentRow(2)
        self.record.button.click()
        self.wait(lambda: self.record.recorder.samples > 50)
        self.assertFalse(self.session.set_settings(gain=12), "settings are locked while recording")
        self.window.menu.setCurrentRow(1)
        self.window.activateWindow()
        QTest.keyClick(self.window, Qt.Key.Key_F8)
        self.wait(lambda: not self.record.recorder._pending)
        self.assertIsNotNone(self.record.may_close())
        self.record.button.click()
        info = json.loads(next(self.folder.glob("*.json")).read_text())
        self.assertEqual([m["text"] for m in info["markers"]], ["event"])
        self.assertTrue(self.session.set_settings(gain=12))

    def test_recording_survives_a_disconnect_and_a_restart_of_the_board(self):
        source = self.simulate()
        self.record.button.click()
        self.wait(lambda: self.record.recorder.samples > 50)
        source.send("SET gain=8")  # behind the app's back, like a power cycle
        self.wait(lambda: not self.record.recorder)
        self.assertIn("restarted", self.record.status.text())
        self.wait(lambda: self.session.settings.gain == 8)
        self.record.button.click()
        self.wait(lambda: self.record.recorder.samples > 50)
        self.session.disconnect_source()
        self.assertIn("connection was lost", self.record.status.text())
        self.assertFalse(self.session.locked)
        self.assertEqual(len(list(self.folder.glob("*.json"))), 2)

    # ---- live view and pages
    def test_live_view_draws_all_rates_and_filters(self):
        self.simulate(speed=4)
        self.window.menu.setCurrentRow(1)
        for rate in (4000, 1000):
            self.live.rate.setCurrentIndex(self.live.rate.findData(rate))
            self.live.apply.click()
            self.wait(lambda: self.session.settings.rate == rate)
            self.live.notch.toggle()
            self.live.band.toggle()
            self.wait(lambda: self.live._curves and self.live._curves[0].getData()[0] is not None)
            self.wait(lambda: self.live._spectra[0].getData()[0] is not None)
        self.assertEqual(self.session.lost, 0)

    def test_broken_page_does_not_stop_the_app(self):
        real = page_module.importlib.import_module

        def fail(name):
            if name.endswith(".live"):
                raise RuntimeError("typo in live.py")
            return real(name)
        with mock.patch.object(page_module.importlib, "import_module", fail):
            window = MainWindow(Session())
        self.assertEqual([p.title for p in window.pages], ["Guide", "Record", "⚠ live"])
        window.close()
