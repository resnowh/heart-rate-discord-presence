"""Framework-neutral state rendered by the PySide6 settings page."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from heart_rate_presence.providers.ble_devices import BleDeviceOption


class SettingsCategory(StrEnum):
    """Stable settings categories independent of Qt widgets."""

    DATA_SOURCE = "data_source"
    DISCORD = "discord"
    OSC = "osc"
    APPEARANCE = "appearance"
    BEHAVIOR = "behavior"
    DEVELOPER = "developer"


class SettingsNotice(StrEnum):
    """Presentation notice selected by the controller."""

    NONE = "none"
    NO_CHANGES = "no_changes"
    DEFAULTS_UNAVAILABLE = "defaults_unavailable"
    APPLY_PENDING = "apply_pending"
    APPLYING = "applying"
    APPLY_SUCCEEDED = "apply_succeeded"
    APPLY_FAILED = "apply_failed"
    UNSAVED_CHANGES = "unsaved_changes"
    BLE_SCAN_COMPLETE = "ble_scan_complete"
    BLE_SCAN_EMPTY = "ble_scan_empty"
    BLE_SCAN_CANCELLED = "ble_scan_cancelled"
    BLE_SCAN_FAILED = "ble_scan_failed"
    DEVELOPER_ID_INVALID = "developer_id_invalid"


@dataclass(frozen=True, slots=True)
class SettingsState:
    """Complete framework-neutral state for settings navigation and drafts."""

    selected_category: SettingsCategory = SettingsCategory.DATA_SOURCE
    dirty: bool = False
    developer_mode: bool = False
    notice: SettingsNotice = SettingsNotice.NONE
    selected_provider: str = "ble-standard"
    mock_mode: bool = True
    language: str = "auto"
    discord_output_language: str = "follow_ui"
    theme: str = "system"
    close_to_tray: bool = True
    show_tray_close_notice: bool = True
    official_client_id: str = ""
    current_client_id: str = ""
    developer_client_id_input: str = ""
    osc_listen_port: int = 9011
    osc_relay_enabled: bool = True
    osc_relay_port: int = 9000
    ble_device_id: str = ""
    ble_devices: tuple[BleDeviceOption, ...] = ()
    ble_scan_running: bool = False
    notice_detail: str = ""
