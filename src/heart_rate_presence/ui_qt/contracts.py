"""UI-facing commands implemented by a presenter or prototype controller."""

from __future__ import annotations

from typing import Protocol


class SettingsController(Protocol):
    """Accept settings-page intent without exposing configuration services."""

    def select_settings_category(self, category: str) -> None:
        """Select one stable settings category."""

    def update_setting(self, field: str, value: object) -> None:
        """Stage one validated setting change."""

    def apply_settings(self) -> None:
        """Validate and apply pending settings."""

    def cancel_settings(self) -> None:
        """Discard pending settings and return to the main page."""

    def back_from_settings(self) -> None:
        """Navigate back using the unsaved-change policy."""

    def restore_settings_defaults(self) -> None:
        """Stage defaults for the selected category."""

    def start_ble_scan(self) -> None:
        """Start one bounded settings-only BLE discovery round."""

    def cancel_ble_scan(self) -> None:
        """Cancel the active settings-only BLE discovery round."""

    def confirm_developer_client_id(self) -> None:
        """Apply one validated session-only Discord Client ID override."""

    def restore_official_client_id(self) -> None:
        """Restore the bundled official Discord Client ID immediately."""


class MainWindowController(SettingsController, Protocol):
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

    def suppress_tray_close_notice(self) -> None:
        """Persist suppression of the one-time close-to-tray explanation."""
