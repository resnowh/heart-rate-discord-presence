from heart_rate_presence.osc.relay import OscPacketRelay


class MockDatagramSender:
    def __init__(self, failure: Exception | None = None):
        self.failure = failure
        self.sent = []
        self.closed = False

    def sendto(self, datagram, destination):
        if self.failure is not None:
            raise self.failure
        self.sent.append((datagram, destination))

    def close(self):
        self.closed = True


def test_relay_forwards_unknown_and_malformed_packets_byte_for_byte():
    sender = MockDatagramSender()
    relay = OscPacketRelay(sender=sender)
    packets = [
        b"/unrelated\x00\x00,f\x00\x00\x00\x00\x00\x00",
        b"not osc but still preserved",
    ]

    for packet in packets:
        relay.handle_datagram(packet, ("127.0.0.1", 45678))

    assert sender.sent == [(packet, ("127.0.0.1", 9000)) for packet in packets]
    assert relay.last_error is None


def test_relay_contains_sender_failure(caplog):
    relay = OscPacketRelay(sender=MockDatagramSender(OSError("destination unavailable")))

    assert not relay.forward(b"packet")
    assert relay.last_error == "destination unavailable"
    assert "relay failed" in caplog.text


def test_relay_close_is_idempotent_and_prevents_more_output():
    sender = MockDatagramSender()
    relay = OscPacketRelay(sender=sender)

    relay.close()
    relay.close()

    assert sender.closed
    assert not relay.forward(b"packet")
    assert sender.sent == []
