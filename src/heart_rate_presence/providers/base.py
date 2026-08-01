"""Provider interfaces."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from heart_rate_presence.models import HeartRateReading, ProviderStatus

ReadingCallback = Callable[[HeartRateReading], None]
StatusCallback = Callable[[ProviderStatus], None]


class HeartRateProvider(Protocol):
    """Lifecycle boundary for a heart-rate input source."""

    @property
    def source_id(self) -> str:
        """Return a stable source identifier."""
        ...

    def start(self, on_reading: ReadingCallback) -> None:
        """Start acquisition and deliver readings to the callback."""
        ...

    def stop(self) -> None:
        """Stop acquisition and release provider resources."""
        ...

    def get_latest(self) -> HeartRateReading | None:
        """Return the latest reading, if one exists."""
        ...

    def get_status(self) -> ProviderStatus:
        """Return the current provider lifecycle state."""
        ...


class MutableHeartRateProvider(HeartRateProvider, Protocol):
    """Provider that can accept a value from a user or controller."""

    def submit_bpm(self, bpm: int) -> HeartRateReading:
        """Create and emit a validated reading."""
        ...

    def clear(self) -> None:
        """Clear the stored reading."""
        ...


class ObservableHeartRateProvider(HeartRateProvider, Protocol):
    """Provider that reports lifecycle transitions to the service."""

    def set_status_callback(self, callback: StatusCallback | None) -> None:
        """Register or clear one provider-status callback."""
        ...
