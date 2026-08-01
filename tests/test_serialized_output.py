from threading import get_ident

import pytest

from heart_rate_presence.models import HeartRateReading
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput


class ThreadRecordingOutput:
    def __init__(self, *, publish_error=None):
        self.publish_error = publish_error
        self.operations = []

    def start(self):
        self.operations.append(("start", get_ident()))

    def publish(self, reading):
        self.operations.append(("publish", get_ident(), reading.bpm))
        if self.publish_error is not None:
            raise self.publish_error

    def clear(self):
        self.operations.append(("clear", get_ident()))

    def stop(self):
        self.operations.append(("stop", get_ident()))


def test_all_output_operations_run_on_one_worker_thread():
    caller_thread = get_ident()
    delegate = ThreadRecordingOutput()
    output = SerializedHeartRateOutput(delegate)

    output.start()
    output.publish(HeartRateReading.now(80, source_id="manual"))
    output.clear()
    output.stop()

    worker_threads = {operation[1] for operation in delegate.operations}
    assert len(worker_threads) == 1
    assert caller_thread not in worker_threads
    assert [operation[0] for operation in delegate.operations] == [
        "start",
        "publish",
        "clear",
        "stop",
    ]


def test_output_exception_returns_to_caller_and_worker_can_stop():
    delegate = ThreadRecordingOutput(publish_error=OSError("RPC failed"))
    output = SerializedHeartRateOutput(delegate)
    output.start()

    with pytest.raises(OSError, match="RPC failed"):
        output.publish(HeartRateReading.now(80, source_id="manual"))

    output.stop()
    assert delegate.operations[-1][0] == "stop"


def test_serialized_output_rejects_calls_before_start():
    output = SerializedHeartRateOutput(ThreadRecordingOutput())

    with pytest.raises(RuntimeError, match="not started"):
        output.publish(HeartRateReading.now(80, source_id="manual"))


def test_serialized_output_stop_is_idempotent():
    output = SerializedHeartRateOutput(ThreadRecordingOutput())
    output.start()

    output.stop()
    output.stop()
