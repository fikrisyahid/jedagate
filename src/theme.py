from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def _is_system_dark_mode(app: QApplication | None = None) -> bool:
    instance = app or QApplication.instance()
    if instance is None:
        return False
    return instance.styleHints().colorScheme() == Qt.ColorScheme.Dark


def resolve_theme(theme_setting: str, app: QApplication | None = None) -> str:
    if theme_setting == "dark":
        return "dark"
    if theme_setting == "light":
        return "light"
    return "dark" if _is_system_dark_mode(app) else "light"


def apply_theme(app: QApplication, theme_setting: str) -> None:
    effective = resolve_theme(theme_setting, app)
    app.setStyle("Fusion")

    palette = QPalette()
    if effective == "dark":
        palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(235, 235, 235))
        palette.setColor(QPalette.ColorRole.Base, QColor(22, 22, 22))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(38, 38, 38))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(45, 45, 45))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(235, 235, 235))
        palette.setColor(QPalette.ColorRole.Text, QColor(235, 235, 235))
        palette.setColor(QPalette.ColorRole.Button, QColor(45, 45, 45))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(235, 235, 235))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(56, 132, 244))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        palette.setColor(
            QPalette.ColorGroup.Disabled,
            QPalette.ColorRole.ButtonText,
            QColor(120, 120, 120),
        )
        palette.setColor(
            QPalette.ColorGroup.Disabled,
            QPalette.ColorRole.Text,
            QColor(120, 120, 120),
        )
    else:
        palette.setColor(QPalette.ColorRole.Window, QColor(246, 246, 246))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(25, 25, 25))
        palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(240, 240, 240))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(25, 25, 25))
        palette.setColor(QPalette.ColorRole.Text, QColor(25, 25, 25))
        palette.setColor(QPalette.ColorRole.Button, QColor(232, 232, 232))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(25, 25, 25))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(37, 99, 235))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        palette.setColor(
            QPalette.ColorGroup.Disabled,
            QPalette.ColorRole.ButtonText,
            QColor(150, 150, 150),
        )

    app.setPalette(palette)
