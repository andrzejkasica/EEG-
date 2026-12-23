"""Where samples come from. A source is a thread that puts Frame objects, or one final
Exception, into its queue."""

import math
import queue
import random
import threading
import time

from framing import Decoder, Frame, lsb_volts
from serial import Serial, SerialException
from serial.tools import list_ports

BOARD_USB_ID = (0x0483, 0x5740)
BOOTLOADER_USB_ID = (0x0483, 0xDF11)


def find_boards() -> list[str]:
    return sorted(p.device for p in list_ports.comports() if (p.vid, p.pid) == BOARD_USB_ID)


def bootloader_present() -> bool:
    import pathlib

    want = tuple(f"{v:04x}" for v in BOOTLOADER_USB_ID)
    for d in pathlib.Path("/sys/bus/usb/devices").glob("*"):
        try:
            if ((d / "idVendor").read_text().strip(), (d / "idProduct").read_text().strip()) == want:
                return True
        except OSError:
            pass
    return False


class Source(threading.Thread):
    simulated = False

    def __init__(self, name: str) -> None:
        super().__init__(daemon=True, name=name)
        self.items: queue.SimpleQueue = queue.SimpleQueue()
        self.damaged_bytes = 0
        self._halt = threading.Event()

    def send(self, command: str) -> None:
        raise NotImplementedError

    def marker(self, text: str) -> None:
        """Told about every marker. Only the simulated board uses it, to act out the guide."""

    def close(self) -> None:
        self._halt.set()
        if self.is_alive():
            self.join(2)


class SerialSource(Source):
    def __init__(self, port: str) -> None:
        super().__init__(port)
        self._serial = Serial(port, timeout=0.05, write_timeout=1)  # opening starts the stream

    def send(self, command: str) -> None:
        self._serial.write(f"\n{command}\n".encode())

    def run(self) -> None:
        decoder = Decoder()
        try:
            while not self._halt.is_set():
                for frame in decoder.feed(self._serial.read(max(1, self._serial.in_waiting))):
                    self.items.put(frame)
                self.damaged_bytes = decoder.skipped_bytes
        except (SerialException, OSError, TypeError) as e:  # TypeError: pyserial, port closed under it
            self.items.put(e)
        finally:
            self._serial.close()


class SimulatedSource(Source):
    """Behaves like the board, with made-up signals. `speed` runs it faster for tests."""

    simulated = True

    def __init__(self, channels: int = 4, speed: float = 1.0) -> None:
        super().__init__("Simulated board")
        self.channels, self.speed = channels, speed
        self.noisy_channel: int | None = None  # tests: this channel has 20x noise
        self._now = {"input": "electrode", "gain": 24, "rate": 250}
        self._lock = threading.Lock()
        self._scene = ""
        self._restart = False

    def send(self, command: str) -> None:
        with self._lock:
            for word in command.split()[1:]:
                key, value = word.split("=")
                value = value if key == "input" else int(value)
                self._restart |= self._now[key] != value
                self._now[key] = value

    def marker(self, text: str) -> None:
        self._scene = text

    def _microvolts(self, t: float, ch: int, rate: int, drift: list[float]) -> float:
        noise = random.gauss(0, 0.14 * math.sqrt(rate / 250) * (20 if ch == self.noisy_channel else 1))
        if self._now["input"] == "short":
            return 12.0 * ch - 20 + noise
        if self._now["input"] == "test":
            return (1875.0 if (t * 2.048e6 / 2**21) % 1 < 0.5 else -1875.0) + noise
        if self._scene == "inputs jumpered":
            return 30 + 2 * noise + 0.5 * math.sin(2 * math.pi * 50 * t)
        drift[ch] = 0.995 * drift[ch] + random.gauss(0, 0.8)
        alpha = 18.0 if self._scene == "eyes closed" else 3.0
        if self._scene.startswith("cue: "):  # like C3 and C4: the side opposite to the hand gets weaker
            weaker = {"cue: right hand": 0, "cue: left hand": 1}.get(self._scene)
            alpha = 3.0 if ch == weaker else 12.0
        return (
            4000 + 900 * ch
            + drift[ch] + random.gauss(0, 2)
            + alpha * (1 + 0.4 * math.sin(2 * math.pi * 0.3 * t)) * math.sin(2 * math.pi * 10 * t + ch * 0.3)
            + 8 * math.sin(2 * math.pi * 50 * t)
        )

    def run(self) -> None:
        index, start, drift = 0, time.monotonic(), [0.0] * self.channels
        while not self._halt.is_set():
            with self._lock:
                now = dict(self._now)
                if self._restart:
                    index, start, self._restart = 0, time.monotonic(), False
            rate, gain = now["rate"], now["gain"]
            lsb = lsb_volts(gain) * 1e6
            due = min(int((time.monotonic() - start) * rate * self.speed), index + 2000)
            while index < due:
                uv = [self._microvolts(index / rate, ch, rate, drift) for ch in range(self.channels)]
                codes = [max(-(2**23), min(2**23 - 1, round(v / lsb))) for v in uv]
                self.items.put(Frame(index, codes, rate, gain, now["input"]))
                index += 1
            self._halt.wait(0.01)
