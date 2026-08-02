import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from heart_rate_presence.composition import create_heart_rate_runtime
from heart_rate_presence.config import AppConfig
from heart_rate_presence.localization import Translator
from heart_rate_presence.osc.runtime import OscCompatibilityRuntime
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.ble_standard import StandardBleHeartRateProvider
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.runtime import ServiceHeartRateRuntime
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui_qt.presenter import QtMainPresenter


class IdleBleTransport:
    def run(
        self,
        *,
        on_connected,
        on_payload,
        on_disconnected,
        stop_event,
    ):
        stop_event.wait(timeout=1)


class RecordingRuntime(ServiceHeartRateRuntime):
    def __init__(self, provider, service):
        super().__init__(provider, service)
        self.stop_arguments = []

    def stop(self, *, clear_presence=True):
        self.stop_arguments.append(clear_presence)


def test_default_runtime_uses_standard_ble_provider():
    runtime = create_heart_rate_runtime(
        AppConfig(),
        MockDiscordPresenceClient(),
        effective_mock_mode=True,
        translator=Translator("en"),
        ble_transport=IdleBleTransport(),
    )

    assert isinstance(runtime, ServiceHeartRateRuntime)
    assert isinstance(runtime.provider, StandardBleHeartRateProvider)


def test_manual_runtime_remains_available_for_legacy_and_debug_use():
    runtime = create_heart_rate_runtime(
        AppConfig(selected_provider="manual"),
        MockDiscordPresenceClient(),
        effective_mock_mode=True,
        translator=Translator("en"),
    )

    assert isinstance(runtime, ServiceHeartRateRuntime)
    assert isinstance(runtime.provider, ManualHeartRateProvider)


def test_osc_selection_creates_compatibility_runtime():
    runtime = create_heart_rate_runtime(
        AppConfig(
            selected_provider="osc-heart-rate2osc",
            osc_compatibility_enabled=True,
            osc_relay_enabled=False,
        ),
        MockDiscordPresenceClient(),
        effective_mock_mode=True,
        translator=Translator("en"),
    )

    assert isinstance(runtime, OscCompatibilityRuntime)
    assert runtime.provider.source_id == "osc-heart-rate2osc"
    assert runtime.relay is None


def test_osc_selection_requires_explicit_compatibility_enable():
    config = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=False,
    )

    try:
        create_heart_rate_runtime(
            config,
            MockDiscordPresenceClient(),
            effective_mock_mode=True,
            translator=Translator("en"),
        )
    except ValueError as exc:
        assert "not enabled" in str(exc)
    else:
        raise AssertionError("OSC runtime should require explicit enable")


def test_service_runtime_starts_and_stops_service():
    provider = ManualHeartRateProvider()
    output = MockDiscordPresenceClient()
    service = HeartRateService(provider, output, mock_mode=True)
    runtime = ServiceHeartRateRuntime(provider, service)

    assert runtime.start().ok
    assert output.connected

    runtime.stop(clear_presence=False)
    assert output.closed


def test_presenter_shutdown_uses_runtime_lifecycle_boundary():
    app = QApplication.instance() or QApplication([])
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = RecordingRuntime(provider, service)
    presenter = QtMainPresenter(
        app,
        runtime,
        language="en",
        mock_mode=True,
        clear_presence_on_exit=False,
    )

    presenter.shutdown()

    assert runtime.stop_arguments == [False]
