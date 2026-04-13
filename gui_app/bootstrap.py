"""Application bootstrap for launching the GUI."""

import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from config.fonts import FONT_FAMILY, FONT_SIZE_TABLE_DEFAULT, HINTING
from config.theme import DARK_THEME
from gui_app.main_window import MultiWindowGUI


def run(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv
    mock_mode = "--mock" in args

    os.environ.setdefault("QT_QPA_PLATFORMTHEME", "")
    app = QApplication(args)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, False)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateMenu, False)
    app.setEffectEnabled(Qt.UIEffect.UI_AnimateTooltip, False)
    app.setEffectEnabled(Qt.UIEffect.UI_FadeTooltip, False)

    font = QFont(FONT_FAMILY, FONT_SIZE_TABLE_DEFAULT)
    font.setHintingPreference(HINTING)
    app.setFont(font)
    app.setStyleSheet(DARK_THEME)
    gui = MultiWindowGUI(mock_mode=mock_mode)

    if mock_mode:
        from mock_data_provider import MockDataProvider

        # Keep a strong reference so the provider/timer is not garbage-collected.
        gui._mock_data_provider = MockDataProvider(gui)
        print("Running in MOCK mode - no server connection")

    return app.exec()
