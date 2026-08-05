import os
import time
from threading import Event

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from heart_rate_presence.config import AppConfig
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.ble_devices import (
    BleDeviceOption,
    BleDeviceScanResult,
)
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.runtime import ServiceHeartRateRuntime
from heart_rate_presence.runtime_settings import RuntimeSettingsResult
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui_qt.main_window import MainWindow
from heart_rate_presence.ui_qt.presenter import QtMainPresenter
from heart_rate_presence.ui_qt.settings_state import (
    SettingsCategory,
    SettingsNotice,
    SettingsState,
)


class FakeController:
    def __init__(self):
        self.settings_opened = 0
        self.categories = []
        self.applied = 0
        self.cancelled = 0
        self.backed = 0
        self.restored = 0
        self.languages = []
        self.setting_updates = []
        self.scan_started = 0
        self.scan_cancelled = 0
        self.developer_confirmed = 0
        self.official_restored = 0

    def start_output(self):
        pass

    def stop_output(self):
        pass

    def open_settings(self):
        self.settings_opened += 1

    def select_settings_category(self, category):
        self.categories.append(category)

    def update_setting(self, field, value):
        self.setting_updates.append((field, value))

    def apply_settings(self):
        self.applied += 1

    def cancel_settings(self):
        self.cancelled += 1

    def back_from_settings(self):
        self.backed += 1

    def restore_settings_defaults(self):
        self.restored += 1

    def start_ble_scan(self):
        self.scan_started += 1

    def cancel_ble_scan(self):
        self.scan_cancelled += 1

    def confirm_developer_client_id(self):
        self.developer_confirmed += 1

    def restore_official_client_id(self):
        self.official_restored += 1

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

    def suppress_tray_close_notice(self):
        pass


class FakeWindow:
    def __init__(self):
        self.shown_settings = []
        self.rendered_settings = []
        self.main_page_shown = 0
        self.languages = []
        self.main_states = []

    def show_settings(self, state):
        self.shown_settings.append(state)

    def render_settings(self, state):
        self.rendered_settings.append(state)

    def show_main_page(self):
        self.main_page_shown += 1

    def set_language(self, language):
        self.languages.append(language)

    def render(self, state):
        self.main_states.append(state)


class FakeSettingsManager:
    def __init__(
        self,
        config,
        runtime,
        *,
        effective_mock_mode,
        ok=True,
        message="Settings applied",
    ):
        self.config = config
        self.runtime = runtime
        self.effective_mock_mode = effective_mock_mode
        self.ok = ok
        self.message = message
        self.candidates = []
        self.applied = Event()

    def apply(self, candidate):
        self.candidates.append(candidate)
        result_config = candidate if self.ok else self.config
        if self.ok:
            self.config = candidate
        self.applied.set()
        return RuntimeSettingsResult(
            self.ok,
            self.message,
            result_config,
            self.runtime,
            self.effective_mock_mode,
        )


class FakeBleScanner:
    def __init__(self, result):
        self.result = result
        self.started = Event()
        self.stop_event = None
        self.timeouts = []

    def scan(self, stop_event, *, timeout_seconds):
        self.stop_event = stop_event
        self.timeouts.append(timeout_seconds)
        self.started.set()
        if self.result is None:
            stop_event.wait(timeout=1)
            return BleDeviceScanResult((), cancelled=stop_event.is_set())
        return self.result


def test_settings_state_defaults_to_data_source():
    state = SettingsState()

    assert state.selected_category is SettingsCategory.DATA_SOURCE
    assert state.dirty is False
    assert state.developer_mode is False
    assert state.notice is SettingsNotice.NONE


def test_main_window_replaces_main_page_with_settings_and_returns():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    window = MainWindow(controller, language="en")

    window.settings_button.click()
    assert controller.settings_opened == 1

    window.show_settings(SettingsState())
    assert window.page_stack.currentWidget() is window.settings_page

    window.show_main_page()
    assert window.page_stack.currentWidget() is window.main_page
    window.close()
    app.processEvents()


def test_settings_page_forwards_navigation_and_footer_actions():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    window = MainWindow(controller, language="en")
    window.show_settings(SettingsState())
    page = window.settings_page

    page.category_buttons[SettingsCategory.OSC].click()
    page.restore_button.click()
    page.apply_button.click()
    page.cancel_button.click()
    page.back_button.click()
    page.ble_scan_button.click()
    page.render(SettingsState(ble_scan_running=True))
    page.ble_scan_button.click()
    page.render(SettingsState(developer_mode=True))
    page.confirm_client_id_button.click()
    page.restore_official_id_button.click()

    assert controller.categories == ["osc"]
    assert controller.restored == 1
    assert controller.applied == 1
    assert controller.cancelled == 1
    assert controller.backed == 1
    assert controller.scan_started == 1
    assert controller.scan_cancelled == 1
    assert controller.developer_confirmed == 1
    assert controller.official_restored == 1
    window.close()
    app.processEvents()


