import os
import tempfile

# before any import of the app: no window on screen, no writing to the user's own files
os.environ["QT_QPA_PLATFORM"] = "offscreen"
_home = tempfile.TemporaryDirectory()
os.environ["XDG_DATA_HOME"] = _home.name
import eegstudio  # noqa: E402, F401  (adds software/acquisition to the path)
