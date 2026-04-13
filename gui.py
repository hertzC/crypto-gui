"""Thin entrypoint preserving the python gui.py launch command."""

import sys

from gui_app.main_window import MultiWindowGUI
from gui_app.bootstrap import run

__all__ = ["MultiWindowGUI", "run"]


if __name__ == "__main__":
    raise SystemExit(run(sys.argv))
