"""Transactional configuration and runtime replacement without UI dependencies."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from threading import RLock

from heart_rate_presence.config import AppConfig, ConfigStore, validate_config
from heart_rate_presence.runtime import HeartRateRuntime, RuntimeBundle

LOGGER = logging.getLogger(__name__)

RuntimeFactory = Callable[..., RuntimeBundle]


@dataclass(frozen=True, slots=True)
class RuntimeSettingsResult:
    """Outcome returned to a presentation layer after one Apply attempt."""

    ok: bool
    message: str
    config: AppConfig
    runtime: HeartRateRuntime
    effective_mock_mode: bool


class RuntimeSettingsManager:
    """Replace a complete runtime and commit configuration as one transaction."""

    _RUNTIME_FIELDS = (
        "discord_client_id",
        "mock_mode",
        "minimum_bpm",
        "maximum_bpm",
        "language",
        "discord_output_language",
        "selected_provider",
        "ble_device_id",
        "ble_device_name",
        "osc_compatibility_enabled",
        "osc_listen_host",
        "osc_listen_port",
        "osc_relay_enabled",
        "osc_relay_host",
        "osc_relay_port",
        "osc_value_path",
        "osc_connection_path",
    )

    def __init__(
        self,
        config: AppConfig,
        runtime: HeartRateRuntime,
        *,
        effective_mock_mode: bool,
        store: ConfigStore,
        runtime_factory: RuntimeFactory,
    ) -> None:
        self._config = config
        self._runtime = runtime
        self._effective_mock_mode = effective_mock_mode
        self._store = store
        self._runtime_factory = runtime_factory
        self._lock = RLock()

    @property
    def config(self) -> AppConfig:
        with self._lock:
            return self._config

    @property
    def runtime(self) -> HeartRateRuntime:
        with self._lock:
            return self._runtime

    @property
    def effective_mock_mode(self) -> bool:
        with self._lock:
            return self._effective_mock_mode

    def apply(self, candidate: AppConfig) -> RuntimeSettingsResult:
        """Apply a validated candidate or retain the complete prior state."""

        with self._lock:
            try:
                validate_config(candidate)
            except ValueError as exc:
                return self._result(False, str(exc))
            if candidate == self._config:
                return self._result(True, "No settings changed")
            if not self._runtime_changed(candidate):
                try:
                    self._store.save(candidate)
                except Exception as exc:
                    LOGGER.exception("Could not persist presentation-only settings")
                    return self._result(False, str(exc))
                self._config = candidate
                return self._result(True, "Settings applied")

            old_runtime = self._runtime
            old_config = self._config
            was_paused = old_runtime.service.output_paused
            try:
                candidate_bundle = self._runtime_factory(
                    candidate,
                    initial_output_paused=was_paused,
                )
            except Exception as exc:
                LOGGER.exception("Could not compose candidate runtime")
                return self._result(False, str(exc))

            if self._requires_preparation(old_config, candidate):
                prepare = getattr(candidate_bundle.runtime, "prepare", None)
                if callable(prepare):
                    try:
                        prepare()
                    except Exception as exc:
                        LOGGER.exception("Could not prepare candidate runtime")
                        self._safe_stop(candidate_bundle.runtime)
                        return self._result(False, str(exc))

            try:
                old_runtime.stop(clear_presence=True)
            except Exception as exc:
                LOGGER.exception("Could not stop prior runtime")
                self._restore_prior_runtime(
                    old_config,
                    old_runtime,
                    was_paused,
                )
                return self._result(False, str(exc))

            try:
                start_result = candidate_bundle.runtime.start()
            except Exception as exc:
                LOGGER.exception("Candidate runtime raised during startup")
                self._safe_stop(candidate_bundle.runtime)
                rollback_error = self._restore_prior_runtime(
                    old_config,
                    old_runtime,
                    was_paused,
                )
                message = str(exc)
                if rollback_error:
                    message = f"{message}; rollback failed: {rollback_error}"
                return self._result(False, message)
            if not start_result.ok:
                self._safe_stop(candidate_bundle.runtime)
                rollback_error = self._restore_prior_runtime(
                    old_config,
                    old_runtime,
                    was_paused,
                )
                message = start_result.message
                if rollback_error:
                    message = f"{message}; rollback failed: {rollback_error}"
                return self._result(False, message)

            try:
                self._store.save(candidate)
            except Exception as exc:
                LOGGER.exception("Could not persist candidate runtime settings")
                self._safe_stop(candidate_bundle.runtime)
                rollback_error = self._restore_prior_runtime(
                    old_config,
                    old_runtime,
                    was_paused,
                )
                message = str(exc)
                if rollback_error:
                    message = f"{message}; rollback failed: {rollback_error}"
                return self._result(False, message)

            self._config = candidate
            self._runtime = candidate_bundle.runtime
            self._effective_mock_mode = candidate_bundle.effective_mock_mode
            LOGGER.info(
                "Runtime settings applied provider=%s mock_mode=%s",
                candidate.selected_provider,
                candidate_bundle.effective_mock_mode,
            )
            return self._result(True, "Settings applied")

    def _runtime_changed(self, candidate: AppConfig) -> bool:
        return any(
            getattr(candidate, field) != getattr(self._config, field)
            for field in self._RUNTIME_FIELDS
        )

    @staticmethod
    def _requires_preparation(
        current: AppConfig,
        candidate: AppConfig,
    ) -> bool:
        if candidate.selected_provider != "osc-heart-rate2osc":
            return False
        return (
            current.selected_provider != "osc-heart-rate2osc"
            or candidate.osc_listen_host != current.osc_listen_host
            or candidate.osc_listen_port != current.osc_listen_port
        )

    def _restore_prior_runtime(
        self,
        config: AppConfig,
        runtime: HeartRateRuntime,
        was_paused: bool,
    ) -> str:
        restart_error = ""
        try:
            result = runtime.start()
            if result.ok:
                if was_paused and not runtime.service.output_paused:
                    pause_result = runtime.service.pause_output()
                    if not pause_result.ok:
                        return pause_result.message
                return ""
            restart_error = result.message
        except Exception as exc:
            LOGGER.exception("Could not restart prior runtime object")
            restart_error = str(exc)

        self._safe_stop(runtime)
        try:
            restored = self._runtime_factory(
                config,
                initial_output_paused=was_paused,
            )
            result = restored.runtime.start()
            if not result.ok:
                return f"{restart_error}; rebuild failed: {result.message}"
            self._runtime = restored.runtime
            self._effective_mock_mode = restored.effective_mock_mode
            return ""
        except Exception as exc:
            LOGGER.exception("Could not rebuild prior runtime")
            return f"{restart_error}; rebuild failed: {exc}"

    @staticmethod
    def _safe_stop(runtime: HeartRateRuntime) -> None:
        try:
            runtime.stop(clear_presence=True)
        except Exception:
            LOGGER.exception("Could not clean up candidate runtime")

    def _result(self, ok: bool, message: str) -> RuntimeSettingsResult:
        return RuntimeSettingsResult(
            ok=ok,
            message=message,
            config=self._config,
            runtime=self._runtime,
            effective_mock_mode=self._effective_mock_mode,
        )
