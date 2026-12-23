"""python3 software/acquisition/test_framing.py"""

import random
import unittest

from framing import Decoder, Frame, encode_frame


def frame(i: int, channels: int = 4) -> Frame:
    rnd = random.Random(i)
    return Frame(i, [rnd.randint(-(2**23), 2**23 - 1) for _ in range(channels)], 500, 12, "test", i & 255, 3)


class Framing(unittest.TestCase):
    def test_known_bytes(self):
        # written out by hand from eeg_frame.h; CRC from the CCITT-FALSE definition
        got = encode_frame(Frame(258, [1, -1, 0x7FFFFF, -0x800000], 250, 24, "short", 5, 6))
        self.assertEqual(got[:-2].hex(), "a55a02047600000102" "0506" "000001" "ffffff" "7fffff" "800000")
        self.assertEqual(len(got), 25)

    def test_round_trip_in_any_chunks(self):
        for channels in (4, 6, 8):
            frames = [frame(i, channels) for i in range(40)]
            data = b"".join(map(encode_frame, frames))
            for size in (1, 7, 64, len(data)):
                dec = Decoder()
                got = [f for i in range(0, len(data), size) for f in dec.feed(data[i : i + size])]
                self.assertEqual(got, frames)
                self.assertEqual((dec.lost, dec.skipped_bytes, dec.pending_bytes), (0, 0, 0))

    def test_joining_mid_stream(self):
        data = b"".join(encode_frame(frame(i)) for i in range(5))
        for cut in range(1, 25):
            self.assertEqual([f.index for f in Decoder().feed(data[cut:])], [1, 2, 3, 4])

    def test_every_damaged_byte_is_rejected(self):
        good = [encode_frame(frame(i)) for i in range(4)]
        for pos in range(25):
            bad = bytearray(good[1])
            bad[pos] ^= 0x10
            dec = Decoder()
            got = dec.feed(good[0] + bytes(bad) + good[2] + good[3])
            self.assertEqual(got, [frame(0), frame(2), frame(3)])
            self.assertEqual(dec.lost, 1)

    def test_sync_word_inside_the_data(self):
        f = Frame(0, [int.from_bytes(b"\x5a\xa5\x5a", "big")] * 4)
        data = encode_frame(f)
        self.assertEqual(Decoder().feed(data[2:] + data), [f])

    def test_lost_samples_and_restart(self):
        dec = Decoder()
        dec.feed(b"".join(encode_frame(frame(i)) for i in (10, 11, 15, 16, 0, 1)))
        self.assertEqual((dec.frames, dec.lost, dec.restarts), (6, 3, 1))


if __name__ == "__main__":
    unittest.main()
