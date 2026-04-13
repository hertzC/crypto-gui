"""Mixins for MultiWindowGUI responsibilities."""

from gui_app.mixins.message_handlers import MessageHandlerMixin
from gui_app.mixins.state_persistence import StatePersistenceMixin
from gui_app.mixins.window_manager import WindowManagerMixin

__all__ = [
    "MessageHandlerMixin",
    "WindowManagerMixin",
    "StatePersistenceMixin",
]
