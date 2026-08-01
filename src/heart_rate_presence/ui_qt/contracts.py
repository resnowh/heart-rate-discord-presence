"""UI-facing commands implemented by a presenter or prototype controller."""

from __future__ import annotations

from typing import Protocol


class MainWindowController(Protocol):
    """Accept user intent without exposing domain services to the view."""

    def start_output(self) -> None:
        """Start or resume heart-rate output."""

    def stop_output(self) -> None:
        """Pause heart-rate output."""

    def open_settings(self) -> None:
        """Open application settings."""

    def open_manual_input(self) -> None:
        """Open the manual debug takeover window."""

    def update_manual_input(self, raw_value: object) -> None:
        """Publish one explicit manual debug value."""

    def close_manual_input(self) -> None:
        """End manual takeover and restore the monitored device route."""

    def set_language(self, language: str) -> None:
        """Apply a runtime UI language."""

    def cycle_theme(self) -> None:
        """Cycle through the available runtime themes."""
