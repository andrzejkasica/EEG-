"""People who use the app. Each has their own recordings folder and settings; board checks are shared."""

import json
import os
import pathlib
import re

from PySide6.QtCore import QObject, Signal

DATA = pathlib.Path(os.environ.get("XDG_DATA_HOME") or pathlib.Path.home() / ".local/share") / "eeg-studio"
FILE = DATA / "users.json"
FIRST_USER = "User 1"


def clean_name(text: str) -> str:
    """Also used as the folder name: letters, digits, spaces, '-' and '_', at most 40."""
    return " ".join(re.sub(r"[^\w -]+", " ", text).split())[:40].strip()


class Users(QObject):
    changed = Signal()  # another user, or the list of users

    def __init__(self) -> None:
        super().__init__()
        self._file = FILE
        try:
            data = json.loads(self._file.read_text(encoding="utf-8"))
            self._users = {str(name): dict(values) for name, values in data["users"].items()}
            self.current = data["current"] if data["current"] in self._users else next(iter(self._users))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
            self._users, self.current = {FIRST_USER: {}}, FIRST_USER

    @property
    def names(self) -> list[str]:
        return sorted(self._users, key=str.casefold)

    def get(self, key: str, default=None):
        """A setting of the current user."""
        return self._users[self.current].get(key, default)

    def set(self, key: str, value) -> None:
        self._users[self.current][key] = value
        self._save()

    def problem(self, name: str, old: str = "") -> str:
        """Why this name cannot be used, or an empty text."""
        if not clean_name(name):
            return "Enter a name with letters or digits."
        if clean_name(name).casefold() in {n.casefold() for n in self._users if n != old}:
            return "This user already exists."
        return ""

    def select(self, name: str) -> None:
        if name in self._users and name != self.current:
            self.current = name
            self._save()
            self.changed.emit()

    def add(self, name: str) -> None:
        name = clean_name(name)
        self._users[name] = {}
        self.current = name
        self._save()
        self.changed.emit()

    def rename(self, name: str, recordings: pathlib.Path) -> None:
        """Raises OSError if the recordings folder cannot be renamed; nothing is changed then."""
        old, name = self.current, clean_name(name)
        if name == old:
            return
        if (recordings / old).exists():
            if (recordings / name).exists() and old.casefold() != name.casefold():
                raise FileExistsError(f"the folder {recordings / name} already exists")
            (recordings / old).rename(recordings / name)
        self._users[name] = self._users.pop(old)
        self.current = name
        self._save()
        self.changed.emit()

    def remove(self) -> None:
        """Forgets the current user's settings. The recordings stay on the disk."""
        if len(self._users) > 1:
            del self._users[self.current]
            self.current = self.names[0]
            self._save()
            self.changed.emit()

    def _save(self) -> None:
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            new = self._file.with_suffix(".new")
            new.write_text(json.dumps({"current": self.current, "users": self._users}, indent=2, ensure_ascii=False), encoding="utf-8")
            new.replace(self._file)  # never leaves a half-written file
        except OSError as e:
            print(f"could not save {self._file}: {e}")
