import argparse
import signal
import sys

from PySide6.QtWidgets import QApplication

from .session import Session
from .window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="eegstudio")
    parser.add_argument("--sim", action="store_true", help="start with the simulated board")
    args = parser.parse_args()
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("EEG Studio")
    app.setDesktopFileName("eeg-studio")
    session = Session()
    window = MainWindow(session)
    window.show()
    window.connect_at_start(args.sim)
    code = app.exec()
    session.disconnect_source()
    return code


if __name__ == "__main__":
    sys.exit(main())
