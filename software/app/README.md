# EEG Studio

Linux app for the EEG board: a guide from the first power-up to the first recording, a live view and recording.

```
software/app/run.sh            # start (the first start installs its Python packages into .venv)
software/app/run.sh --sim      # start with the simulated board, no hardware needed
software/app/run.sh --install  # add EEG Studio to the application menu
```

- **Serial port:** if the app says Linux does not let you open the port, run `sudo usermod -aG dialout $USER` once, then log out and in.
- **Board:** it connects by itself when you plug it in.
- **Users:** choose at the top, add on the Settings page. Each user has their own recordings folder, pattern settings, electrode results and text size (stored in `~/.local/share/eeg-studio`). The checks of the board are shared.
- **Esc** cancels a measurement in the guide. In Patterns it makes a break, and a second Esc stops.
- **Recordings** go to `~/EEG-recordings/USER`: `NAME.csv` (unfiltered µV, one row per sample, markers in the last column) and `NAME.json` (notes, settings, markers, lost samples).
- **Patterns** shows cues such as "left hand" or "rest" in random order. Each trial has the markers `ready`, `cue: NAME` and `end`. `cancelled` means the trial was interrupted: ignore it, it is repeated later. The JSON file also holds the cue list and timing.
- **Safety:** this is not a medical device. With electrodes on a person, connect nothing to J2, J3 or J5: they bypass the isolation.

## Adding a page

Every file in `eegstudio/pages/` with a `Page` subclass appears in the menu. Example `eegstudio/pages/power.py`:

```python
from PySide6.QtWidgets import QLabel, QVBoxLayout

from .. import dsp
from ..page import Page


class PowerPage(Page):
    title = "Alpha power"
    order = 40

    def __init__(self, session):
        super().__init__(session)
        self.label = QLabel("-")
        QVBoxLayout(self).addWidget(self.label)

    def on_block(self, block):  # about 30 times per second
        data = self.session.last_seconds(2)
        if len(data) >= 2 * block.settings.rate:
            self.label.setText(str(dsp.band_rms(data, block.settings.rate, 8, 12).round(1)))
```

`self.session` also has `set_settings()`, `mark(text)` (goes into a running recording), `settings`, `connected` and `users.get()/users.set()` for settings of the current user. A page with an error shows the error; the rest of the app keeps working.

## Tests

`cd software/app && .venv/bin/python -m unittest discover -t . -s tests`
