import socket
from threading import Event

import pytest

from heart_rate_presence.osc.receiver import OscDatagramReceiver


def test_receiver_fans_out_datagram_and_isolates_consumer_failure(caplog):
    receiver = OscDatagramReceiver(listen_port=0)
    received = []
    delivered = Event()

    def failing_handler(_datagram, _source):
        raise RuntimeError("consumer failed")

    def working_handler(datagram, source):
        received.append((datagram, source))
        delivered.set()

    receiver.subscribe(failing_handler)
    receiver.subscribe(working_handler)
    receiver.start()
    endpoint = receiver.local_endpoint
    assert endpoint is not None

    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.sendto(b"raw osc bytes", endpoint)

    assert delivered.wait(timeout=1)
    assert received[0][0] == b"raw osc bytes"
    assert received[0][1][0] == "127.0.0.1"
    assert "consumer failed" in caplog.text

    sender.close()
    receiver.stop()
    assert receiver.local_endpoint is None
    assert not receiver.is_running


def test_receiver_unsubscribe_stops_delivery():
    receiver = OscDatagramReceiver(listen_port=0)
    received = []
    unsubscribe = receiver.subscribe(lambda datagram, _source: received.append(datagram))
    unsubscribe()
    receiver.start()
    endpoint = receiver.local_endpoint
    assert endpoint is not None

    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.sendto(b"ignored", endpoint)
    sender.close()
    receiver.stop()

    assert received == []


def test_receiver_rejects_duplicate_start():
    receiver = OscDatagramReceiver(listen_port=0)
    receiver.start()

    with pytest.raises(RuntimeError, match="already started"):
        receiver.start()

    receiver.stop()


def test_receiver_reports_occupied_port():
    blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    blocker.bind(("127.0.0.1", 0))
    port = blocker.getsockname()[1]
    receiver = OscDatagramReceiver(listen_port=port)

    with pytest.raises(OSError):
        receiver.start()

    assert receiver.local_endpoint is None
    assert not receiver.is_running
    blocker.close()


def test_prepare_reserves_port_and_start_reuses_reservation():
    receiver = OscDatagramReceiver(listen_port=0)

    receiver.prepare()
    endpoint = receiver.local_endpoint

    assert endpoint is not None
    assert not receiver.is_running
    blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    with pytest.raises(OSError):
        blocker.bind(endpoint)
    blocker.close()

    receiver.start()
    assert receiver.local_endpoint == endpoint
    assert receiver.is_running
    receiver.stop()


def test_prepare_reports_occupied_port_without_starting():
    blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    blocker.bind(("127.0.0.1", 0))
    port = blocker.getsockname()[1]
    receiver = OscDatagramReceiver(listen_port=port)

    with pytest.raises(OSError):
        receiver.prepare()

    assert receiver.local_endpoint is None
    assert not receiver.is_running
    blocker.close()
