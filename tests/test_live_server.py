"""Tests that talk to a real server thread over HTTP."""

import socket
import time

import pytest
import requests

from server_handler import ServerSettings, ServerThread


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LiveServer:
    def __init__(self, thread: ServerThread, port: int):
        self.thread = thread
        self.port = port
        self.base_url = f"http://127.0.0.1:{port}"

    def stop(self) -> None:
        self.thread.stop()
        self.thread.join(timeout=5)


@pytest.fixture
def live(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    thread.start()
    assert thread.started_event.wait(timeout=10), "server did not start"
    server = LiveServer(thread, port)
    yield server
    server.stop()


def test_server_hides_its_banner(live):
    response = requests.get(live.base_url + "/", timeout=5)
    assert response.status_code == 200
    assert response.headers["Server"] == "localShare"


def test_server_sends_security_headers(live):
    response = requests.get(live.base_url + "/", timeout=5)
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "nonce-" in response.headers["Content-Security-Policy"]


def test_download_works_over_http(live, tmp_path):
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    response = requests.get(live.base_url + "/files/note.txt", timeout=5)
    assert response.status_code == 200
    assert response.text == "hello"


def test_range_request_is_supported(live, tmp_path):
    (tmp_path / "big.bin").write_bytes(b"0123456789")
    response = requests.get(
        live.base_url + "/files/big.bin", headers={"Range": "bytes=2-4"}, timeout=5
    )
    assert response.status_code == 206
    assert response.content == b"234"


def test_stopping_the_server_closes_the_port(live):
    live.stop()
    time.sleep(0.2)
    with (
        pytest.raises(OSError),
        socket.create_connection(("127.0.0.1", live.port), timeout=1),
    ):
        pass


def test_a_second_start_reports_the_busy_port(tmp_path):
    port = free_port()
    first = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    first.start()
    assert first.started_event.wait(timeout=10)

    second = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    messages = []
    second.signals.log_message.connect(messages.append)
    second.start()
    second.join(timeout=10)

    assert not second.is_alive()
    assert not second.started_event.is_set()
    assert second.error_message is not None
    assert "already in use" in second.error_message
    first.stop()


def test_activity_is_tracked(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    thread.start()
    assert thread.started_event.wait(timeout=10)
    try:
        before = thread.flask_app.config["ACTIVITY"]["last"]
        time.sleep(0.05)
        requests.get(f"http://127.0.0.1:{port}/", timeout=5)
        assert thread.flask_app.config["ACTIVITY"]["last"] > before
    finally:
        thread.stop()
        thread.join(timeout=5)


def test_server_stops_itself_when_idle(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            idle_timeout_minutes=0.01,  # six tenths of a second
            use_mdns=False,
        )
    )
    thread.idle_check_seconds = 0.2
    thread.start()
    assert thread.started_event.wait(timeout=10)
    thread.join(timeout=10)
    assert not thread.is_alive()
    with (
        pytest.raises(OSError),
        socket.create_connection(("127.0.0.1", port), timeout=1),
    ):
        pass


def test_idle_watch_can_be_switched_off(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            idle_timeout_minutes=0,
            use_mdns=False,
        )
    )
    thread.start()
    assert thread.started_event.wait(timeout=10)
    try:
        assert thread._idle_watcher is None
        assert requests.get(f"http://127.0.0.1:{port}/", timeout=5).status_code == 200
    finally:
        thread.stop()
        thread.join(timeout=5)


def test_mdns_absence_is_reported_not_fatal(tmp_path, monkeypatch):
    monkeypatch.setattr("mdns.zeroconf_available", lambda: False)
    port = free_port()
    messages = []
    thread = ServerThread(
        ServerSettings(
            port=port, share_path=str(tmp_path), bind_address="127.0.0.1", use_mdns=True
        )
    )
    thread.signals.log_message.connect(messages.append)
    thread.start()
    assert thread.started_event.wait(timeout=10)
    try:
        assert thread.mdns is None
        assert requests.get(f"http://127.0.0.1:{port}/", timeout=5).status_code == 200
    finally:
        thread.stop()
        thread.join(timeout=5)


def test_mdns_can_be_switched_off(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    thread.start()
    assert thread.started_event.wait(timeout=10)
    try:
        assert thread.mdns is None
    finally:
        thread.stop()
        thread.join(timeout=5)


def test_manifest_is_served_and_links_the_page(tmp_path):
    port = free_port()
    thread = ServerThread(
        ServerSettings(
            port=port,
            share_path=str(tmp_path),
            bind_address="127.0.0.1",
            use_mdns=False,
        )
    )
    thread.start()
    assert thread.started_event.wait(timeout=10)
    try:
        base = f"http://127.0.0.1:{port}"
        page = requests.get(base + "/", timeout=5).text
        assert 'rel="manifest"' in page
        assert "tv-mode" in page
        manifest = requests.get(base + "/manifest.webmanifest", timeout=5)
        assert manifest.status_code == 200
        assert manifest.headers["Content-Type"].startswith("application/manifest+json")
        payload = manifest.json()
        assert payload["name"] == "localShare"
        assert payload["start_url"] == "/"
        assert payload["icons"][0]["type"] == "image/svg+xml"
    finally:
        thread.stop()
        thread.join(timeout=5)
