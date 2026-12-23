"""USB frame format: encode, decode, resynchronise, count lost samples.

The firmware side and the byte layout are in firmware/Core/Inc/eeg_frame.h.
firmware/tests checks both sides against each other.
"""

import binascii
import struct
from dataclasses import dataclass

SYNC = b"\xa5\x5a"
VERSION = 2
CHANNEL_COUNTS = (4, 6, 8)  # ADS1299-4, -6, ADS1299
HEADER = struct.Struct(">2sBBBIBB")
OVERHEAD = HEADER.size + 2  # plus CRC

VREF = 4.5
RATES_SPS = {2: 4000, 3: 2000, 4: 1000, 5: 500, 6: 250}  # CONFIG1 DR code
GAINS = {0: 1, 1: 2, 2: 4, 3: 6, 4: 8, 5: 12, 6: 24}  # CHnSET gain code
INPUTS = {0: "electrode", 1: "short", 2: "test"}


def lsb_volts(gain: int) -> float:
    return 2 * VREF / gain / 2**24


@dataclass
class Frame:
    index: int  # samples since start
    samples: list[int]  # signed 24-bit codes, channel 1 first
    rate_sps: int = 250
    gain: int = 24
    input: str = "electrode"
    lead_off_p: int = 0  # bit 0 = channel 1; only valid with lead-off detection on
    lead_off_n: int = 0

    @property
    def microvolts(self) -> list[float]:
        scale = lsb_volts(self.gain) * 1e6
        return [s * scale for s in self.samples]


def _code(table: dict, value) -> int:
    return next(code for code, v in table.items() if v == value)


def encode_frame(f: Frame) -> bytes:
    if len(f.samples) not in CHANNEL_COUNTS:
        raise ValueError(f"channel count must be one of {CHANNEL_COUNTS}, got {len(f.samples)}")
    settings = _code(INPUTS, f.input) << 6 | _code(RATES_SPS, f.rate_sps) << 3 | _code(GAINS, f.gain)
    body = HEADER.pack(SYNC, VERSION, len(f.samples), settings, f.index, f.lead_off_p, f.lead_off_n)
    body += b"".join(s.to_bytes(3, "big", signed=True) for s in f.samples)
    return body + binascii.crc_hqx(body, 0xFFFF).to_bytes(2, "big")


class Decoder:
    """Feed it bytes in any chunks; it returns the complete, valid frames."""

    def __init__(self) -> None:
        self._buf = bytearray()
        self._next: int | None = None
        self.frames = 0
        self.lost = 0  # samples missing between received frames
        self.restarts = 0  # the board started counting again
        self.skipped_bytes = 0  # bytes that were not part of a valid frame

    @property
    def pending_bytes(self) -> int:
        return len(self._buf)

    def feed(self, data: bytes) -> list[Frame]:
        self._buf += data
        out = []
        while (frame := self._take()) is not None:
            if self._next is not None:
                if frame.index >= self._next:
                    self.lost += frame.index - self._next
                else:
                    self.restarts += 1
            self._next = frame.index + 1
            self.frames += 1
            out.append(frame)
        return out

    def _skip(self, count: int) -> None:
        del self._buf[:count]
        self.skipped_bytes += count

    def _take(self) -> Frame | None:
        buf = self._buf
        while True:
            start = buf.find(SYNC)
            if start < 0:
                # keep a last byte that may be the first half of the sync word
                self._skip(len(buf) - (1 if buf.endswith(SYNC[:1]) else 0))
                return None
            self._skip(start)
            if len(buf) < HEADER.size:
                return None
            _, version, count, settings, index, lead_p, lead_n = HEADER.unpack_from(buf)
            rate, gain = RATES_SPS.get(settings >> 3 & 7), GAINS.get(settings & 7)
            source = INPUTS.get(settings >> 6)
            if version != VERSION or count not in CHANNEL_COUNTS or None in (rate, gain, source):
                self._skip(1)
                continue
            size = OVERHEAD + 3 * count
            if len(buf) < size:
                return None
            if binascii.crc_hqx(bytes(buf[:size]), 0xFFFF) != 0:  # CRC over data + CRC is 0
                self._skip(1)
                continue
            samples = [
                int.from_bytes(buf[i : i + 3], "big", signed=True)
                for i in range(HEADER.size, size - 2, 3)
            ]
            del buf[:size]
            return Frame(index, samples, rate, gain, source, lead_p, lead_n)
