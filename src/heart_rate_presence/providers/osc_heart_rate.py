"""HeartRate2OSC-compatible provider over a shared OSC datagram source."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from threading import RLock
from typing import Protocol

from pythonosc.osc_packet import OscPacket, ParseError

from heart_rate_presence.models import (
    HeartRateReading,
    ProviderState,
    ProviderStatus,
)
from heart_rate_presence.osc.receiver import DatagramHandler, UdpEndpoint
from heart_rate_presence.providers.base import ReadingCallback, StatusCallback

LOGGER = logging.getLogger(__name__)

HEART_RATE2OSC_SOURCE_ID = "osc-heart-rate2osc"
HEART_RATE2OSC_SOURCE_NAME = "VRCUtil HeartRate2OSC"
DEFAULT_VALUE_PATH = "/avatar/parameters/hrs/value"
DEFAULT_CONNECTION_PATH = "/avatar/parameters/hrs/connection"

Unsubscribe = Callable[[], None]


class OscDatagramSource(Protocol):
    """Subscription boundary implemented by the shared UDP receiver."""

    def subscribe(self, handler: DatagramHandler) -> Unsubscribe:
        """Subscribe to raw datagrams without taking socket ownership."""
        ...


def decode_heart_rate2osc_value(value: object) -> int:
    """Decode HeartRate2OSC's unsigned-byte value from VRChat float space."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("HeartRate2OSC value must be numeric")
    normalized = float(value)
    if not math.isfinite(normalized):
        raise ValueError("HeartRate2OSC value must be finite")
    if not -1.0 <= normalized <= 1.0:
        raise ValueError("HeartRate2OSC value must be between -1 and 1")
    return round((normalized + 1.0) * 127.5)


class OscHeartRateProvider:
    """Convert configured HeartRate2OSC messages into domain readings."""

    def __init__(
        self,
        source: OscDatagramSource,
        *,
        value_path: str = DEFAULT_VALUE_PATH,
        connection_path: str = DEFAULT_CONNECTION_PATH,
        source_id: str = HEART_RATE2OSC_SOURCE_ID,
        source_name: str = HEART_RATE2OSC_SOURCE_NAME,
    ) -> None:
        for field_name, field_value in (
            ("value_path", value_path),
            ("connection_path", connection_path),
            ("source_id", source_id),
        ):
            if not field_value.strip():
                raise ValueError(f"{field_name} must not be empty")
        if value_path == connection_path:
            raise ValueError("value_path and connection_path must be different")

        self._source = source
        self._value_path = value_path
        self._connection_path = connection_path
        self._source_id = source_id
        self._source_name = source_name
        self._state = ProviderState.STOPPED
        self._status_message = ""
        self._latest: HeartRateReading | None = None
        self._pending_bpm: int | None = None
        self._connected: bool | None = None
        self._callback: ReadingCallback | None = None
        self._status_callback: StatusCallback | None = None
        self._unsubscribe: Unsubscribe | None = None
        self._lock = RLock()

    @property
    def source_id(self) -> str:
        return self._source_id

    def start(self, on_reading: ReadingCallback) -> None:
        with self._lock:
            if self._unsubscribe is not None:
                raise RuntimeError("OSC heart-rate provider is already started")
            self._callback = on_reading
            self._latest = None
            self._pending_bpm = None
            self._connected = None
            self._set_status_locked(
                ProviderState.STARTING,
                "Waiting for HeartRate2OSC connection state",
            )
            status = self._status_locked()

        try:
            unsubscribe = self._source.subscribe(self._on_datagram)
        except Exception as exc:
            with self._lock:
                self._callback = None
                self._set_status_locked(ProviderState.ERROR, str(exc))
                status = self._status_locked()
            self._emit_status(status)
            LOGGER.exception("Could not subscribe OSC heart-rate provider")
            return

        with self._lock:
            self._unsubscribe = unsubscribe
        self._emit_status(status)

    def stop(self) -> None:
        with self._lock:
            unsubscribe = self._unsubscribe
            self._unsubscribe = None
            self._callback = None
            self._latest = None
            self._pending_bpm = None
            self._connected = None
            self._set_status_locked(ProviderState.STOPPED, "")
            status = self._status_locked()
        if unsubscribe is not None:
            unsubscribe()
        self._emit_status(status)

    def get_latest(self) -> HeartRateReading | None:
        with self._lock:
            return self._latest

    def get_status(self) -> ProviderStatus:
        with self._lock:
            return self._status_locked()

    def set_status_callback(self, callback: StatusCallback | None) -> None:
        with self._lock:
            self._status_callback = callback

    def _on_datagram(self, datagram: bytes, _source: UdpEndpoint) -> None:
        with self._lock:
            if self._unsubscribe is None:
                return
        try:
            messages = OscPacket(datagram).messages
        except ParseError:
            LOGGER.warning("Rejected malformed OSC datagram")
            return

        for timed_message in messages:
            message = timed_message.message
            if message.address == self._value_path:
                self._handle_value(message.params)
            elif message.address == self._connection_path:
                self._handle_connection(message.params)

    def _handle_value(self, params: list[object]) -> None:
        if len(params) != 1:
            LOGGER.warning("Rejected HeartRate2OSC value with invalid argument count")
            return
        try:
            bpm = decode_heart_rate2osc_value(params[0])
        except ValueError:
            LOGGER.warning("Rejected invalid HeartRate2OSC value")
            return

        callback: ReadingCallback | None = None
        reading: HeartRateReading | None = None
        with self._lock:
            self._pending_bpm = bpm
            if self._connected is True:
                reading = self._make_reading(bpm)
                self._latest = reading
                callback = self._callback
        if callback is not None and reading is not None:
            callback(reading)

    def _handle_connection(self, params: list[object]) -> None:
        if len(params) != 1 or not isinstance(params[0], bool):
            LOGGER.warning("Rejected invalid HeartRate2OSC connection state")
            return

        connected = params[0]
        callback: ReadingCallback | None = None
        reading: HeartRateReading | None = None
        status: ProviderStatus | None = None
        with self._lock:
            transitioned = self._connected is not connected
            self._connected = connected
            if connected:
                if transitioned:
                    self._set_status_locked(
                        ProviderState.CONNECTED,
                        "HeartRate2OSC is connected",
                    )
                    status = self._status_locked()
                    if self._pending_bpm is not None:
                        reading = self._make_reading(self._pending_bpm)
                        self._latest = reading
                        callback = self._callback
            else:
                self._latest = None
                if transitioned:
                    self._set_status_locked(
                        ProviderState.DISCONNECTED,
                        "HeartRate2OSC is disconnected",
                    )
                    status = self._status_locked()
        if status is not None:
            self._emit_status(status)
        if callback is not None and reading is not None:
            callback(reading)

    def _make_reading(self, bpm: int) -> HeartRateReading:
        return HeartRateReading.now(
            bpm,
            source_id=self.source_id,
            source_name=self._source_name,
        )

    def _set_status_locked(self, state: ProviderState, message: str) -> None:
        self._state = state
        self._status_message = message

    def _status_locked(self) -> ProviderStatus:
        return ProviderStatus(
            source_id=self.source_id,
            state=self._state,
            message=self._status_message,
        )

    def _emit_status(self, status: ProviderStatus) -> None:
        with self._lock:
            callback = self._status_callback
        if callback is not None:
            callback(status)
