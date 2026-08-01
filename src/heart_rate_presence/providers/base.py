"""Provider interfaces."""

from __future__ import annotations

from typing import Protocol


class HeartRateProvider(Protocol):
    """Read-only boundary for current heart-rate input."""

    def get_latest(self) -> int | None:
        """Return the most recent valid BPM, if one exists."""
        ...


class MutableHeartRateProvider(HeartRateProvider, Protocol):
    """Provider that can accept a value from a user or controller."""

    def set_latest(self, bpm: int | None) -> None:
        """Store a validated BPM or clear the stored value."""
        ...
