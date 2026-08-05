"""Localized system-tray lifecycle for the PySide6 application."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QAction, QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStyle,
    QSystemTrayIcon,
)

from heart_rate_presence.config import AppConfig

TEXT = {
    "zh-CN": {
        "show": "显示主窗口",
        "exit": "退出",
        "title": "最小化到系统托盘",
        "message": "程序仍在运行，并会继续监测心率和更新 Discord。",
        "suppress": "下次不再提示",
        "minimize": "最小化到托盘",
    },
    "en": {
        "show": "Show window",
        "exit": "Exit",
        "title": "Minimize to system tray",
        "message": (
            "The app is still running and continues monitoring and updating "
            "Discord in the system tray."
        ),
        "suppress": "Do not show again",
        "minimize": "Minimize to tray",
    },
    "ja": {
        "show": "メイン画面を表示",
        "exit": "終了",
        "title": "システムトレイへ最小化",
        "message": (
            "アプリは引き続き動作し、心拍数の監視と Discord の更新を継続します。"
        ),
        "suppress": "次回から表示しない",
        "minimize": "トレイへ最小化",
    },
}


class TrayController:
    """Own tray presentation and translate window-close intent."""

    def __init__(
        self,
        app: QApplication,
        window: QMainWindow,
        *,
        config: Callable[[], AppConfig],
        suppress_notice: Callable[[], None],
        language: str,
    ) -> None:
        self._app = app
        self._window = window
        self._config = config
        self._suppress_notice = suppress_notice
        self._language = language if language in TEXT else "en"

        icon = app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)
        self.icon = QSystemTrayIcon(QIcon(icon), app)
        self.menu = QMenu()
        self.show_action = QAction(self.icon)
        self.show_action.triggered.connect(self.show_window)
        self.exit_action = QAction(self.icon)
        self.exit_action.triggered.connect(self.exit_application)
        self.menu.addAction(self.show_action)
        self.menu.addSeparator()
        self.menu.addAction(self.exit_action)
        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self._on_activated)
        self.icon.setToolTip("Heart Rate Discord Presence")
        self.retranslate(self._language)

    def show(self) -> None:
        self.icon.show()

    def hide(self) -> None:
        self.icon.hide()

    def retranslate(self, language: str) -> None:
        self._language = language if language in TEXT else "en"
        strings = TEXT[self._language]
        self.show_action.setText(strings["show"])
        self.exit_action.setText(strings["exit"])

    def handle_close(self, event: QCloseEvent) -> None:
        """Minimize or exit according to the persisted close preference."""

        config = self._config()
        if not config.close_to_tray:
            event.accept()
            self._app.quit()
            return

        action = "minimize"
        suppress = False
        if config.show_tray_close_notice:
            action, suppress = self.confirm_close_to_tray()
        if suppress:
            self._suppress_notice()
        if action == "exit":
            event.accept()
            self._app.quit()
            return

        event.ignore()
        self._window.hide()

    def confirm_close_to_tray(self) -> tuple[str, bool]:
        """Show the one-time explanation and return action plus suppression."""

        strings = TEXT[self._language]
        dialog = QMessageBox(self._window)
        dialog.setWindowTitle(strings["title"])
        dialog.setText(strings["message"])
        dialog.setIcon(QMessageBox.Icon.Information)
        exit_button = dialog.addButton(
            strings["exit"],
            QMessageBox.ButtonRole.DestructiveRole,
        )
        minimize_button = dialog.addButton(
            strings["minimize"],
            QMessageBox.ButtonRole.AcceptRole,
        )
        dialog.setDefaultButton(minimize_button)
        suppress_checkbox = QCheckBox(strings["suppress"], dialog)
        dialog.setCheckBox(suppress_checkbox)
        dialog.exec()
        action = "exit" if dialog.clickedButton() is exit_button else "minimize"
        return action, suppress_checkbox.isChecked()

    def show_window(self) -> None:
        self._window.showNormal()
        self._window.raise_()
        self._window.activateWindow()

    def exit_application(self) -> None:
        self._app.quit()

    def _on_activated(
        self,
        reason: QSystemTrayIcon.ActivationReason,
    ) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window()


def create_tray(
    app: QApplication,
    window: QMainWindow,
    *,
    config: Callable[[], AppConfig] | None = None,
    suppress_notice: Callable[[], None] | None = None,
    language: str = "en",
) -> TrayController:
    """Create a tray controller with compatibility defaults for prototypes."""

    tray = TrayController(
        app,
        window,
        config=config or AppConfig,
        suppress_notice=suppress_notice or (lambda: None),
        language=language,
    )
    tray.show()
    return tray
