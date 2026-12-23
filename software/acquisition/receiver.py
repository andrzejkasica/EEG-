"""Shows or records the samples the EEG board streams.

    python3 receiver.py /dev/ttyACM0                          # print samples
    python3 receiver.py /dev/ttyACM0 --input short --csv noise.csv --seconds 60
    python3 receiver.py /dev/ttyACM0 --input test --gain 12 --rate 500
    python3 simulator.py 200 | python3 receiver.py            # without hardware

Settings stay on the board until they are changed or it loses power. With settings given,
only samples taken with them are shown and recorded. Ctrl+C stops and prints a summary.
Reading a port needs pyserial.
"""

import argparse
import csv
import math
import sys
import time
from collections.abc import Iterator

from framing import GAINS, INPUTS, RATES_SPS, Decoder, Frame

SETTINGS_TIMEOUT_S = 10  # the board needs about 4 s after power-up


class Stats:
    """Offset, RMS noise and peak-to-peak of each channel, in uV."""

    def __init__(self) -> None:
        self.count = 0

    def add(self, uv: list[float]) -> None:
        if self.count == 0:
            self.mean, self.square = [0.0] * len(uv), [0.0] * len(uv)
            self.low, self.high = list(uv), list(uv)
        self.count += 1
        for i, v in enumerate(uv):
            delta = v - self.mean[i]
            self.mean[i] += delta / self.count
            self.square[i] += delta * (v - self.mean[i])
            self.low[i], self.high[i] = min(self.low[i], v), max(self.high[i], v)

    def lines(self) -> list[str]:
        if self.count == 0:
            return []
        out = ["channel   offset uV   noise uV RMS   peak-to-peak uV"]
        for i, mean in enumerate(self.mean):
            rms = math.sqrt(self.square[i] / self.count)
            out.append(f"{i + 1:7d} {mean:11.3f} {rms:14.4f} {self.high[i] - self.low[i]:17.4f}")
        return out


class CsvWriter:
    """One row per sample. time_s = index / rate, so it restarts when the board restarts."""

    def __init__(self, file) -> None:
        self._csv = csv.writer(file)
        self._header = False

    def add(self, f: Frame, uv: list[float]) -> None:
        if not self._header:
            channels = [f"ch{i + 1}_uV" for i in range(len(uv))]
            self._csv.writerow(["index", "time_s", "input", "gain", "rate_sps", "lead_off_p", "lead_off_n", *channels])
            self._header = True
        self._csv.writerow(
            [f.index, f"{f.index / f.rate_sps:.6f}", f.input, f.gain, f.rate_sps, f.lead_off_p, f.lead_off_n]
            + [f"{v:.4f}" for v in uv]
        )


def read_stdin() -> Iterator[bytes]:
    while chunk := sys.stdin.buffer.read1(4096):
        yield chunk


def read_port(name: str, command: str | None) -> Iterator[bytes]:
    import serial

    with serial.Serial(name, timeout=0.2) as port:  # opening sets DTR, which starts the stream
        if command:
            port.write(f"\n{command}\n".encode())  # first newline ends any half-received line
        while True:
            yield port.read(max(1, port.in_waiting))


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Show or record samples from the EEG board.")
    p.add_argument("port", nargs="?", help="serial port, e.g. /dev/ttyACM0; default: read stdin")
    p.add_argument("--input", choices=INPUTS.values(), help="electrode, short (noise check) or test (square wave)")
    p.add_argument("--gain", type=int, choices=sorted(GAINS.values()))
    p.add_argument("--rate", type=int, choices=sorted(RATES_SPS.values()), help="samples per second")
    p.add_argument("--csv", metavar="FILE", help="record to a new file instead of printing samples")
    p.add_argument("--seconds", type=float, help="stop after this many seconds of samples")
    args = p.parse_args()
    if not args.port and (args.input or args.gain or args.rate):
        p.error("changing settings needs a serial port")
    return args


def run(args: argparse.Namespace, dec: Decoder, stats: Stats, writer: CsvWriter | None) -> str | None:
    """Returns an error message, or None."""
    wanted = {k: v for k, v in (("input", args.input), ("gain", args.gain), ("rate_sps", args.rate)) if v is not None}
    command = None
    if wanted:
        command = "SET " + " ".join(f"{k.removesuffix('_sps')}={v}" for k, v in wanted.items())
    deadline = time.monotonic() + SETTINGS_TIMEOUT_S
    active = not wanted
    shown = 0.0
    for chunk in read_port(args.port, command) if args.port else read_stdin():
        for f in dec.feed(chunk):
            matches = all(getattr(f, k) == v for k, v in wanted.items())
            if not active:
                if not matches:
                    continue
                active = True
                dec.lost = dec.restarts = 0  # count from here
                print(f"input {f.input}, gain {f.gain}, {f.rate_sps} samples/s", file=sys.stderr)
            elif not matches:
                return "the board changed its settings (reset?), stopped"
            uv = f.microvolts
            stats.add(uv)
            if writer:
                writer.add(f, uv)
            else:
                print(f"{f.index:8d}: " + " ".join(f"{v:+9.2f}uV" for v in uv))
            if args.seconds and stats.count >= args.seconds * f.rate_sps:
                return None
        now = time.monotonic()
        if stats.count == 0 and args.port and now > deadline:
            if dec.frames:
                return "the board did not take the settings"
            return "no samples from the board (LED_2 on means the ADS1299 did not start)"
        if writer and stats.count and now - shown >= 1:
            shown = now
            print(f"\r{stats.count} samples recorded", end="", file=sys.stderr)
    return None


def main() -> int:
    args = parse_args()
    dec, stats = Decoder(), Stats()
    file = error = None
    try:
        if args.csv:
            file = open(args.csv, "x", newline="")  # never overwrites a recording
        error = run(args, dec, stats, CsvWriter(file) if file else None)
    except KeyboardInterrupt:
        pass
    except OSError as e:  # includes pyserial's errors: port missing, busy or unplugged
        error = str(e)
    finally:
        if file:
            file.close()
    print(
        f"\n{stats.count} samples, {dec.lost} lost, {dec.restarts} restarts, "
        f"{dec.skipped_bytes} damaged or partial bytes",
        *stats.lines(),
        sep="\n",
        file=sys.stderr,
    )
    if error:
        print(f"error: {error}", file=sys.stderr)
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
