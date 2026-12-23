"""Shows the samples the EEG board streams.

    python3 receiver.py /dev/ttyACM0                 # from the board (needs pyserial)
    python3 simulator.py 200 | python3 receiver.py   # without hardware

Ctrl+C stops it and prints a summary with lost samples and damaged data.
"""

import sys
from collections.abc import Iterator

from framing import Decoder


def read_stdin() -> Iterator[bytes]:
    while chunk := sys.stdin.buffer.read1(4096):
        yield chunk


def read_port(name: str) -> Iterator[bytes]:
    import serial

    with serial.Serial(name, timeout=0.5) as port:  # opening sets DTR, which starts the stream
        while True:
            yield port.read(max(1, port.in_waiting))


def main() -> None:
    source = read_port(sys.argv[1]) if len(sys.argv) > 1 else read_stdin()
    dec = Decoder()
    try:
        for chunk in source:
            for f in dec.feed(chunk):
                print(f"{f.index:8d}: " + " ".join(f"{v:+9.2f}uV" for v in f.microvolts))
    except KeyboardInterrupt:
        pass
    except OSError as e:  # includes pyserial's errors: port missing, busy or unplugged
        print(f"\nserial port: {e}", file=sys.stderr)
    print(
        f"\n{dec.frames} samples received, {dec.lost} lost, {dec.restarts} restarts, "
        f"{dec.skipped_bytes} damaged or partial bytes, {dec.pending_bytes} bytes left over",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
