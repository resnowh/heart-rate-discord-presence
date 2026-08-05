from threading import Event
from types import SimpleNamespace

from heart_rate_presence.providers.ble_devices import (
    HEART_RATE_SERVICE,
    BleakDeviceScanner,
    privacy_safe_ble_id,
)


class FakeScanner:
    def __init__(self, *, detection_callback):
        self._callback = detection_callback
        self.started = False
        self.stopped = False

    async def start(self):
        self.started = True
        supported = SimpleNamespace(address="DEVICE-A", name="Band")
        advertisement = SimpleNamespace(
            service_uuids=[HEART_RATE_SERVICE],
            local_name="Xiaomi Smart Band 10 NFC",
        )
        self._callback(supported, advertisement)
        self._callback(supported, advertisement)
        self._callback(
            SimpleNamespace(address="OTHER", name="Other"),
            SimpleNamespace(service_uuids=[], local_name="Other"),
        )

    async def stop(self):
        self.stopped = True


def test_privacy_safe_id_is_normalized_and_does_not_expose_address():
    lower = privacy_safe_ble_id("device-a")

    assert lower == privacy_safe_ble_id(" DEVICE-A ")
    assert len(lower) == 64
    assert "device" not in lower


def test_bleak_scanner_filters_deduplicates_and_is_bounded():
    scanner = BleakDeviceScanner(
        poll_interval=0.001,
        scanner_factory=FakeScanner,
    )

    result = scanner.scan(Event(), timeout_seconds=0.01)

    assert not result.cancelled
    assert len(result.devices) == 1
    assert result.devices[0].device_id == privacy_safe_ble_id("DEVICE-A")
    assert result.devices[0].label == "Xiaomi Smart Band 10"


def test_bleak_scanner_honors_preexisting_cancel_event():
    stop_event = Event()
    stop_event.set()
    scanner = BleakDeviceScanner(
        poll_interval=0.001,
        scanner_factory=FakeScanner,
    )

    result = scanner.scan(stop_event, timeout_seconds=8.0)

    assert result.cancelled
