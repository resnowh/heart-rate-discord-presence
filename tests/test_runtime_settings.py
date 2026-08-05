from pathlib import Path

from heart_rate_presence.config import AppConfig
from heart_rate_presence.models import ServiceResult
from heart_rate_presence.runtime import RuntimeBundle
from heart_rate_presence.runtime_settings import RuntimeSettingsManager


class FakeProvider:
    source_id = "fake"


class FakeService:
    def __init__(self, *, output_paused=False):
        self.output_paused = output_paused
        self.pause_calls = 0

    def pause_output(self):
        self.pause_calls += 1
        self.output_paused = True
        return ServiceResult(True, "paused")


class FakeRuntime:
    def __init__(
        self,
        *,
        output_paused=False,
        start_result=None,
        start_error=None,
    ):
        self.provider = FakeProvider()
        self.service = FakeService(output_paused=output_paused)
        self.start_result = start_result or ServiceResult(True, "started")
        self.start_error = start_error
        self.start_calls = 0
        self.stop_calls = []

    def start(self):
        self.start_calls += 1
        if self.start_error is not None:
            raise self.start_error
        return self.start_result

    def stop(self, *, clear_presence=True):
        self.stop_calls.append(clear_presence)


class OrderingRuntime(FakeRuntime):
    def __init__(self, label, events, *, prepare_error=None):
        super().__init__()
        self.label = label
        self.events = events
        self.prepare_error = prepare_error

    def prepare(self):
        self.events.append(f"{self.label}.prepare")
        if self.prepare_error is not None:
            raise self.prepare_error

    def start(self):
        self.events.append(f"{self.label}.start")
        return super().start()

    def stop(self, *, clear_presence=True):
        self.events.append(f"{self.label}.stop")
        super().stop(clear_presence=clear_presence)


class FakeStore:
    path = Path("config.json")

    def __init__(self, *, error=None):
        self.saved = []
        self.error = error

    def load(self):
        raise AssertionError("load is not used during Apply")

    def save(self, config):
        if self.error is not None:
            raise self.error
        self.saved.append(config)
        return self.path


class RecordingFactory:
    def __init__(self, runtime=None, *, error=None, effective_mock_mode=False):
        self.runtime = runtime
        self.error = error
        self.effective_mock_mode = effective_mock_mode
        self.calls = []

    def __call__(self, config, *, initial_output_paused=False):
        self.calls.append((config, initial_output_paused))
        if self.error is not None:
            raise self.error
        self.runtime.service.output_paused = initial_output_paused
        return RuntimeBundle(
            self.runtime,
            effective_mock_mode=self.effective_mock_mode,
        )


def create_manager(config, runtime, store, factory, *, effective_mock_mode=True):
    return RuntimeSettingsManager(
        config,
        runtime,
        effective_mock_mode=effective_mock_mode,
        store=store,
        runtime_factory=factory,
    )


def test_theme_only_change_saves_without_restarting_runtime():
    base = AppConfig(theme="system")
    old_runtime = FakeRuntime()
    store = FakeStore()
    factory = RecordingFactory(FakeRuntime())
    manager = create_manager(base, old_runtime, store, factory)
    candidate = AppConfig(theme="dark")

    result = manager.apply(candidate)

    assert result.ok
    assert manager.config == candidate
    assert manager.runtime is old_runtime
    assert store.saved == [candidate]
    assert factory.calls == []
    assert old_runtime.stop_calls == []


def test_tray_behavior_change_saves_without_restarting_runtime():
    base = AppConfig()
    old_runtime = FakeRuntime()
    store = FakeStore()
    factory = RecordingFactory(FakeRuntime())
    manager = create_manager(base, old_runtime, store, factory)
    candidate = AppConfig(
        close_to_tray=False,
        show_tray_close_notice=False,
    )

    result = manager.apply(candidate)

    assert result.ok
    assert manager.runtime is old_runtime
    assert store.saved == [candidate]
    assert factory.calls == []
    assert old_runtime.stop_calls == []


def test_runtime_change_preserves_pause_before_candidate_start():
    base = AppConfig(mock_mode=True)
    old_runtime = FakeRuntime(output_paused=True)
    candidate_runtime = FakeRuntime()
    store = FakeStore()
    factory = RecordingFactory(
        candidate_runtime,
        effective_mock_mode=False,
    )
    manager = create_manager(base, old_runtime, store, factory)
    candidate = AppConfig(mock_mode=False, discord_client_id="123")

    result = manager.apply(candidate)

    assert result.ok
    assert factory.calls == [(candidate, True)]
    assert candidate_runtime.service.output_paused is True
    assert candidate_runtime.start_calls == 1
    assert old_runtime.stop_calls == [True]
    assert manager.runtime is candidate_runtime
    assert manager.effective_mock_mode is False
    assert store.saved == [candidate]


def test_candidate_start_failure_restarts_prior_runtime_without_saving():
    base = AppConfig()
    old_runtime = FakeRuntime(output_paused=True)
    candidate_runtime = FakeRuntime(
        start_result=ServiceResult(False, "candidate failed")
    )
    store = FakeStore()
    factory = RecordingFactory(candidate_runtime)
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(AppConfig(selected_provider="manual"))

    assert not result.ok
    assert result.message == "candidate failed"
    assert manager.config == base
    assert manager.runtime is old_runtime
    assert old_runtime.start_calls == 1
    assert old_runtime.service.output_paused is True
    assert candidate_runtime.stop_calls == [True]
    assert store.saved == []


