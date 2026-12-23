"""Base class for pages. To add a function, put a file with a Page subclass into pages/:

    from ..page import Page

    class CursorPage(Page):
        title = "Cursor"
        order = 50                      # position in the menu

        def __init__(self, session):
            super().__init__(session)   # then build the widgets

        def on_block(self, block):      # every new block of samples, shown or not
            block.uv                    # microvolts, shape (samples, channels), unfiltered

self.session gives the rest: last_seconds(), set_settings(), mark(), settings, connected.
"""

import importlib
import pkgutil
import traceback

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class Page(QWidget):
    title = ""
    order = 100

    def __init__(self, session) -> None:
        super().__init__()
        self.session = session
        session.block.connect(self.on_block)

    def on_block(self, block) -> None:
        pass

    def set_text_size(self, factor: float) -> None:
        """For things the window's style does not reach, such as plots."""

    def may_close(self) -> str | None:
        """A reason why the app should ask before closing, e.g. a running recording."""
        return None

    def shutdown(self) -> None:
        pass


class BrokenPage(QWidget):
    """Shown instead of a page that failed to load, so the rest of the app still works."""

    order = 1000

    def __init__(self, name: str, details: str) -> None:
        super().__init__()
        self.title = f"⚠ {name}"
        label = QLabel(f"The page file pages/{name}.py could not be loaded:\n\n{details}")
        label.setWordWrap(True)
        QVBoxLayout(self).addWidget(label)

    def set_text_size(self, factor: float) -> None:
        pass

    def may_close(self) -> str | None:
        return None

    def shutdown(self) -> None:
        pass


def load_pages(session) -> list[QWidget]:
    from . import pages

    found = []
    for info in pkgutil.iter_modules(pages.__path__):
        try:
            module = importlib.import_module(f"{pages.__name__}.{info.name}")
            classes = [
                c for c in vars(module).values()
                if isinstance(c, type) and issubclass(c, Page) and c.__module__ == module.__name__
            ]
            found += [c(session) for c in classes]
        except Exception:
            found.append(BrokenPage(info.name, traceback.format_exc()))
    return sorted(found, key=lambda p: p.order)
