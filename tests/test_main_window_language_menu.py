import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from heart_rate_presence.ui_qt.main_window import MainWindow


class FakeController:
    def __init__(self):
        self.languages = []

    def start_output(self):
        pass

    def stop_output(self):
        pass

    def open_settings(self):
        pass

    def open_manual_input(self):
        pass

    def update_manual_input(self, raw_value):
        pass

    def close_manual_input(self):
        pass

    def set_language(self, language):
        self.languages.append(language)

    def cycle_theme(self):
        pass


def test_language_button_uses_globe_menu_and_direct_selection():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    window = MainWindow(controller, language="zh-CN")

    assert window.language_button.text() == "🌐"
    assert [action.text() for action in window.language_button.menu().actions()] == [
        "简体中文",
        "English",
        "日本語",
    ]
    assert window._language_actions["zh-CN"].isChecked()

    window._language_actions["ja"].trigger()
    app.processEvents()

    assert controller.languages == ["ja"]
    assert window._language_actions["ja"].isChecked()
    assert window.windowTitle() == "心拍数ステータス"
    window.close()
