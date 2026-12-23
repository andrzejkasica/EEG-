"""What the guide says and checks. Limits come from docs/ORDERING_AND_DECISIONS.md section 3
and docs/firmware/ads1299-power-up.md. Text is HTML."""

from collections.abc import Callable
from dataclasses import dataclass

from . import checks


@dataclass(frozen=True)
class Reading:
    """A multimeter value the user types in."""

    key: str
    label: str
    low: float
    high: float
    hint: str


@dataclass(frozen=True)
class Phase:
    """One stretch of samples to measure. The marker goes into the session at its start."""

    prompt: str
    seconds: float
    marker: str = ""


@dataclass(frozen=True)
class Step:
    key: str
    title: str
    text: str
    confirm: tuple[str, ...] = ()
    readings: tuple[Reading, ...] = ()
    usb_check: bool = False
    stream_check: bool = False
    settings: dict | None = None
    phases: tuple[Phase, ...] = ()
    check: Callable | None = None  # one array per phase, then the rate
    focus: bool = False  # full-screen circle with a countdown before each phase
    electrodes: bool = False  # locked until all electrical steps passed


QUIET = {"gain": 24, "rate": 250}

STEPS = (
    Step(
        "unpowered", "Before power",
        "<p>Do this with <b>nothing connected</b>: no USB cable, no debugger, no electrodes.</p>"
        "<ul><li>Look at every solder joint with a magnifier, above all U1, U3 and the USB connector.</li>"
        "<li>Set the multimeter to resistance. TP4 is GND on the isolated side.</li></ul>",
        confirm=(
            "No solder bridges or missing parts",
            "TP1 (+3V3), TP2 (+2V5), TP3 (−2V5), TP8 (+5V) and TP9 (−5V) are not shorted to TP4 (GND)",
            "No connection between the USB connector's metal shell and TP4 (GND): this is the safety isolation",
        ),
    ),
    Step(
        "supplies", "Supply voltages",
        "<p>Connect the USB cable. Put the black probe on <b>TP4 (GND)</b> and measure each test point. "
        "Hold the reset button SW1 while you measure +5V.</p>"
        "<p>Best order: solder the 0 Ω link R41 only after +5V is correct, and U3 only after this whole step passes. "
        "Unplug at once if something gets hot or smells.</p>",
        readings=(
            Reading("5v", "TP8: +5V", 4.75, 5.25, "Too high: fit R43 (120 Ω), because U2 allows at most 5.25 V. Too low: check U7, C53, C73 and the USB cable."),
            Reading("3v3", "TP1: +3V3", 3.2, 3.4, "Check U5, C28 and C29, and look for a short at U1."),
            Reading("-5v", "TP9: −5V", -5.3, -4.4, "Check U2, C13 (between pins 3 and 5), L1, R41 and L2."),
            Reading("2v5", "TP2: +2V5", 2.4, 2.6, "Check U4, C24 and L3."),
            Reading("-2v5", "TP3: −2V5", -2.6, -2.4, "Check that D3 is the right way round, then U6, C25 and L4. If it is unstable, remove C16."),
        ),
    ),
    Step(
        "firmware", "Load the firmware",
        "<p>Build the project in STM32CubeIDE, then load it in one of two ways:</p>"
        "<ul><li><b>ST-Link:</b> connect it to J3 and press Run in CubeIDE. J3 is on the patient side, "
        "so never have electrodes on a person while it is connected.</li>"
        "<li><b>USB only:</b> bridge JP1, plug in the USB cable, run "
        "<code>firmware/tools/flash_usb.sh firmware.bin</code>, then remove the bridge and replug.</li></ul>"
        "<p>The app looks for the board all the time and shows below what it finds.</p>"
        "<p>Use the firmware for your board: folder <code>EEG-V1</code> for rev A, <code>EEG-</code> for rev B.</p>",
        usb_check=True,
    ),
    Step(
        "stream", "Connect",
        "<p>The app connects by itself when you plug in the board. If it does not, choose the board at the top right and press "
        "<b>Connect</b>. The ADS1299 needs about 4 seconds after power-up.</p>"
        "<ul><li><b>D1 blinks:</b> samples are arriving.</li>"
        "<li><b>D2 is on:</b> the ADS1299 does not answer or a setting failed.</li></ul>"
        "<p>Once, with an oscilloscope: check that VCAP1 (the U3 side of C43, against TP3) passes 1.1 V "
        "within 3 seconds after power-up.</p>",
        stream_check=True,
    ),
    Step(
        "noise", "Noise of the amplifier",
        "<p>Take everything off J4. The ADS1299 connects its inputs together inside the chip, "
        "so this measures only the chip, its reference and its supplies.</p>"
        "<p>Keep the board still and away from chargers.</p>",
        settings={"input": "short", **QUIET},
        phases=(Phase("Measuring noise…", 10, "noise check"),),
        check=checks.noise,
    ),
    Step(
        "test", "Test signal",
        "<p>The ADS1299 now measures its own square wave. This checks gain, reference and timing.</p>",
        settings={"input": "test", **QUIET},
        phases=(Phase("Measuring the test signal…", 8, "test signal"),),
        check=checks.test_signal,
    ),
    Step(
        "inputs", "Input circuits",
        "<p>This checks the parts between the connector and the chip.</p>"
        "<ul><li>With wires on <b>J4</b>, join all channel pins (1, 3, 5, 7; also 9, 11, 13, 15 on an 8-channel board), "
        "<b>REF</b> (pin 17) and one <b>GND</b> (any even pin).</li><li>Leave BIAS (pin 19) open.</li></ul>",
        settings={"input": "electrode", **QUIET},
        phases=(Phase("Measuring the inputs…", 10, "inputs jumpered"),),
        check=checks.input_path,
    ),
    Step(
        "contact", "Electrodes",
        "<ul><li>Remove the wires from J4.</li>"
        "<li>Put <b>REF</b> (pin 17) on one earlobe and <b>BIAS</b> (pin 19) on the other or on the forehead.</li>"
        "<li>Put channel 1 at the back of the head (O1 or O2) if you can: the next step needs it. Then place the others.</li>"
        "<li>Connect the pins of unused channels to REF (pin 17).</li>"
        "<li>Sit still, jaw relaxed, away from mains cables.</li></ul>",
        confirm=(
            "Nothing is connected to J2, J3 or J5 (debugger, UART, other boards): they bypass the isolation",
            "The board has no other connection than the USB cable and the electrodes",
        ),
        settings={"input": "electrode", **QUIET},
        phases=(Phase("Checking contact, keep still…", 8, "contact check"),),
        check=checks.contact,
        electrodes=True,
    ),
    Step(
        "alpha", "Is it really EEG?",
        "<p>Brain waves around 10 Hz (alpha) grow when you close your eyes. Press Measure and follow the prompts: "
        "15 seconds with open eyes, then 15 seconds with closed eyes. A circle fills the screen and counts down before "
        "each part. <b>A sound tells you when to open your eyes</b>, so check that the speakers are on: "
        "you hear the same sound when you press Measure.</p>",
        confirm=("Nothing is connected to J2, J3 or J5",),
        settings={"input": "electrode", **QUIET},
        phases=(
            Phase("Keep your eyes OPEN and look at the circle", 15, "eyes open"),
            Phase("CLOSE your eyes until you hear the sound", 15, "eyes closed"),
        ),
        check=checks.alpha,
        focus=True,
        electrodes=True,
    ),
    Step(
        "record", "First recording",
        "<ul><li>Open <b>Record</b> on the left, enter a name and write the electrode positions into the notes.</li>"
        "<li>Press <b>Start recording</b>. Blink a few times and press F8 at each blink.</li>"
        "<li>After about a minute press <b>Stop recording</b>, then come back here.</li></ul>",
        confirm=("The Record page says the file was saved, with 0 lost samples",),
        electrodes=True,
    ),
)
