"""Presence adapter interface."""

from __future__ import annotations

from typing import Protocol


class DiscordPresenceClient(Protocol):
    """Boundary around any Discord Rich Presence implementation."""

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
