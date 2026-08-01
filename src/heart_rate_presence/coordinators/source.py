"""Coordinate monitored readings and the reading routed to outputs."""

from __future__ import annotations

from threading import RLock
from typing import Protocol

from heart_rate_presence.models import HeartRateReading
from heart_rate_presence.providers.manual import MANUAL_SOURCE_ID

DEFAULT_MANUAL_BPM = 80


class SourceCoordinator(Protocol):
    """Select one output reading without coupling providers to outputs."""

    @property
    def selected_source_id(self) -> str:
        """Return the normal source restored after a manual takeover."""
        ...

    @property
    def manual_override_active(self) -> bool:
        """Return whether manual debug output currently owns the route."""
        ...

    def get_monitored_reading(self) -> HeartRateReading | None:
        """Return the latest reading from the selected normal source."""
        ...

    def get_output_reading(self) -> HeartRateReading | None:
        """Return the reading currently routed to outputs."""
        ...

    def register_reading(self, reading: HeartRateReading) -> None:
        """Record a provider reading without bypassing source selection."""
        ...

    def clear_source(self, source_id: str) -> None:
        """Invalidate the current reading for one source."""
        ...

    def select_source(self, source_id: str) -> None:
        """Select the normal provider source."""
        ...

    def begin_manual_override(self, bpm: int = DEFAULT_MANUAL_BPM) -> None:
        """Temporarily route a manual debug value to outputs."""
        ...

    def update_manual_override(self, bpm: int) -> None:
        """Replace the current manual debug output value."""
        ...

    def end_manual_override(self) -> None:
        """Restore output routing to the selected normal source."""
        ...


class InMemorySourceCoordinator:
    """Thread-safe source routing state with a session-only manual value."""

    def __init__(
        self,
        *,
        selected_source_id: str = MANUAL_SOURCE_ID,
        default_manual_bpm: int = DEFAULT_MANUAL_BPM,
    ) -> None:
        self._validate_source_id(selected_source_id)
        self._lock = RLock()
        self._selected_source_id = selected_source_id
        self._manual_override_active = False
        self._readings: dict[str, HeartRateReading] = {}
        self._manual_reading = HeartRateReading.now(
            default_manual_bpm,
            source_id=MANUAL_SOURCE_ID,
            source_name="Manual input",
        )
        self._readings[MANUAL_SOURCE_ID] = self._manual_reading

    @property
    def selected_source_id(self) -> str:
        with self._lock:
            return self._selected_source_id

    @property
    def manual_override_active(self) -> bool:
        with self._lock:
            return self._manual_override_active

    def get_monitored_reading(self) -> HeartRateReading | None:
        with self._lock:
            return self._readings.get(self._selected_source_id)

    def get_output_reading(self) -> HeartRateReading | None:
        with self._lock:
            if self._manual_override_active:
                return self._manual_reading
            return self._readings.get(self._selected_source_id)

    def register_reading(self, reading: HeartRateReading) -> None:
        with self._lock:
            self._readings[reading.source_id] = reading
            if reading.source_id == MANUAL_SOURCE_ID:
                self._manual_reading = reading

    def clear_source(self, source_id: str) -> None:
        self._validate_source_id(source_id)
        with self._lock:
            self._readings.pop(source_id, None)

    def select_source(self, source_id: str) -> None:
        self._validate_source_id(source_id)
        with self._lock:
            if self._manual_override_active:
                raise RuntimeError("Cannot select a source during manual override")
            self._selected_source_id = source_id

    def begin_manual_override(self, bpm: int = DEFAULT_MANUAL_BPM) -> None:
        reading = HeartRateReading.now(
            bpm,
            source_id=MANUAL_SOURCE_ID,
            source_name="Manual input",
        )
        with self._lock:
            if self._manual_override_active:
                raise RuntimeError("Manual override is already active")
            self._manual_reading = reading
            self._readings[MANUAL_SOURCE_ID] = reading
            self._manual_override_active = True

    def update_manual_override(self, bpm: int) -> None:
        reading = HeartRateReading.now(
            bpm,
            source_id=MANUAL_SOURCE_ID,
            source_name="Manual input",
        )
        with self._lock:
            if not self._manual_override_active:
                raise RuntimeError("Manual override is not active")
            self._manual_reading = reading
            self._readings[MANUAL_SOURCE_ID] = reading

    def end_manual_override(self) -> None:
        with self._lock:
            if not self._manual_override_active:
                raise RuntimeError("Manual override is not active")
            self._manual_override_active = False

    @staticmethod
    def _validate_source_id(source_id: str) -> None:
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source_id must not be empty")
