# EEG Studio: Linux app (approved 2026-12-23)

**Why:** one application instead of terminal commands. It tells the user what to do at each step, and new functions (pattern recording, cursor steering) can be added later.

**First version:** guide (bring-up to first recording, measured checks with pass/fail and what to check), live view (channels, spectrum, 50 Hz filter, settings), CSV recording with markers and notes, simulated board.

**Added after the first version:** pattern recording (`pages/patterns.py`): cues in random order, saved as markers in a normal recording.

**Not yet:** cursor steering, lead-off detection, flashing from the app. It is not a medical device.

**Approaches:** Python + PySide6 + pyqtgraph (chosen: reuses the receiver code, fast plots, can move the cursor later); browser app (nicer look, harder live plots and cursor); C++ Qt (faster, slower to extend).

**Structure** (`software/app/eegstudio`):
- `sources.py`: serial board and simulated board, each a thread that delivers frames.
- `session.py`: the one object pages use: connection, settings, sample blocks, history, markers.
- `dsp.py`, `checks.py`: calculations and pass/fail rules, no GUI.
- `guide_steps.py`: the guide's content. `recorder.py`: CSV and notes files.
- `pages/*.py`: one file per page, found automatically. This is the extension point.

**Rules:** recordings hold unfiltered data; a recording ends if settings change or the board restarts; electrode steps stay locked until the electrical steps pass and need a safety confirmation.
