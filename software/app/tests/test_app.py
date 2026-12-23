"""The whole app without a screen, with the simulated board and with a fake serial board."""

import csv
import gc
import json
import os
import pathlib
import tempfile
import threading
import time
import unittest
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox
from test_receiver import FakeBoard  # software/acquisition

from eegstudio import page as page_module
from eegstudio import recorder, sound, users
from eegstudio.checks import Result
from eegstudio.guide_steps import STEPS
from eegstudio import dsp
from eegstudio.pages import guide as guide_module
from eegstudio.pages import live, patterns
from eegstudio.session import Session
from eegstudio.sources import SerialSource, SimulatedSource
from eegstudio import window as window_module
from eegstudio.window import MainWindow

app = QApplication.instance() or QApplication([])
STEP = {s.key: i for i, s in enumerate(STEPS)}


class AppTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        self.boards, self.sounds = [], []
        for target, value in (
            (mock.patch.object(recorder, "FOLDER", self.folder / "rec"), None),
            (mock.patch.object(guide_module, "PROGRESS_FILE", self.folder / "guide.json"), None),
            (mock.patch.object(guide_module, "find_boards", lambda: self.boards), None),
            (mock.patch.object(window_module, "find_boards", lambda: self.boards), None),
            (mock.patch.object(users, "FILE", self.folder / "app/users.json"), None),
            (mock.patch.object(sound, "play", lambda: self.sounds.append(time.monotonic())), None),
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
        source = SimulatedSource(**{"speed": 20, **options})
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
        g.saved.pop(key, None)
        g.rehearsal.pop(key, None)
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
        self.assertIsNone(self.run_step("supplies", {**self.VOLTS, "5v": "-"}))
        self.messages.clear()
        self.assertTrue(self.run_step("supplies", self.VOLTS)["ok"])
        self.assertTrue(json.loads((self.folder / "guide.json").read_text())["supplies"]["ok"])
        again = MainWindow(Session())
        self.assertTrue(again.pages[0]._passed(STEPS[STEP["supplies"]]))
        again.close()

    def start_measuring(self, key):
        self.guide.list.setCurrentRow(STEP[key])
        for box in self.guide.boxes:
            box.setChecked(True)
        self.guide.button.click()
        self.wait(lambda: self.guide.measurement.started)

    def test_cancel_a_measurement(self):
        self.simulate()
        self.assertTrue(self.run_step("noise")["ok"])
        self.assertEqual(self.guide.button.text(), "Measure again")
        old = self.guide.results["noise"]
        for cancel in (self.guide.button.click, lambda: QTest.keyClick(self.window, Qt.Key.Key_Escape)):
            self.wait(lambda: self.session.settings.input == "electrode")
            self.guide.button.click()
            self.wait(lambda: self.guide.measurement.count > 0)
            self.assertEqual(self.guide.button.text(), "Cancel (Esc)")
            self.assertFalse(self.guide.next.isEnabled())
            self.record.toggle()
            self.assertIsNone(self.record.recorder, "no recording during a measurement")
            cancel()
            self.assertIsNone(self.guide.measurement)
            self.assertFalse(self.session.measuring)
            self.assertTrue(self.guide.next.isEnabled())
            self.assertIs(self.guide.results["noise"], old, "the earlier result stays")
            self.wait(lambda: self.session.settings.input == "electrode")

    def test_circle_with_countdown(self):
        self.simulate(speed=4)
        self.guide.rehearsal.update({s.key: {"ok": True, "rows": [], "hints": [], "summary": "", "date": ""} for s in STEPS if not s.electrodes})
        self.start_measuring("alpha")
        screen, seen = self.guide.focus_screen, []
        self.assertTrue(screen.isVisible())

        def look():
            state = (screen._text.split()[0], screen._number)
            if not seen or seen[-1] != state:
                seen.append(state)
            return "alpha" in self.guide.results
        self.wait(look, 30)
        expected = [(word, n) for word in ("Keep", "CLOSE") for n in (3, 2, 1, 0)]
        self.assertEqual([x for x in seen if x[0] != "Get"], expected)
        self.assertEqual(len(self.sounds), 3)  # at the start, before closing the eyes, at the end
        self.assertFalse(screen.isVisible())
        self.assertTrue(self.guide.results["alpha"]["ok"])

    def test_escape_and_closing_leave_the_circle(self):
        self.simulate(speed=1)
        self.guide.rehearsal.update({s.key: {"ok": True, "rows": [], "hints": [], "summary": "", "date": ""} for s in STEPS if not s.electrodes})
        for leave in (lambda w: QTest.keyClick(w, Qt.Key.Key_Escape), lambda w: w.close()):
            self.start_measuring("alpha")
            leave(self.guide.focus_screen)
            self.assertIsNone(self.guide.measurement)
            self.assertFalse(self.guide.focus_screen.isVisible())
        self.assertNotIn("alpha", self.guide.results)

    def test_voltage_field_takes_only_voltages(self):
        self.guide.list.setCurrentRow(STEP["supplies"])
        field = self.guide.fields["-5v"]
        for typed, kept in (("-4.912345", "-4.912"), ("12345", "12"), ("inf", ""), ("1e9", "19"), ("3,31", "3,31")):
            field.clear()
            QTest.keyClicks(field, typed)
            self.assertEqual(field.text(), kept)

    # ---- finding the board
    def test_board_connects_by_itself(self):
        board = FakeBoard()
        board.start()
        self.guide.list.setCurrentRow(STEP["firmware"])
        self.guide._show_connection()
        self.assertIn("No board", self.guide.prompt.text())
        self.boards = [board.port]
        self.window.scan()
        self.assertFalse(self.session.connected, "waits one scan for the port's permissions")
        self.window.scan()
        self.assertTrue(self.session.connected)
        self.guide._show_connection()
        self.assertIn(f"Connected to {board.port}", self.guide.prompt.text())
        self.window.button.click()
        self.window.scan()
        self.window.scan()
        self.assertFalse(self.session.connected, "the user disconnected it")
        self.window.button.click()
        self.session.source.items.put(OSError("unplugged"))
        self.wait(lambda: not self.session.connected)
        self.window.scan()
        self.window.scan()
        self.assertTrue(self.session.connected, "a lost board comes back")
        self.session.disconnect_source()
        board.stop = True
        board.join()

    def test_board_found_while_simulating(self):
        self.simulate(speed=1)
        self.boards = ["/dev/ttyACM0"]
        self.window.scan()
        self.window.scan()
        self.assertTrue(self.session.simulated)
        self.assertEqual(len(self.window.message.text().split("Your board was found")), 2)

    # ---- users and settings
    def test_users_have_their_own_settings_and_recordings(self):
        page = self.window.pages[3]
        self.session.users.set("guide", {"alpha": {"ok": True, "rows": [], "hints": [], "summary": "", "date": ""}})
        page.cues.setText("tongue, feet")
        page._save()
        self.session.users.add("Żaneta")
        self.assertEqual((page.cues.text(), self.window.user.currentText()), ("left hand, right hand, rest", "Żaneta"))
        self.assertNotIn("alpha", self.guide.results)
        self.simulate()
        self.record.button.click()
        self.assertFalse(self.window.user.isEnabled())
        self.wait(lambda: self.record.recorder.samples > 10)
        self.record.button.click()
        info = json.loads(next(self.folder.glob("rec/Żaneta/*.json")).read_text())
        self.assertEqual(info["user"], "Żaneta")
        self.session.users.rename("Ż. Nowak", self.folder / "rec")
        self.assertEqual([p.name for p in (self.folder / "rec").iterdir()], ["Ż Nowak"])
        self.session.users.select("User 1")
        self.assertEqual(page.cues.text(), "tongue, feet")
        again = users.Users()
        self.assertEqual((again.names, again.current), (["User 1", "Ż Nowak"], "User 1"))
        again.remove()
        self.assertEqual(again.names, ["Ż Nowak"])
        again.remove()
        self.assertEqual(again.names, ["Ż Nowak"], "the last user stays")
        self.assertEqual(len(list((self.folder / "rec/Ż Nowak").iterdir())), 2, "recordings are never removed")

    def test_electrode_results_belong_to_the_user_and_board_results_do_not(self):
        for key in ("noise", "contact"):
            self.guide.list.setCurrentRow(STEP[key])
            self.guide.finish(Result(True, "fine"))
        self.assertEqual(set(self.guide.results), {"noise", "contact"})
        self.assertEqual(set(json.loads((self.folder / "guide.json").read_text())), {"noise"})
        self.session.users.add("B")
        self.assertEqual(set(self.guide.results), {"noise"})
        self.session.users.select("User 1")
        self.assertEqual(set(self.guide.results), {"noise", "contact"})

    def test_user_names(self):
        u = self.session.users
        self.assertEqual(users.clean_name(" ../../a/b "), "a b")
        self.assertTrue(u.problem("///"))
        self.assertTrue(u.problem("USER 1"))
        self.assertFalse(u.problem("user 1", old="User 1"))
        for name in ("A", "B"):
            u.add(name)
            (self.folder / "rec" / name).mkdir(parents=True)
        u.remove()
        u.select("A")
        with self.assertRaises(OSError):  # B's recordings are still there
            u.rename("B", self.folder / "rec")
        self.assertEqual(u.current, "A")

    def test_damaged_users_file(self):
        for text in ("{", "[]", '{"users": {}, "current": "x"}', '{"users": 3, "current": "x"}'):
            users.FILE.parent.mkdir(exist_ok=True)
            users.FILE.write_text(text)
            self.assertEqual(users.Users().names, ["User 1"])

    def test_text_size(self):
        settings = self.window.pages[4]
        before = self.window.menu.width(), self.record.button.fontMetrics().height()
        settings.size.setCurrentIndex(2)
        settings.size.activated.emit(2)
        QTest.qWait(50)
        self.assertGreater(self.window.menu.width(), 1.4 * before[0])
        self.assertGreater(self.record.button.fontMetrics().height(), 1.3 * before[1])
        self.assertEqual(users.Users().get("text_size"), 1.5)

    def test_every_automatic_scale_can_be_chosen(self):
        offered = {self.live.scale.itemData(i) for i in range(self.live.scale.count())}
        self.assertLessEqual(set(live.SCALES), offered)
        self.assertIn(10_000, offered)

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
        info = json.loads(next(self.folder.glob("rec/User 1/*.json")).read_text())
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
        self.assertEqual(len(list(self.folder.glob("rec/User 1/*.json"))), 2)

    # ---- patterns
    def start_patterns(self, cues="left hand, right hand", repeats=2, seconds=(0.1, 0.2, 0.1), speed=1):
        source = self.simulate(speed=speed)
        self.window.menu.setCurrentRow(3)
        page = self.window.pages[3]
        page.cues.setText(cues)
        page.repeats.setValue(repeats)
        for box, value in zip((page.ready_s, page.cue_s, page.pause_s), seconds):
            box.setMinimum(0)
            box.setValue(value)
        self.assertFalse(page.start.isEnabled(), "needs the safety confirmation")
        page.safe.setChecked(True)
        spread = mock.patch.object(patterns, "PAUSE_SPREAD", 0.05)
        spread.start()
        self.addCleanup(spread.stop)
        page.start.click()
        self.assertTrue(page.phase, self.messages)
        return page, source

    def saved(self):
        path = next(self.folder.glob("rec/User 1/*.json"))
        rows = list(csv.DictReader(path.with_suffix(".csv").read_text().splitlines()))
        return json.loads(path.read_text()), rows

    def test_patterns_whole_run(self):
        page, _ = self.start_patterns(repeats=3, seconds=(0.1, 1.0, 0.1))
        self.record.toggle()
        self.assertIsNone(self.record.recorder, "only one recording at a time")
        self.assertIn("already running", self.messages[0])
        self.wait(lambda: not page.phase)
        info, rows = self.saved()
        texts = [m["text"] for m in info["markers"]]
        self.assertEqual(texts[0::3], ["ready"] * 6)
        self.assertEqual(texts[2::3], ["end"] * 6)
        self.assertEqual(sorted(texts[1::3]), ["cue: left hand"] * 3 + ["cue: right hand"] * 3)
        self.assertEqual((info["ended"], info["protocol"]["trials_per_cue"]), ("all trials are done", 3))
        self.assertEqual([r["marker"] for r in rows if r["marker"]], texts)
        for cue, end in zip(info["markers"][1::3], info["markers"][2::3]):
            self.assertAlmostEqual(end["time_s"] - cue["time_s"], 1.0, delta=0.1)
            # the saved signal really belongs to the cue: channel 1 is weaker for "right hand", channel 2 for "left hand"
            part = [r for r in rows if cue["time_s"] + 0.1 <= float(r["time_s"]) < end["time_s"] - 0.1]
            power = dsp.band_rms(self.array(part), 250, 8, 12)
            self.assertEqual(power[0] < power[1], cue["text"] == "cue: right hand")
        self.assertIn("6 of 6 trials", page.result.text())
        self.assertFalse(self.session.locked)

    @staticmethod
    def array(rows):
        import numpy as np
        return np.array([[float(r["ch1_uV"]), float(r["ch2_uV"])] for r in rows])

    def test_patterns_leaving_the_page_repeats_the_trial(self):
        page, _ = self.start_patterns()
        self.wait(lambda: page.phase == "cue")
        self.window.menu.setCurrentRow(1)
        self.assertEqual((page.phase, page.done, len(page.todo)), ("break", 0, 4))
        self.window.menu.setCurrentRow(3)
        QTest.qWait(300)
        self.assertEqual(page.phase, "break")
        page.go_on.click()
        self.wait(lambda: not page.phase)
        texts = [m["text"] for m in self.saved()[0]["markers"]]
        self.assertEqual((texts[2], texts.count("cancelled"), texts.count("end")), ("cancelled", 1, 4))

    def test_patterns_escape_makes_a_break_then_stops(self):
        page, _ = self.start_patterns()
        self.wait(lambda: page.phase == "cue")
        QTest.keyClick(self.window, Qt.Key.Key_Escape)
        self.assertEqual(page.phase, "break")
        QTest.keyClick(self.window, Qt.Key.Key_Escape)
        self.assertEqual(page.phase, "")
        self.assertFalse(self.session.locked)
        self.assertEqual(self.session.users.get("patterns")["cues"], "left hand, right hand")

    def test_patterns_break_and_disconnect(self):
        with mock.patch.object(patterns, "BREAK_EVERY", 2):
            page, _ = self.start_patterns()
            self.wait(lambda: page.phase == "break")
            self.assertEqual(page.done, 2)
            self.assertIsNotNone(page.may_close())
            page.go_on.click()
            self.session.disconnect_source()
        self.assertEqual(page.phase, "")
        self.assertFalse(page.timer.isActive())
        self.assertIn("connection was lost", page.result.text())

    def test_patterns_need_electrode_input(self):
        self.simulate()
        self.session.set_settings(input="short")
        self.wait(lambda: self.session.settings.input == "short")
        page = self.window.pages[3]
        page.safe.setChecked(True)
        page.start.click()
        self.assertEqual((page.phase, len(self.messages)), ("", 1))

    def test_pattern_cue_list(self):
        self.assertEqual(patterns.parse_cues(" left  hand,rest,, rest ,a;b"), ["left hand", "rest", "a b"])
        order = patterns.make_order(["a", "b", "c"], 5)
        self.assertTrue(all(sorted(order[i : i + 3]) == ["a", "b", "c"] for i in range(0, 15, 3)))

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

    def test_axis_limit_grows_at_once_and_shrinks_late(self):
        limit = live.SteadyLimit()
        self.assertEqual([limit(v, t) for v, t in ((10, 0), (50, 1), (10, 2), (20, 4), (10, 6.9))], [10, 50, 50, 50, 50])
        self.assertEqual(limit(10, 7), 20, "the largest recent value still fits")
        limit(5, 8)
        self.assertEqual(limit(20, 12), 20)
        self.assertEqual(limit(5, 13.5), 20, "the wait starts again")

    def test_plots_stand_still(self):
        self.simulate(speed=1)
        self.window.menu.setCurrentRow(1)
        self.wait(lambda: self.live._top.value is not None)
        seen = set()
        for _ in range(60):
            QTest.qWait(50)
            view = self.live.freq.getViewBox()
            seen.add((view.geometry().x(), self.live.plot.getViewBox().geometry().x(), *view.viewRange()[1]))
        labels = [text for level in self.live.freq.getAxis("left")._tickLevels for _, text in level if text]
        self.assertLessEqual(len(labels), 7, labels)
        self.assertLessEqual(len(seen), 2, seen)  # one growth of the range is allowed
        self.assertEqual(len({s[:2] for s in seen}), 1, seen)

    def test_garbage_is_collected_only_in_the_gui_thread(self):
        """Otherwise the app can freeze: see Session.__init__."""
        threads = []

        def note(phase, _info):
            threads.append(threading.current_thread())
        gc.callbacks.append(note)
        self.addCleanup(gc.callbacks.remove, note)
        self.simulate(speed=20)
        self.wait(lambda: len(threads) >= 4)
        self.assertEqual(set(threads), {threading.main_thread()})

    def test_broken_page_does_not_stop_the_app(self):
        real = page_module.importlib.import_module

        def fail(name):
            if name.endswith(".live"):
                raise RuntimeError("typo in live.py")
            return real(name)
        with mock.patch.object(page_module.importlib, "import_module", fail):
            window = MainWindow(Session())
        self.assertEqual([p.title for p in window.pages], ["Guide", "Record", "Patterns", "Settings", "⚠ live"])
        window.close()
