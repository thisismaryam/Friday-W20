"""
tests/test_private_mode.py

Proves that private mode (FRIDAY_PRIVATE=1) only ever calls the local
runner at FRIDAY_LOCAL_URL, and that a stopped runner gives a clear
error without sending anything anywhere else.

Uses a fake transport: we replace urllib.request.urlopen with a recorder
that never touches the network. Every URL is logged. After each test we
assert exactly which URLs were hit.
"""

import json

import pytest

from friday import brain


# ---------- fake transport ----------

class FakeTransport:
    """Records every URL hit and returns a canned chat reply."""

    def __init__(self, reply="hello from fake", fail=False):
        self.urls = []
        self.reply = reply
        self.fail = fail

    def __call__(self, req, timeout=None):
        # req is a urllib.request.Request; .full_url is the full address.
        self.urls.append(req.full_url)
        if self.fail:
            raise ConnectionRefusedError("connection refused")
        return _FakeResponse(self.reply)


class _FakeResponse:
    def __init__(self, text):
        self._body = json.dumps(
            {
                "choices": [
                    {"message": {"role": "assistant", "content": text}}
                ]
            }
        ).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def fake(monkeypatch):
    """Install a FakeTransport in place of urlopen."""
    transport = FakeTransport()
    monkeypatch.setattr(brain.urllib.request, "urlopen", transport)
    return transport


# ---------- tests ----------

def test_private_mode_only_calls_localhost(fake, monkeypatch):
    monkeypatch.setenv("FRIDAY_PRIVATE", "1")
    monkeypatch.setenv("FRIDAY_LOCAL_URL", "http://localhost:11434")

    out = brain.ask([{"role": "user", "content": "hi"}])

    assert out == "hello from fake"
    assert fake.urls == ["http://localhost:11434/v1/chat/completions"]


def test_private_mode_honours_custom_local_url(fake, monkeypatch):
    monkeypatch.setenv("FRIDAY_PRIVATE", "1")
    monkeypatch.setenv("FRIDAY_LOCAL_URL", "http://127.0.0.1:9999")

    brain.ask([{"role": "user", "content": "hi"}])

    assert fake.urls == ["http://127.0.0.1:9999/v1/chat/completions"]


@pytest.mark.parametrize(
    "local_url,expected",
    [
        ("http://127.0.0.1:9999/v1", "http://127.0.0.1:9999/v1/chat/completions"),
        (
            "http://127.0.0.1:9999/v1/chat/completions",
            "http://127.0.0.1:9999/v1/chat/completions",
        ),
    ],
)
def test_private_mode_does_not_duplicate_chat_path(local_url, expected, fake, monkeypatch):
    monkeypatch.setenv("FRIDAY_PRIVATE", "1")
    monkeypatch.setenv("FRIDAY_LOCAL_URL", local_url)

    out = brain.ask("hi")

    assert out == "hello from fake"
    assert fake.urls == [expected]


@pytest.mark.parametrize(
    "url",
    [
        "https://api.example.com",
        "http://localhost.attacker.example",
    ],
)
def test_private_mode_rejects_non_local_url_without_sending(url, fake, monkeypatch):
    monkeypatch.setenv("FRIDAY_PRIVATE", "1")
    monkeypatch.setenv("FRIDAY_LOCAL_URL", url)

    with pytest.raises(brain.LocalRunnerDown, match="only allows a local runner URL"):
        brain.ask([{"role": "user", "content": "hi"}])

    assert fake.urls == []


def test_stopped_runner_raises_and_sends_nothing_else(monkeypatch):
    # Runner is off: the fake transport raises URLError.
    fail_transport = FakeTransport(fail=True)
    monkeypatch.setattr(brain.urllib.request, "urlopen", fail_transport)
    monkeypatch.setenv("FRIDAY_PRIVATE", "1")
    monkeypatch.setenv("FRIDAY_LOCAL_URL", "http://localhost:11434")

    with pytest.raises(brain.LocalRunnerDown) as excinfo:
        brain.ask([{"role": "user", "content": "hi"}])

    msg = str(excinfo.value)
    assert "local runner" in msg.lower()
    assert "http://localhost:11434" in msg
    # Only the local URL was attempted; nothing else.
    assert fail_transport.urls == [
        "http://localhost:11434/v1/chat/completions"]


def test_normal_mode_does_not_call_localhost(fake, monkeypatch):
    # Normal mode = no FRIDAY_PRIVATE.
    monkeypatch.delenv("FRIDAY_PRIVATE", raising=False)
    for var in (*brain._CLOUD_KEY_ENVS, *brain._CLOUD_URL_ENVS):
        monkeypatch.delenv(var, raising=False)

    with pytest.raises(RuntimeError, match="requires CLOUD_API_KEY"):
        brain.ask([{"role": "user", "content": "hi"}])

    # No localhost URL was hit by the fake transport.
    assert fake.urls == []


def test_normal_mode_answers_through_cloud(fake, monkeypatch):
    monkeypatch.delenv("FRIDAY_PRIVATE", raising=False)
    monkeypatch.setenv("CLOUD_API_KEY", "test-key")
    monkeypatch.setenv("CLOUD_BASE_URL", "https://cloud.example/v1")

    out = brain.ask([{"role": "user", "content": "hi"}])

    assert out == "hello from fake"
    assert fake.urls == ["https://cloud.example/v1/chat/completions"]


def test_normal_mode_supports_friday_and_openai_env_vars(fake, monkeypatch):
    monkeypatch.delenv("FRIDAY_PRIVATE", raising=False)
    for var in (*brain._CLOUD_KEY_ENVS, *brain._CLOUD_URL_ENVS):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-sandbox-key")
    monkeypatch.setenv("FRIDAY_URL", "https://sandbox.example/v1/chat/completions")

    out = brain.ask([{"role": "user", "content": "hi"}])

    assert out == "hello from fake"
    assert fake.urls == ["https://sandbox.example/v1/chat/completions"]
