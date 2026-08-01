import pytest

from heart_rate_presence.coordinators import (
    DEFAULT_MANUAL_BPM,
    InMemorySourceCoordinator,
)
from heart_rate_presence.models import HeartRateReading


def test_manual_only_coordinator_starts_at_session_default():
    coordinator = InMemorySourceCoordinator()

    monitored = coordinator.get_monitored_reading()
    output = coordinator.get_output_reading()

    assert monitored is not None
    assert monitored.bpm == DEFAULT_MANUAL_BPM == 80
    assert monitored.source_id == "manual"
    assert output == monitored
    assert coordinator.manual_override_active is False


def test_manual_override_keeps_monitoring_selected_device_and_restores_latest():
    coordinator = InMemorySourceCoordinator(selected_source_id="device-a")
    first_device_reading = HeartRateReading.now(76, source_id="device-a")
    coordinator.register_reading(first_device_reading)

    coordinator.begin_manual_override(80)
    latest_device_reading = HeartRateReading.now(77, source_id="device-a")
    coordinator.register_reading(latest_device_reading)

    assert coordinator.get_monitored_reading() == latest_device_reading
    assert coordinator.get_output_reading() is not None
    assert coordinator.get_output_reading().bpm == 80
    assert coordinator.get_output_reading().source_id == "manual"

    coordinator.end_manual_override()

    assert coordinator.get_output_reading() == latest_device_reading
    assert coordinator.selected_source_id == "device-a"


def test_manual_override_updates_only_the_output_route():
    coordinator = InMemorySourceCoordinator(selected_source_id="device-a")
    device_reading = HeartRateReading.now(72, source_id="device-a")
    coordinator.register_reading(device_reading)
    coordinator.begin_manual_override()

    coordinator.update_manual_override(0)

    assert coordinator.get_monitored_reading() == device_reading
    assert coordinator.get_output_reading() is not None
    assert coordinator.get_output_reading().bpm == 0


def test_coordinator_rejects_invalid_state_transitions():
    coordinator = InMemorySourceCoordinator()

    with pytest.raises(RuntimeError, match="not active"):
        coordinator.update_manual_override(80)
    with pytest.raises(RuntimeError, match="not active"):
        coordinator.end_manual_override()

    coordinator.begin_manual_override()

    with pytest.raises(RuntimeError, match="already active"):
        coordinator.begin_manual_override()
    with pytest.raises(RuntimeError, match="during manual override"):
        coordinator.select_source("device-a")


def test_selecting_source_without_a_reading_has_no_output():
    coordinator = InMemorySourceCoordinator()

    coordinator.select_source("device-a")

    assert coordinator.get_monitored_reading() is None
    assert coordinator.get_output_reading() is None


def test_clearing_source_prevents_old_reading_from_being_routed():
    coordinator = InMemorySourceCoordinator(selected_source_id="device-a")
    coordinator.register_reading(HeartRateReading.now(78, source_id="device-a"))

    coordinator.clear_source("device-a")

    assert coordinator.get_monitored_reading() is None
    assert coordinator.get_output_reading() is None
