"""Tests that talk to a real server thread over HTTP."""

import socket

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
        ServerSettings(port=port, share_path=str(tmp_path), bind_address="127.0.0.1")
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