def test_factory_failure_leaves_prior_runtime_untouched():
    base = AppConfig()
    old_runtime = FakeRuntime()
    store = FakeStore()
    factory = RecordingFactory(error=RuntimeError("compose failed"))
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(AppConfig(selected_provider="manual"))

    assert not result.ok
    assert result.message == "compose failed"
    assert old_runtime.stop_calls == []
    assert old_runtime.start_calls == 0
    assert store.saved == []


def test_save_failure_stops_candidate_and_restarts_prior_runtime():
    base = AppConfig()
    old_runtime = FakeRuntime()
    candidate_runtime = FakeRuntime()
    store = FakeStore(error=RuntimeError("disk full"))
    factory = RecordingFactory(candidate_runtime)
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(AppConfig(selected_provider="manual"))

    assert not result.ok
    assert result.message == "disk full"
    assert candidate_runtime.start_calls == 1
    assert candidate_runtime.stop_calls == [True]
    assert old_runtime.start_calls == 1
    assert manager.config == base
    assert manager.runtime is old_runtime


def test_candidate_start_exception_uses_the_same_rollback_path():
    base = AppConfig()
    old_runtime = FakeRuntime()
    candidate_runtime = FakeRuntime(start_error=RuntimeError("start crashed"))
    store = FakeStore()
    factory = RecordingFactory(candidate_runtime)
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(AppConfig(selected_provider="manual"))

    assert not result.ok
    assert result.message == "start crashed"
    assert candidate_runtime.stop_calls == [True]
    assert old_runtime.start_calls == 1
    assert store.saved == []


def test_closed_prior_runtime_is_rebuilt_from_old_configuration():
    base = AppConfig(selected_provider="osc-heart-rate2osc")
    candidate = AppConfig(selected_provider="manual")
    old_runtime = FakeRuntime(
        start_result=ServiceResult(False, "runtime is closed")
    )
    candidate_runtime = FakeRuntime(
        start_result=ServiceResult(False, "candidate failed")
    )
    replacement_runtime = FakeRuntime()
    store = FakeStore()
    factory_calls = []

    def factory(config, *, initial_output_paused=False):
        factory_calls.append((config, initial_output_paused))
        runtime = candidate_runtime if config == candidate else replacement_runtime
        runtime.service.output_paused = initial_output_paused
        return RuntimeBundle(runtime, effective_mock_mode=True)

    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(candidate)

    assert not result.ok
    assert result.message == "candidate failed"
    assert manager.config == base
    assert manager.runtime is replacement_runtime
    assert replacement_runtime.start_calls == 1
    assert factory_calls == [(candidate, False), (base, False)]
    assert store.saved == []


def test_changed_osc_listen_port_is_prepared_before_old_runtime_stops():
    events = []
    base = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        osc_listen_port=9011,
    )
    candidate = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        osc_listen_port=19011,
    )
    old_runtime = OrderingRuntime("old", events)
    candidate_runtime = OrderingRuntime("candidate", events)
    store = FakeStore()
    factory = RecordingFactory(candidate_runtime)
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(candidate)

    assert result.ok
    assert events == [
        "candidate.prepare",
        "old.stop",
        "candidate.start",
    ]
    assert store.saved == [candidate]


def test_osc_prepare_failure_keeps_old_runtime_and_configuration():
    events = []
    base = AppConfig()
    candidate = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
    )
    old_runtime = OrderingRuntime("old", events)
    candidate_runtime = OrderingRuntime(
        "candidate",
        events,
        prepare_error=OSError("port occupied"),
    )
    store = FakeStore()
    factory = RecordingFactory(candidate_runtime)
    manager = create_manager(base, old_runtime, store, factory)

    result = manager.apply(candidate)

    assert not result.ok
    assert result.message == "port occupied"
    assert events == ["candidate.prepare", "candidate.stop"]
    assert manager.runtime is old_runtime
    assert manager.config == base
    assert store.saved == []


def test_same_osc_listen_port_does_not_prebind_over_live_runtime():
    events = []
    base = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        language="en",
    )
    candidate = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        language="ja",
    )
    old_runtime = OrderingRuntime("old", events)
    candidate_runtime = OrderingRuntime("candidate", events)
    store = FakeStore()
    manager = create_manager(
        base,
        old_runtime,
        store,
        RecordingFactory(candidate_runtime),
    )

    result = manager.apply(candidate)

    assert result.ok
    assert events == ["old.stop", "candidate.start"]


def test_matching_osc_endpoints_are_rejected_before_runtime_changes():
    base = AppConfig()
    old_runtime = FakeRuntime()
    store = FakeStore()
    factory = RecordingFactory(FakeRuntime())
    manager = create_manager(base, old_runtime, store, factory)
    candidate = AppConfig(
        osc_listen_port=9011,
        osc_relay_enabled=True,
        osc_relay_port=9011,
    )

    result = manager.apply(candidate)

    assert not result.ok
    assert "must be different" in result.message
    assert old_runtime.stop_calls == []
    assert factory.calls == []
    assert store.saved == []
