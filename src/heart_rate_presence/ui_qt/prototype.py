"""Launch the independent phase-one static PySide6 prototype."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from heart_rate_presence.ui_qt.main_window import MainWindow
from heart_rate_presence.ui_qt.theme import ThemeMode, apply_theme
from heart_rate_presence.ui_qt.tray import create_tray
from heart_rate_presence.ui_qt.view_state import MainWindowState, StatusTone


class PrototypeController:
    """Fake controller used only to exercise view states and commands."""

    def __init__(self, app: QApplication) -> None:
        self.app = app
        self.window: MainWindow | None = None
        self.language = "zh-CN"
        self.running = True
        self.themes = (
            ThemeMode.SYSTEM,
            ThemeMode.LIGHT,
            ThemeMode.DARK,
            ThemeMode.HIGH_CONTRAST,
        )
        self.theme_index = 0

    def bind(self, window: MainWindow) -> None:
        self.window = window
        self._render()

    def start_output(self) -> None:
        self.running = True
        self._render()

    def stop_output(self) -> None:
        self.running = False
        self._render()

    def open_settings(self) -> None:
        if self.window is not None:
            QMessageBox.information(
                self.window,
                "Settings / 设置",
                "Settings are planned for phase three.\n设置将在第三阶段实现。",
            )

    def select_settings_category(self, category: str) -> None:
        del category

    def update_setting(self, field: str, value: object) -> None:
        del field, value

    def apply_settings(self) -> None:
        return

    def cancel_settings(self) -> None:
        return

    def back_from_settings(self) -> None:
        return

    def restore_settings_defaults(self) -> None:
        return

    def start_ble_scan(self) -> None:
        return

    def cancel_ble_scan(self) -> None:
        return

    def confirm_developer_client_id(self) -> None:
        return

    def restore_official_client_id(self) -> None:
        return

    def open_manual_input(self) -> None:
        self.open_settings()

    def update_manual_input(self, raw_value: object) -> None:
        del raw_value

    def close_manual_input(self) -> None:
        return

    def set_language(self, language: str) -> None:
        self.language = language
        self._render()

    def cycle_theme(self) -> None:
        self.theme_index = (self.theme_index + 1) % len(self.themes)
        apply_theme(self.app, self.themes[self.theme_index])

    def suppress_tray_close_notice(self) -> None:
        return

    def _render(self) -> None:
        if self.window is None:
            return
        zh = self.language == "zh-CN"
        self.window.render(
            MainWindowState(
                bpm=80,
                discord_status=("已连接" if zh else "Connected")
                if self.running
                else ("已暂停" if zh else "Paused"),
                discord_tone=StatusTone.SUCCESS if self.running else StatusTone.NEUTRAL,
                source_status="接收中" if zh else "Receiving",
                source_tone=StatusTone.SUCCESS,
                source_name="Manual / 手动输入",
                is_running=self.running,
                status_message=(
                    "正在将手动输入的心率发送到 Discord。"
                    if self.running and zh
                    else "Sending manually entered heart rate to Discord."
                    if self.running
                    else "Discord output is paused."
                    if not zh
                    else "已暂停向 Discord 输出。"
                ),
            )
        )


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", help="Save a prototype screenshot and exit")
    parser.add_argument(
        "--theme",
        choices=[mode.value for mode in ThemeMode],
        default=ThemeMode.SYSTEM.value,
    )
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Heart Rate Discord Presence")
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app, ThemeMode(args.theme))
    controller = PrototypeController(app)
    window = MainWindow(controller)
    controller.bind(window)
    tray = create_tray(app, window)
    window.show()
    if args.screenshot:

        def save_and_quit() -> None:
            window.grab().save(args.screenshot)
            app.quit()

        QTimer.singleShot(250, save_and_quit)
    exit_code = app.exec()
    tray.hide()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
