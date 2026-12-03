from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from i18n import Translator


def _find_icon_path() -> Path | None:
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        base = Path(meipass) if meipass else Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent.parent

    for filename in ("icon.ico", "icon.png"):
        candidate = base / "assets" / filename
        if candidate.exists():
            return candidate
    return None


def create_app_icon() -> QIcon:
    icon_path = _find_icon_path()
    return QIcon(str(icon_path)) if icon_path is not None else QIcon()


class TrayManager(QSystemTrayIcon):
    open_requested = Signal()
    toggle_pause_requested = Signal()
    quit_requested = Signal()

    def __init__(self, translator: Translator, icon: QIcon, parent=None) -> None:
        super().__init__(icon, parent)
        self.translator = translator
        self._is_paused = False

        self.menu = QMenu()
        self.action_open = QAction()
        self.action_pause = QAction()
        self.action_quit = QAction()

        self.action_open.triggered.connect(self.open_requested.emit)
        self.action_pause.triggered.connect(self.toggle_pause_requested.emit)
        self.action_quit.triggered.connect(self.quit_requested.emit)

        self.menu.addAction(self.action_open)
        self.menu.addAction(self.action_pause)
        self.menu.addSeparator()
        self.menu.addAction(self.action_quit)

        self.setContextMenu(self.menu)
        self.activated.connect(self._on_activated)
        self.retranslate()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_requested.emit()

    def set_paused(self, paused: bool) -> None:
        self._is_paused = paused
        self.retranslate()

    def retranslate(self) -> None:
        self.setToolTip(self.translator.t("app_title"))
        self.action_open.setText(self.translator.t("tray_open"))
        self.action_pause.setText(
            self.translator.t("tray_resume" if self._is_paused else "tray_pause")
        )
        self.action_quit.setText(self.translator.t("tray_quit"))
