from datetime import UTC, datetime

from heart_rate_presence.models import (
    ConnectionState,
    HeartRateReading,
    ProviderState,
)
from heart_rate_presence.ui_qt.presenter import (
    RuntimeSnapshot,
    compose_main_window_state,
)
from heart_rate_presence.ui_qt.view_state import StatusTone


def _reading(bpm: int = 80) -> HeartRateReading:
    return HeartRateReading(
        bpm=bpm,
        source_id="ble-standard",
        source_name="Xiaomi Smart Band 10",
        timestamp=datetime.now(UTC),
    )


def test_connected_device_reading_maps_to_running_state():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.CONNECTED,
            provider_state=ProviderState.CONNECTED,
            reading=_reading(80),
            output_paused=False,
        ),
        language="en",
        mock_mode=False,
    )

    assert state.bpm == 80
    assert state.is_running is True
    assert state.discord_tone is StatusTone.SUCCESS
    assert state.source_tone is StatusTone.SUCCESS
    assert state.source_name == "Xiaomi Smart Band 10"


def test_osc_provider_name_is_visible_before_first_reading():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.MOCK,
            provider_state=ProviderState.STARTING,
            reading=None,
            output_paused=False,
            provider_source_id="osc-heart-rate2osc",
        ),
        language="en",
        mock_mode=True,
    )

    assert state.source_name == "VRCUtil HeartRate2OSC"


def test_paused_output_keeps_latest_monitored_reading_visible():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.CONNECTED,
            provider_state=ProviderState.CONNECTED,
            reading=_reading(91),
            output_paused=True,
        ),
        language="zh-CN",
        mock_mode=False,
    )

    assert state.bpm == 91
    assert state.is_running is False
    assert "监测仍在继续" in state.status_message


def test_scanning_without_reading_has_warning_source_state():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.MOCK,
            provider_state=ProviderState.STARTING,
            reading=None,
            output_paused=False,
        ),
        language="ja",
        mock_mode=True,
    )

    assert state.bpm is None
    assert state.discord_status == "Mock モード"
    assert state.source_tone is StatusTone.WARNING
    assert state.is_running is True


def test_error_message_is_rendered_without_losing_provider_state():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.DISCONNECTED,
            provider_state=ProviderState.ERROR,
            reading=None,
            output_paused=False,
        ),
        language="en",
        mock_mode=False,
        error_message="Discord unavailable",
    )

    assert state.is_running is False
    assert state.source_status == "Device error"
    assert "Discord unavailable" in state.status_message


def test_device_disconnect_removes_current_bpm_but_keeps_discord_connected():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.CONNECTED,
            provider_state=ProviderState.DISCONNECTED,
            reading=None,
            output_paused=False,
            provider_message="Device disconnected",
        ),
        language="zh-CN",
        mock_mode=False,
    )

    assert state.bpm is None
    assert state.discord_status == "已连接"
    assert state.source_status == "已断开"
    assert state.is_running is True


def test_stale_reading_has_distinct_warning_state():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.CONNECTED,
            provider_state=ProviderState.CONNECTED,
            reading=None,
            output_paused=False,
            reading_stale=True,
        ),
        language="ja",
        mock_mode=False,
    )

    assert state.bpm is None
    assert state.source_status == "データ期限切れ"
    assert state.source_tone is StatusTone.WARNING
    assert "期限切れ" in state.status_message


def test_manual_override_message_does_not_replace_monitored_bpm():
    state = compose_main_window_state(
        RuntimeSnapshot(
            connection_state=ConnectionState.CONNECTED,
            provider_state=ProviderState.CONNECTED,
            reading=_reading(76),
            output_paused=False,
            manual_override_active=True,
        ),
        language="zh-CN",
        mock_mode=False,
    )

    assert state.bpm == 76
    assert state.source_name == "Xiaomi Smart Band 10"
    assert "手动调试" in state.status_message
