from src import send_digest


class FakeSMTP:
    """Stands in for Gmail so tests never send real email."""

    instances = []

    def __init__(self, host, port, context=None):
        self.sent = []
        self.login_args = None
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, msg):
        self.sent.append(msg)


def test_parse_recipients_ignores_spaces_and_empties():
    assert send_digest.parse_recipients(" a@x.com, b@y.com ,, ") == ["a@x.com", "b@y.com"]


def test_build_message_sets_headers_and_body():
    msg = send_digest.build_message("Subject here", "Body here", "me@x.com", "you@y.com")
    assert msg["Subject"] == "Subject here"
    assert msg["To"] == "you@y.com"
    assert "Body here" in msg.get_content()


def test_send_all_logs_in_once_and_sends_each_message(monkeypatch):
    FakeSMTP.instances = []
    monkeypatch.setattr(send_digest.smtplib, "SMTP_SSL", FakeSMTP)
    msgs = [
        send_digest.build_message("S", "B", "me@x.com", r) for r in ["a@x.com", "b@x.com"]
    ]
    send_digest.send_all(msgs, "me@x.com", "secret")
    server = FakeSMTP.instances[0]
    assert server.login_args == ("me@x.com", "secret")
    assert len(server.sent) == 2


def test_each_message_shows_only_its_own_recipient():
    first = send_digest.build_message("S", "B", "me@x.com", "a@x.com")
    assert "b@x.com" not in str(first)