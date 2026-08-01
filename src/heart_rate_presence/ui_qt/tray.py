"""System-tray support for the Qt prototype."""

from __future__ import annotations

from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QStyle, QSystemTrayIcon


def create_tray(app: QApplication, window: QMainWindow) -> QSystemTrayIcon:
    """Create a tray icon whose lifecycle is owned by the application."""

    icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
    tray = QSystemTrayIcon(QIcon(icon), app)
    menu = tray.contextMenu()
    if menu is None:
        from PySide6.QtWidgets import QMenu

        menu = QMenu()
        tray.setContextMenu(menu)
    show_action = QAction("Show / 显示", tray)
    show_action.triggered.connect(window.showNormal)
    quit_action = QAction("Quit / 退出", tray)
    quit_action.triggered.connect(app.quit)
    menu.addAction(show_action)
    menu.addSeparator()
    menu.addAction(quit_action)
    tray.activated.connect(
        lambda reason: window.showNormal()
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick
        else None
    )
    tray.setToolTip("Heart Rate Discord Presence")
    tray.show()
    return tray

