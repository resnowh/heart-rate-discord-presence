import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from heart_rate_presence.ui_qt.manual_dialog import ManualInputDialog


class FakeController:
    def __init__(self):
        self.updated = []
        self.closed = 0

    def start_output(self):
        pass

    def stop_output(self):
        pass

    def open_settings(self):
        pass

    def select_settings_category(self, category):
        pass

    def update_setting(self, field, value):
        pass

    def apply_settings(self):
        pass

    def cancel_settings(self):
        pass

    def back_from_settings(self):
        pass

    def restore_settings_defaults(self):
        pass

    def start_ble_scan(self):
        pass

    def cancel_ble_scan(self):
        pass

    def confirm_developer_client_id(self):
        pass

    def restore_official_client_id(self):
        pass

    def open_manual_input(self):
        pass

    def update_manual_input(self, raw_value):
        self.updated.append(raw_value)

    def close_manual_input(self):
        self.closed += 1

    def set_language(self, language):
        pass

    def cycle_theme(self):
        pass


def test_manual_dialog_syncs_slider_text_and_explicit_submit():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    dialog = ManualInputDialog(controller, language="en")

    assert dialog.slider.value() == 80
    assert dialog.value_input.text() == "80"

    dialog.slider.setValue(0)
    assert dialog.value_input.text() == "0"
    dialog.value_input.setText("300")
    assert dialog.slider.value() == 300

    dialog.update_button.click()
    assert controller.updated == ["300"]

    dialog.close()
    app.processEvents()
    assert controller.closed == 1
