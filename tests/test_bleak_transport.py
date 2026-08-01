from types import SimpleNamespace

import pytest

from heart_rate_presence.providers.bleak_transport import (
    BleakHeartRateTransport,
    BleDeviceAmbiguousError,
)


def _device(address: str):
    return SimpleNamespace(address=address)


def test_initial_scan_selects_only_unambiguous_device():
    transport = BleakHeartRateTransport()
    device = _device("saved-device")

    assert transport._select_device([device]) is device


def test_initial_scan_rejects_multiple_matching_devices():
    transport = BleakHeartRateTransport()

    with pytest.raises(BleDeviceAmbiguousError):
        transport._select_device([_device("device-a"), _device("device-b")])


def test_reconnect_selects_only_original_device_identity():
    transport = BleakHeartRateTransport()
    original = _device("device-a")
    other = _device("device-b")
    transport._preferred_address = "DEVICE-A"

    assert transport._select_device([other, original]) is original
    assert transport._select_device([other]) is None
