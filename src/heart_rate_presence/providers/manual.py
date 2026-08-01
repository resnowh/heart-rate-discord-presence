"""Manual heart-rate input provider."""

from __future__ import annotations

from threading import RLock

from heart_rate_presence.models import (
    HeartRateReading,
    ProviderState,
    ProviderStatus,
)
from heart_rate_presence.providers.base import ReadingCallback

MANUAL_SOURCE_ID = "manual"


class ManualHeartRateProvider:
    """In-memory provider for BPM values validated by the service."""

    def __init__(self) -> None:
        self._latest: HeartRateReading | None = None
        self._callback: ReadingCallback | None = None
        self._state = ProviderState.STOPPED
        self._lock = RLock()

    @property
    def source_id(self) -> str:
        return MANUAL_SOURCE_ID

    def start(self, on_reading: ReadingCallback) -> None:
        with self._lock:
            self._callback = on_reading
            self._state = ProviderState.CONNECTED

    def stop(self) -> None:
        with self._lock:
            self._callback = None
            self._state = ProviderState.STOPPED

    def get_latest(self) -> HeartRateReading | None:
        with self._lock:
            return self._latest

    def get_status(self) -> ProviderStatus:
        with self._lock:
            return ProviderStatus(self.source_id, self._state)

    def submit_bpm(self, bpm: int) -> HeartRateReading:
        reading = HeartRateReading.now(
            bpm,
            source_id=self.source_id,
        )
        with self._lock:
            if self._state is not ProviderState.CONNECTED:
                raise RuntimeError("Manual provider is not started")
            self._latest = reading
            callback = self._callback
        if callback is not None:
            callback(reading)
        return reading

    def clear(self) -> None:
        with self._lock:
            self._latest = None
