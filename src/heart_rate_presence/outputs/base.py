"""Output interfaces."""

from __future__ import annotations

from typing import Protocol

from heart_rate_presence.models import HeartRateReading


class HeartRateOutput(Protocol):
    """Lifecycle boundary for consumers of validated heart-rate readings."""

    def start(self) -> None:
        """Start or connect the output."""
        ...

    def publish(self, reading: HeartRateReading) -> None:
        """Publish one validated reading."""
        ...

    def clear(self) -> None:
        """Clear the output's current state."""
        ...

    def stop(self) -> None:
        """Stop the output and release resources."""
        ...