def test_settings_page_forwards_form_drafts_without_emitting_during_render():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    window = MainWindow(controller, language="en")
    page = window.settings_page

    page.render(
        SettingsState(
            selected_provider="osc-heart-rate2osc",
            mock_mode=False,
            language="ja",
            discord_output_language="zh-CN",
            theme="dark",
            close_to_tray=False,
            show_tray_close_notice=False,
            osc_listen_port=19011,
            osc_relay_enabled=False,
            osc_relay_port=19000,
            ble_devices=(
                BleDeviceOption("a" * 64, "Xiaomi Smart Band 10"),
            ),
        )
    )
    assert controller.setting_updates == []

    page.source_combo.setCurrentIndex(page.source_combo.findData("ble-standard"))
    page.mock_checkbox.setChecked(True)
    page.ui_language_combo.setCurrentIndex(
        page.ui_language_combo.findData("zh-CN")
    )
    page.osc_listen_port.setValue(29011)
    page.osc_relay_checkbox.setChecked(True)
    page.osc_relay_port.setValue(29000)
    page.ble_device_combo.setCurrentIndex(1)
    page.close_to_tray_checkbox.setChecked(True)
    page.show_tray_notice_checkbox.setChecked(True)

    assert controller.setting_updates == [
        ("selected_provider", "ble-standard"),
        ("mock_mode", True),
        ("language", "zh-CN"),
        ("osc_listen_port", 29011),
        ("osc_relay_enabled", True),
        ("osc_relay_port", 29000),
        ("ble_device_id", "a" * 64),
        ("close_to_tray", True),
        ("show_tray_close_notice", True),
    ]
    window.close()
    app.processEvents()


def test_settings_page_hides_developer_category_and_retranslates():
    app = QApplication.instance() or QApplication([])
    controller = FakeController()
    window = MainWindow(controller, language="zh-CN")
    window.show_settings(SettingsState())

    developer = window.settings_page.category_buttons[SettingsCategory.DEVELOPER]
    assert developer.isHidden()
    assert window.settings_page.title_label.text() == "设置"

    window._language_actions["ja"].trigger()
    app.processEvents()

    assert window.settings_page.title_label.text() == "設定"
    assert window.settings_page.apply_button.text() == "適用"
    window.close()


def test_presenter_controls_settings_navigation_without_configuration_io():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.open_settings()
    presenter.select_settings_category("osc")
    presenter.restore_settings_defaults()
    presenter.apply_settings()
    presenter.cancel_settings()

    assert window.shown_settings[-1].selected_category is SettingsCategory.DATA_SOURCE
    assert window.rendered_settings[0].selected_category is SettingsCategory.OSC
    assert window.rendered_settings[-1].notice is SettingsNotice.NO_CHANGES
    assert window.main_page_shown == 1
    presenter.shutdown()


def test_presenter_stages_preview_and_cancel_restores_base(monkeypatch):
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    applied_themes = []
    monkeypatch.setattr(
        "heart_rate_presence.ui_qt.presenter.apply_theme",
        lambda _app, theme: applied_themes.append(theme),
    )
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        config=AppConfig(language="en", theme="light"),
    )
    window = FakeWindow()
    presenter._window = window

    presenter.open_settings()
    presenter.update_setting("language", "ja")
    presenter.update_setting("theme", "dark")
    presenter.apply_settings()

    assert window.rendered_settings[-1].dirty is True
    assert window.rendered_settings[-1].notice is SettingsNotice.APPLY_PENDING
    assert window.languages[-1] == "ja"
    assert applied_themes[-1].value == "dark"

    presenter.back_from_settings()
    assert window.main_page_shown == 0
    assert window.rendered_settings[-1].notice is SettingsNotice.UNSAVED_CHANGES

    presenter.cancel_settings()
    assert window.main_page_shown == 1
    assert window.languages[-1] == "en"
    assert applied_themes[-1].value == "light"
    presenter.shutdown()


def test_presenter_persists_tray_notice_suppression_without_runtime_switch():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    base = AppConfig(
        mock_mode=True,
        selected_provider="manual",
        show_tray_close_notice=True,
    )
    manager = FakeSettingsManager(
        base,
        runtime,
        effective_mock_mode=True,
    )
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        config=base,
        settings_manager=manager,
    )

    presenter.suppress_tray_close_notice()
    assert manager.applied.wait(timeout=1)
    for _ in range(20):
        app.processEvents()
        if presenter.current_config.show_tray_close_notice is False:
            break

    assert manager.candidates[-1].show_tray_close_notice is False
    assert presenter.current_config.show_tray_close_notice is False
    presenter.shutdown()


