"""EEG Studio: guided bring-up, live view and recording for the EEG board."""

import pathlib
import sys

# the frame format is shared with receiver.py
sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / "acquisition"))
