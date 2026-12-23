"""Runs receiver.py against a fake board on a virtual serial port (Linux, needs pyserial).

python3 software/acquisition/test_receiver.py
"""

import csv
import math
import os
import pathlib
import pty
import select
import subprocess
import sys
import tempfile
import threading
import time
import tty
import unittest

from framing import Frame, encode_frame

HERE = pathlib.Path(__file__).parent
RUN = "import sys, receiver; receiver.SETTINGS_TIMEOUT_S = 2; sys.exit(receiver.main())"


class FakeBoard(threading.Thread):
    """Streams frames and obeys SET, like the firmware. Sends 10x faster than real time."""

    def __init__(self, obey: bool = True, silent: bool = False) -> None:
        super().__init__(daemon=True)
        self.master, slave = pty.openpty()
        tty.setraw(slave)
        self.slave, self.port = slave, os.ttyname(slave)
        self.obey, self.silent, self.commands, self.stop = obey, silent, [], False

    def run(self) -> None:
        now, index, received = {"input": "electrode", "gain": 24, "rate": 250}, 0, b""
        while not self.stop:
            if select.select([self.master], [], [], 0)[0]:
                received += os.read(self.master, 1000)
                *lines, received = received.split(b"\n")
                for line in filter(None, lines):
                    self.commands.append(line.decode())
                    if self.obey:
                        for word in line.decode().split()[1:]:
                            key, value = word.split("=")
                            now[key] = value if key == "input" else int(value)
                        index = 0
            if not self.silent and select.select([], [self.master], [], 0.1)[1]:
                samples = [100 + (-1) ** index * 10 * n for n in range(4)]  # noise 0, 10, 20, 30 codes
                os.write(self.master, encode_frame(Frame(index, samples, now["rate"], now["gain"], now["input"])))
                index += 1
            time.sleep(0.1 / now["rate"])


class Receiver(unittest.TestCase):
    def run_receiver(self, *args: str, **board) -> tuple[subprocess.CompletedProcess, FakeBoard]:
        fake = FakeBoard(**board)
        fake.start()
        try:
            result = subprocess.run(
                [sys.executable, "-c", RUN, fake.port, *args], cwd=HERE, capture_output=True, text=True, timeout=30
            )
        finally:
            fake.stop = True
            fake.join()
        return result, fake

    def test_records_only_with_the_new_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder, "noise.csv")
            args = ["--input", "short", "--gain", "12", "--rate", "500", "--csv", str(path), "--seconds", "2"]
            result, fake = self.run_receiver(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(fake.commands, ["SET input=short gain=12 rate=500"])
            rows = list(csv.DictReader(path.read_text().splitlines()))
            self.assertEqual(len(rows), 1000)
            self.assertEqual([int(r["index"]) for r in rows], list(range(1000)))
            self.assertEqual({(r["input"], r["gain"], r["rate_sps"]) for r in rows}, {("short", "12", "500")})
            self.assertEqual(rows[500]["time_s"], "1.000000")
            lsb = 2 * 4.5 / 12 / 2**24 * 1e6
            self.assertAlmostEqual(float(rows[0]["ch4_uV"]), 130 * lsb, places=3)
            self.assertIn("1000 samples, 0 lost, 0 restarts", result.stderr)
            channel4 = result.stderr.splitlines()[-1].split()
            for got, want in zip(map(float, channel4), (4, 100 * lsb, 30 * lsb, 60 * lsb)):
                self.assertTrue(math.isclose(got, want, abs_tol=0.001), (got, want))

            before = path.read_bytes()
            result, _ = self.run_receiver(*args)
            self.assertEqual((result.returncode, path.read_bytes()), (1, before))  # never overwritten

    def test_prints_without_settings(self):
        result, fake = self.run_receiver("--seconds", "0.2")
        self.assertEqual((result.returncode, len(result.stdout.splitlines()), fake.commands), (0, 50, []))

    def test_reports_a_board_that_ignores_settings(self):
        result, _ = self.run_receiver("--gain", "6", obey=False)
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("did not take the settings", result.stderr)

    def test_reports_a_silent_board(self):
        result, _ = self.run_receiver(silent=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no samples from the board", result.stderr)


if __name__ == "__main__":
    unittest.main()