def test_presenter_applies_settings_asynchronously_and_commits_new_base():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    base = AppConfig(
        mock_mode=True,
        selected_provider="manual",
        language="en",
    )
    manager = FakeSettingsManager(
        base,
        runtime,
        effective_mock_mode=False,
    )
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        settings_manager=manager,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.update_setting("mock_mode", False)
    presenter.apply_settings()
    assert manager.applied.wait(timeout=1)
    for _ in range(10):
        app.processEvents()
        if (
            window.rendered_settings
            and window.rendered_settings[-1].notice
            is SettingsNotice.APPLY_SUCCEEDED
        ):
            break

    assert manager.candidates[-1].mock_mode is False
    assert window.rendered_settings[-1].notice is SettingsNotice.APPLY_SUCCEEDED
    assert window.rendered_settings[-1].dirty is False
    assert presenter._mock_mode is False
    presenter.shutdown()


def test_presenter_keeps_failed_candidate_editable():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    base = AppConfig(selected_provider="manual", language="en")
    manager = FakeSettingsManager(
        base,
        runtime,
        effective_mock_mode=True,
        ok=False,
        message="Discord unavailable",
    )
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        settings_manager=manager,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.update_setting("mock_mode", False)
    presenter.apply_settings()
    assert manager.applied.wait(timeout=1)
    for _ in range(10):
        app.processEvents()
        if (
            window.rendered_settings
            and window.rendered_settings[-1].notice
            is SettingsNotice.APPLY_FAILED
        ):
            break

    state = window.rendered_settings[-1]
    assert state.notice is SettingsNotice.APPLY_FAILED
    assert state.notice_detail == "Discord unavailable"
    assert state.dirty is True
    assert state.mock_mode is False
    presenter.shutdown()


def test_presenter_scan_adds_devices_without_changing_selection():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    option = BleDeviceOption("b" * 64, "Xiaomi Smart Band 10")
    scanner = FakeBleScanner(BleDeviceScanResult((option,)))
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        ble_scanner=scanner,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.start_ble_scan()
    assert scanner.started.wait(timeout=1)
    for _ in range(10):
        app.processEvents()
        if (
            window.rendered_settings
            and window.rendered_settings[-1].notice
            is SettingsNotice.BLE_SCAN_COMPLETE
        ):
            break

    state = window.rendered_settings[-1]
    assert scanner.timeouts == [8.0]
    assert state.notice is SettingsNotice.BLE_SCAN_COMPLETE
    assert state.ble_devices == (option,)
    assert state.ble_device_id == ""
    presenter.shutdown()


def test_presenter_can_cancel_active_ble_scan():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    scanner = FakeBleScanner(None)
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        ble_scanner=scanner,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.start_ble_scan()
    assert scanner.started.wait(timeout=1)
    presenter.cancel_ble_scan()
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        app.processEvents()
        if (
            window.rendered_settings
            and window.rendered_settings[-1].notice
            is SettingsNotice.BLE_SCAN_CANCELLED
        ):
            break
        time.sleep(0.01)

    assert scanner.stop_event.is_set()
    assert (
        window.rendered_settings[-1].notice
        is SettingsNotice.BLE_SCAN_CANCELLED
    )
    assert window.rendered_settings[-1].ble_scan_running is False
    presenter.shutdown()


def test_developer_client_id_validation_and_session_apply():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = ServiceHeartRateRuntime(provider, service)
    base = AppConfig(mock_mode=True, selected_provider="manual")
    manager = FakeSettingsManager(
        base,
        runtime,
        effective_mock_mode=True,
    )
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
        config=base,
        settings_manager=manager,
        developer_mode=True,
    )
    window = FakeWindow()
    presenter._window = window

    presenter.open_settings()
    presenter.select_settings_category("developer")
    presenter.update_setting("developer_client_id_input", "invalid")
    presenter.confirm_developer_client_id()
    assert window.rendered_settings[-1].notice is SettingsNotice.DEVELOPER_ID_INVALID

    developer_id = "123456789012345678"
    presenter.update_setting("developer_client_id_input", developer_id)
    presenter.confirm_developer_client_id()
    assert manager.applied.wait(timeout=1)
    for _ in range(20):
        app.processEvents()
        if presenter.current_config.discord_client_id == developer_id:
            break

    assert manager.candidates[-1].discord_client_id == developer_id
    assert presenter.current_config.discord_client_id == developer_id
    presenter.shutdown()
