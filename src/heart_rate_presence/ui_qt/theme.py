"""Compact Fluent-inspired Qt palettes and styles."""

from __future__ import annotations

from enum import StrEnum

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


class ThemeMode(StrEnum):
    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"
    HIGH_CONTRAST = "high_contrast"


def _is_system_dark(app: QApplication) -> bool:
    return app.styleHints().colorScheme().name.lower() == "dark"


def apply_theme(app: QApplication, mode: ThemeMode) -> None:
    """Apply one semantic palette without changing widget geometry."""

    resolved = ThemeMode.DARK if mode is ThemeMode.SYSTEM and _is_system_dark(app) else mode
    if resolved is ThemeMode.SYSTEM:
        resolved = ThemeMode.LIGHT

    palette = QPalette()
    if resolved is ThemeMode.DARK:
        colors = {
            "window": "#202020",
            "surface": "#2b2b2b",
            "text": "#f2f2f2",
            "muted": "#b5b5b5",
            "border": "#454545",
            "accent": "#78a9ff",
            "button_text": "#081a33",
        }
    elif resolved is ThemeMode.HIGH_CONTRAST:
        colors = {
            "window": "#000000",
            "surface": "#000000",
            "text": "#ffffff",
            "muted": "#ffffff",
            "border": "#ffffff",
            "accent": "#ffff00",
            "button_text": "#000000",
        }
    else:
        colors = {
            "window": "#f3f3f3",
            "surface": "#fbfbfb",
            "text": "#1b1b1b",
            "muted": "#5d5d5d",
            "border": "#d6d6d6",
            "accent": "#4f6fa8",
            "button_text": "#ffffff",
        }

    palette.setColor(QPalette.ColorRole.Window, QColor(colors["window"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(colors["surface"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["text"]))
    app.setPalette(palette)
    app.setStyleSheet(
        f"""
        QWidget {{
            color: {colors["text"]};
            font-family: "Segoe UI";
            font-size: 14px;
        }}
        QMainWindow, QWidget#central, QWidget#mainPage, QWidget#settingsPage {{
            background: {colors["window"]};
        }}
        QFrame#hero {{
            background: transparent;
            border: none;
        }}
        QFrame#statusPanel {{
            background: {colors["surface"]};
            border: 1px solid {colors["border"]};
            border-radius: 8px;
        }}
        QLabel#subtitle, QLabel#muted, QLabel#statusMessage {{
            color: {colors["muted"]};
        }}
        QLabel#heartRate {{ font-size: 52px; font-weight: 600; }}
        QLabel#bpmUnit {{ font-size: 16px; color: {colors["muted"]}; }}
        QLabel#sectionTitle {{ font-size: 12px; font-weight: 600; }}
        QPushButton {{
            min-height: 34px;
            padding: 0 16px;
            border: 1px solid {colors["border"]};
            border-radius: 6px;
            background: {colors["surface"]};
        }}
        QPushButton:hover {{ border-color: {colors["accent"]}; }}
        QPushButton:focus {{ border: 2px solid {colors["accent"]}; }}
        QPushButton#primary {{
            background: {colors["accent"]};
            color: {colors["button_text"]};
            border-color: {colors["accent"]};
            font-weight: 600;
        }}
        QFrame#settingsNavigation {{
            background: transparent;
            border: none;
            border-right: 1px solid {colors["border"]};
        }}
        QPushButton#settingsNavButton {{
            min-height: 34px;
            padding: 0 10px;
            text-align: left;
            border-color: transparent;
            background: transparent;
        }}
        QPushButton#settingsNavButton:hover {{
            background: {colors["surface"]};
            border-color: transparent;
        }}
        QPushButton#settingsNavButton:checked {{
            background: {colors["surface"]};
            border-color: {colors["border"]};
            font-weight: 600;
        }}
        QPushButton#settingsBack {{
            min-width: 62px;
        }}
        QToolButton {{
            min-width: 34px;
            min-height: 34px;
            border: 1px solid {colors["border"]};
            border-radius: 6px;
            background: {colors["surface"]};
        }}
        QToolButton:hover {{ border-color: {colors["accent"]}; }}
        QFrame#separator {{ background: {colors["border"]}; }}
        """
    )
