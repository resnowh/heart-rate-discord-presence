"""Presence adapter interface."""

from __future__ import annotations

from typing import Protocol

from heart_rate_presence.models import HeartRateReading


class DiscordPresenceClient(Protocol):
    """Boundary around any Discord Rich Presence implementation."""

    def start(self) -> None:
        """Connect to the local Discord desktop client."""
        ...

    def publish(self, reading: HeartRateReading) -> None:
        """Publish a validated heart-rate reading."""
        ...

    def stop(self) -> None:
        """Release adapter resources."""
        ...

    # Compatibility aliases retained for v0.1 callers.
    def connect(self) -> None:
        """Connect to the local Discord desktop client."""
        ...

    def update_heart_rate(self, bpm: int) -> None:
        """Publish a validated BPM."""
        ...

    def clear(self) -> None:
        """Clear this application's Rich Presence."""
        ...

    def close(self) -> None:
        """Release adapter resources."""
        ...
