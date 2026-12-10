import io
import os
import tempfile

import pytest

from server_handler import ServerSettings, ServerThread, create_app
from storage import unique_filename


def csrf_from(html: bytes) -> str:
    import re

    match = re.search(rb'name="csrf_token" value="([^"]+)"', html)
    assert match, "no CSRF token in the page"
    return match.group(1).decode()


@pytest.fixture
def tmp_share():
    with tempfile.TemporaryDirectory() as d:
        yield d


def make_app(share, **overrides):
    settings = ServerSettings(share_path=share, **overrides)
    return create_app(settings)


@pytest.fixture
def app(tmp_share):
    return make_app(tmp_share)


def test_unique_filename_no_collision(tmp_share):
    result = unique_filename(tmp_share, "report.pdf")
    assert result == "report.pdf"


def test_unique_filename_collision(tmp_share):
    existing = os.path.join(tmp_share, "report.pdf")
    with open(existing, "w", encoding="utf-8") as f:
        f.write("x")
    result = unique_filename(tmp_share, "report.pdf")
    assert result == "report (1).pdf"


def test_index_lists_files(app, tmp_share):
    with open(os.path.join(tmp_share, "hello.txt"), "w", encoding="utf-8") as f:
        f.write("hi")
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"hello.txt" in resp.data


def test_download_file(app, tmp_share):
    with open(os.path.join(tmp_share, "data.bin"), "wb") as f:
        f.write(b"\x00\x01\x02")
    client = app.test_client()
    resp = client.get("/files/data.bin")
    assert resp.status_code == 200
    assert resp.data == b"\x00\x01\x02"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"


def test_traversal_blocked(app, tmp_share):
    with open(os.path.join(tmp_share, "real.txt"), "w", encoding="utf-8") as f:
        f.write("ok")
    client = app.test_client()
    resp = client.get("/files/../pyproject.toml")
    assert resp.status_code == 404


def test_upload_disabled_returns_403(app, tmp_share):
    client = app.test_client()
    data = {"filetoupload": (os.urandom(4), "evil.txt")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 403
    assert not os.path.exists(os.path.join(tmp_share, "evil.txt"))


def test_upload_enabled_saves_file(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"hello upload"), "up.txt")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    saved = os.path.join(tmp_share, "up.txt")
    assert os.path.exists(saved)
    with open(saved, "r", encoding="utf-8") as f:
        assert f.read() == "hello upload"


def test_upload_overwrite_protected(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    with open(os.path.join(tmp_share, "same.txt"), "w", encoding="utf-8") as f:
        f.write("original")
    data = {"filetoupload": (io.BytesIO(b"replacement"), "same.txt")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, "same (1).txt"))
    with open(os.path.join(tmp_share, "same.txt"), "r", encoding="utf-8") as f:
        assert f.read() == "original"


def test_upload_size_limit_returns_413(tmp_share):
    app = make_app(tmp_share, allow_upload=True, max_upload_size_mb=1)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"x" * (2 * 1024 * 1024)), "big.bin")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 413


def test_upload_unusable_filename_returns_400(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"data"), "...")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400


def test_password_protected_page_redirects_to_login(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_login_with_correct_password_grants_access(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    resp = client.post("/login", data={"password": "secret"})
    assert resp.status_code == 302
    assert client.get("/").status_code == 200


def test_login_with_wrong_password_is_rejected(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    resp = client.post("/login", data={"password": "nope"})
    assert resp.status_code == 401
    assert client.get("/").status_code == 302


def test_logout_clears_the_session(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    page = client.get("/")
    assert page.status_code == 200
    token = csrf_from(page.data)
    client.post("/logout", data={"csrf_token": token})
    assert client.get("/").status_code == 302


def test_session_cookie_is_httponly_and_samesite(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    resp = client.post("/login", data={"password": "secret"})
    cookie = resp.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_login_redirect_ignores_external_next(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    resp = client.post(
        "/login", data={"password": "secret", "next": "https://evil.example/"}
    )
    assert resp.headers["Location"] in ("/", "http://localhost/")


def test_security_headers_present(tmp_share):
    app = make_app(tmp_share)
    resp = app.test_client().get("/")
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["Referrer-Policy"] == "no-referrer"
    csp = resp.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in csp
    assert "unsafe-inline" not in csp


def test_stop_without_running_server_does_not_crash(tmp_share):
    thread = ServerThread(ServerSettings(share_path=tmp_share))
    thread.stop()


def test_stop_after_failed_bind_does_not_crash(tmp_share, monkeypatch):
    def fake_server(*args, **kwargs):
        raise OSError("[WinError 10048] address already in use")

    monkeypatch.setattr("server_handler.create_wsgi_server", fake_server)
    thread = ServerThread(ServerSettings(share_path=tmp_share))
    thread.start()
    thread.join(timeout=5)
    assert not thread.is_alive()
    thread.stop()


def test_repeated_wrong_passwords_lock_the_client_out(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    for _ in range(5):
        assert client.post("/login", data={"password": "nope"}).status_code == 401
    blocked = client.post("/login", data={"password": "secret"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    # Even the right password is refused while the lockout lasts.
    assert client.get("/").status_code == 302


def test_successful_login_resets_the_failure_counter(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    for _ in range(4):
        client.post("/login", data={"password": "nope"})
    assert client.post("/login", data={"password": "secret"}).status_code == 302
    client.post("/logout")
    for _ in range(4):
        assert client.post("/login", data={"password": "nope"}).status_code == 401


def test_upload_without_csrf_token_is_rejected(tmp_share):
    app = make_app(tmp_share, password="secret", allow_upload=True)
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    data = {"filetoupload": (io.BytesIO(b"payload"), "x.txt")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 400
    assert not os.path.exists(os.path.join(tmp_share, "x.txt"))


def test_upload_with_csrf_token_is_accepted(tmp_share):
    app = make_app(tmp_share, password="secret", allow_upload=True)
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    token = csrf_from(client.get("/").data)
    data = {"filetoupload": (io.BytesIO(b"payload"), "x.txt"), "csrf_token": token}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, "x.txt"))


def test_csrf_token_from_header_is_accepted(tmp_share):
    app = make_app(tmp_share, password="secret", allow_upload=True)
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    token = csrf_from(client.get("/").data)
    data = {"filetoupload": (io.BytesIO(b"payload"), "y.txt")}
    resp = client.post(
        "/",
        data=data,
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": token},
    )
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, "y.txt"))


def test_logout_requires_csrf_token(tmp_share):
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    assert client.post("/logout").status_code == 400
    assert client.get("/").status_code == 200


def test_dotfiles_are_hidden_by_default(tmp_share):
    with open(os.path.join(tmp_share, ".env"), "w", encoding="utf-8") as f:
        f.write("SECRET_TOKEN=abc")
    app = make_app(tmp_share)
    client = app.test_client()
    assert b".env" not in client.get("/").data
    assert client.get("/files/.env").status_code == 404


def test_dotfiles_are_served_when_enabled(tmp_share):
    with open(os.path.join(tmp_share, ".env"), "w", encoding="utf-8") as f:
        f.write("SECRET_TOKEN=abc")
    app = make_app(tmp_share, show_hidden=True)
    client = app.test_client()
    assert b".env" in client.get("/").data
    assert client.get("/files/.env").status_code == 200


def test_hidden_path_segments_are_blocked(tmp_share):
    os.makedirs(os.path.join(tmp_share, ".git"))
    with open(os.path.join(tmp_share, ".git", "config"), "w", encoding="utf-8") as f:
        f.write("[core]")
    client = make_app(tmp_share).test_client()
    assert client.get("/files/.git/config").status_code == 404


def test_html_upload_is_served_as_an_attachment(tmp_share):
    with open(os.path.join(tmp_share, "evil.html"), "w", encoding="utf-8") as f:
        f.write("<script>alert(1)</script>")
    resp = make_app(tmp_share).test_client().get("/files/evil.html")
    assert resp.status_code == 200
    assert resp.headers["Content-Disposition"].startswith("attachment")
    assert "sandbox" in resp.headers["Content-Security-Policy"]


def test_svg_is_served_as_an_attachment(tmp_share):
    with open(os.path.join(tmp_share, "logo.svg"), "w", encoding="utf-8") as f:
        f.write("<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    resp = make_app(tmp_share).test_client().get("/files/logo.svg")
    assert resp.headers["Content-Disposition"].startswith("attachment")


def test_images_stay_inline_for_preview(tmp_share):
    with open(os.path.join(tmp_share, "cat.png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
    resp = make_app(tmp_share).test_client().get("/files/cat.png")
    assert resp.headers["Content-Disposition"].startswith("inline")


def test_folder_navigation_lists_subfolder(tmp_share):
    os.makedirs(os.path.join(tmp_share, "photos"))
    with open(os.path.join(tmp_share, "photos", "a.jpg"), "wb") as f:
        f.write(b"\xff\xd8\xff")
    client = make_app(tmp_share).test_client()
    page = client.get("/").data
    assert b"photos" in page
    sub = client.get("/?path=photos")
    assert sub.status_code == 200
    assert b"a.jpg" in sub.data
    assert b"breadcrumbs" in sub.data


def test_listing_shows_size_and_date(tmp_share):
    with open(os.path.join(tmp_share, "note.txt"), "w", encoding="utf-8") as f:
        f.write("hello world")
    page = make_app(tmp_share).test_client().get("/").data.decode()
    assert "11 B" in page
    assert "file-meta" in page


def test_folder_traversal_is_refused(tmp_share):
    client = make_app(tmp_share).test_client()
    assert client.get("/?path=../").status_code == 404
    assert client.get("/?path=..%2f..%2fetc").status_code == 404


def test_delete_requires_the_option(tmp_share):
    with open(os.path.join(tmp_share, "keep.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    client = make_app(tmp_share, allow_upload=True).test_client()
    resp = client.post("/api/delete", json={"path": "keep.txt"})
    assert resp.status_code == 403
    assert os.path.exists(os.path.join(tmp_share, "keep.txt"))


def test_delete_removes_the_file(tmp_share):
    with open(os.path.join(tmp_share, "gone.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    client = make_app(tmp_share, allow_delete=True).test_client()
    resp = client.post("/api/delete", json={"path": "gone.txt"})
    assert resp.status_code == 200
    assert not os.path.exists(os.path.join(tmp_share, "gone.txt"))


def test_delete_refuses_to_leave_the_share(tmp_share):
    outside = tmp_share + "-sibling"
    os.makedirs(outside, exist_ok=True)
    client = make_app(tmp_share, allow_delete=True).test_client()
    assert (
        client.post(
            "/api/delete", json={"path": "../" + os.path.basename(outside)}
        ).status_code
        == 400
    )


def test_rename_keeps_unicode(tmp_share):
    with open(os.path.join(tmp_share, "old.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    client = make_app(tmp_share, allow_delete=True).test_client()
    resp = client.post(
        "/api/rename", json={"path": "old.txt", "name": "\u0645\u0644\u0641.txt"}
    )
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "\u0645\u0644\u0641.txt"
    assert os.path.exists(os.path.join(tmp_share, "\u0645\u0644\u0641.txt"))


def test_rename_reports_a_name_clash(tmp_share):
    for name in ("a.txt", "b.txt"):
        with open(os.path.join(tmp_share, name), "w", encoding="utf-8") as f:
            f.write("x")
    client = make_app(tmp_share, allow_delete=True).test_client()
    assert (
        client.post("/api/rename", json={"path": "a.txt", "name": "b.txt"}).status_code
        == 409
    )


def test_delete_requires_csrf_when_a_password_is_set(tmp_share):
    with open(os.path.join(tmp_share, "keep.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    app = make_app(tmp_share, password="secret", allow_delete=True)
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    assert client.post("/api/delete", json={"path": "keep.txt"}).status_code == 400
    token = csrf_from(client.get("/").data)
    resp = client.post(
        "/api/delete", json={"path": "keep.txt"}, headers={"X-CSRF-Token": token}
    )
    assert resp.status_code == 200


def test_delete_buttons_appear_only_when_allowed(tmp_share):
    with open(os.path.join(tmp_share, "a.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    assert (
        b'data-action="delete"' not in make_app(tmp_share).test_client().get("/").data
    )
    assert (
        b'data-action="delete"'
        in make_app(tmp_share, allow_delete=True).test_client().get("/").data
    )


def test_zip_download_contains_the_folder(tmp_share):
    import io as _io
    import zipfile

    os.makedirs(os.path.join(tmp_share, "docs"))
    with open(os.path.join(tmp_share, "docs", "a.txt"), "w", encoding="utf-8") as f:
        f.write("alpha")
    client = make_app(tmp_share).test_client()
    resp = client.get("/zip/docs")
    assert resp.status_code == 200
    assert resp.headers["Content-Disposition"].startswith("attachment")
    with zipfile.ZipFile(_io.BytesIO(resp.data)) as archive:
        assert "docs/a.txt" in archive.namelist()


def test_zip_of_the_root_works(tmp_share):
    import io as _io
    import zipfile

    with open(os.path.join(tmp_share, "root.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    resp = make_app(tmp_share).test_client().get("/zip/")
    assert resp.status_code == 200
    with zipfile.ZipFile(_io.BytesIO(resp.data)) as archive:
        assert any(name.endswith("root.txt") for name in archive.namelist())


def test_zip_refuses_traversal(tmp_share):
    client = make_app(tmp_share).test_client()
    assert client.get("/zip/..%2f..%2fetc").status_code == 404


def test_upload_keeps_an_arabic_name(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    name = "\u062a\u0642\u0631\u064a\u0631-\u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639.pdf"
    data = {"filetoupload": (io.BytesIO(b"%PDF"), name)}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, name))


def test_upload_keeps_a_purely_non_latin_name(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"data"), "\u0444\u0430\u0439\u043b")}
    resp = client.post("/", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, "\u0444\u0430\u0439\u043b"))


def test_upload_into_a_subfolder(tmp_share):
    os.makedirs(os.path.join(tmp_share, "inbox"))
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"data"), "note.txt")}
    resp = client.post("/?path=inbox", data=data, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert os.path.exists(os.path.join(tmp_share, "inbox", "note.txt"))


def test_upload_is_written_atomically(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"x" * 5000), "big.bin")}
    client.post("/", data=data, content_type="multipart/form-data")
    leftovers = [
        name for name in os.listdir(os.path.join(tmp_share, ".localshare-tmp"))
    ]
    assert leftovers == []
    assert os.path.getsize(os.path.join(tmp_share, "big.bin")) == 5000


def test_upload_over_the_cap_is_refused(tmp_share):
    app = make_app(tmp_share, allow_upload=True, max_upload_size_mb=1)
    client = app.test_client()
    data = {"filetoupload": (io.BytesIO(b"x" * (2 * 1024 * 1024)), "too.bin")}
    assert (
        client.post("/", data=data, content_type="multipart/form-data").status_code
        == 413
    )
    assert not os.path.exists(os.path.join(tmp_share, "too.bin"))


def chunked_upload(client, name, payload, folder=""):
    init = client.post(
        "/api/upload/init", json={"name": name, "size": len(payload), "folder": folder}
    )
    assert init.status_code == 200, init.data
    info = init.get_json()
    offset = 0
    while offset < len(payload):
        block = payload[offset : offset + info["chunk_size"]]
        resp = client.post(
            f"/api/upload/chunk?upload_id={info['upload_id']}&offset={offset}",
            data=block,
            content_type="application/octet-stream",
        )
        assert resp.status_code == 200, resp.data
        offset = resp.get_json()["received"]
    done = client.post("/api/upload/complete", json={"upload_id": info["upload_id"]})
    return done


def test_chunked_upload_writes_the_file(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    payload = b"0123456789" * 1000
    resp = chunked_upload(client, "\u0645\u0644\u0641.bin", payload)
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "\u0645\u0644\u0641.bin"
    with open(os.path.join(tmp_share, "\u0645\u0644\u0641.bin"), "rb") as f:
        assert f.read() == payload


def test_chunked_upload_reports_a_gap(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    init = client.post("/api/upload/init", json={"name": "a.bin", "size": 100})
    upload_id = init.get_json()["upload_id"]
    resp = client.post(
        f"/api/upload/chunk?upload_id={upload_id}&offset=10",
        data=b"x" * 10,
        content_type="application/octet-stream",
    )
    assert resp.status_code == 409
    assert resp.get_json()["received"] == 0


def test_chunked_upload_refuses_an_oversized_file(tmp_share):
    app = make_app(tmp_share, allow_upload=True, max_upload_size_mb=1)
    client = app.test_client()
    resp = client.post(
        "/api/upload/init", json={"name": "big.bin", "size": 5 * 1024 * 1024}
    )
    assert resp.status_code == 413


def test_chunked_upload_abort_removes_the_part_file(tmp_share):
    app = make_app(tmp_share, allow_upload=True)
    client = app.test_client()
    init = client.post("/api/upload/init", json={"name": "a.bin", "size": 10})
    upload_id = init.get_json()["upload_id"]
    client.post("/api/upload/abort", json={"upload_id": upload_id})
    parts = os.listdir(os.path.join(tmp_share, ".localshare-tmp", "uploads"))
    assert parts == []


def test_chunked_upload_needs_upload_enabled(tmp_share):
    client = make_app(tmp_share).test_client()
    assert (
        client.post("/api/upload/init", json={"name": "a.bin", "size": 10}).status_code
        == 403
    )


def test_api_list_returns_rows(tmp_share):
    with open(os.path.join(tmp_share, "row.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    data = make_app(tmp_share).test_client().get("/api/list").get_json()
    assert data["count"] == 1
    assert "row.txt" in data["rows"][0]


def test_watch_page_serves_a_player(tmp_share):
    with open(os.path.join(tmp_share, "movie.mp4"), "wb") as f:
        f.write(b"\x00\x00\x00\x18ftypmp42")
    resp = make_app(tmp_share).test_client().get("/watch/movie.mp4")
    assert resp.status_code == 200
    page = resp.data.decode()
    assert "<video" in page
    assert "/files/movie.mp4" in page
    assert "Download the file instead" in page


def test_watch_page_refuses_non_media(tmp_share):
    with open(os.path.join(tmp_share, "notes.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    assert make_app(tmp_share).test_client().get("/watch/notes.txt").status_code == 404


def test_subtitles_are_converted_to_vtt(tmp_share):
    with open(os.path.join(tmp_share, "movie.mp4"), "wb") as f:
        f.write(b"\x00")
    with open(os.path.join(tmp_share, "movie.srt"), "w", encoding="utf-8") as f:
        f.write("1\n00:00:01,000 --> 00:00:02,000\nhello\n")
    resp = make_app(tmp_share).test_client().get("/subtitles/movie.mp4")
    assert resp.status_code == 200
    assert resp.headers["Content-Type"].startswith("text/vtt")
    assert resp.data.startswith(b"WEBVTT")
    assert b"00:00:01.000 --> 00:00:02.000" in resp.data


def test_player_page_links_the_subtitle(tmp_share):
    with open(os.path.join(tmp_share, "movie.mp4"), "wb") as f:
        f.write(b"\x00")
    with open(os.path.join(tmp_share, "movie.srt"), "w", encoding="utf-8") as f:
        f.write("1\n00:00:01,000 --> 00:00:02,000\nhello\n")
    page = make_app(tmp_share).test_client().get("/watch/movie.mp4").data
    assert b"<track" in page


def test_media_state_round_trip(tmp_share, tmp_path_factory):
    state_dir = tmp_path_factory.mktemp("state")
    app = make_app(tmp_share, state_dir=str(state_dir))
    client = app.test_client()
    key = "movie.mp4|10|20"
    assert (
        client.post(
            "/api/media/state",
            json={
                "key": key,
                "device": "phone",
                "position": 615,
                "duration": 3600,
                "name": "movie.mp4",
            },
        ).status_code
        == 200
    )
    state = client.get(f"/api/media/state?key={key}&device=phone").get_json()
    assert state["position"] == 615
    items = client.get("/api/media/continue?device=phone").get_json()["items"]
    assert items and items[0]["key"] == key


def test_media_state_can_be_switched_off(tmp_share, tmp_path_factory):
    state_dir = tmp_path_factory.mktemp("state")
    app = make_app(tmp_share, state_dir=str(state_dir), media_sync=False)
    resp = app.test_client().post(
        "/api/media/state", json={"key": "k", "device": "d", "position": 5}
    )
    assert resp.status_code == 403


def test_continue_watching_appears_on_the_page(tmp_share, tmp_path_factory):
    state_dir = tmp_path_factory.mktemp("state")
    with open(os.path.join(tmp_share, "movie.mp4"), "wb") as f:
        f.write(b"\x00" * 10)
    app = make_app(tmp_share, state_dir=str(state_dir))
    client = app.test_client()
    key = f"movie.mp4|10|{int(os.stat(os.path.join(tmp_share, 'movie.mp4')).st_mtime)}"
    client.post(
        "/api/media/state",
        json={
            "key": key,
            "device": "phone",
            "position": 300,
            "duration": 3600,
            "name": "movie.mp4",
        },
    )
    page = client.get("/").data
    assert b"Continue watching" in page
    assert b"/watch/movie.mp4" in page


def test_device_name_is_stored_in_a_cookie(tmp_share):
    app = make_app(tmp_share)
    client = app.test_client()
    resp = client.post("/api/devices/name", json={"name": "  Ahmed's   phone "})
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Ahmed's phone"
    assert "localshare_device" in resp.headers.get("Set-Cookie", "")


def test_device_list_shows_a_named_device(tmp_share):
    app = make_app(tmp_share)
    client = app.test_client()
    client.post("/api/devices/name", json={"name": "phone"})
    data = client.get("/api/devices").get_json()
    assert data["current"] == "phone"
    assert any(item["name"] == "phone" for item in data["devices"])


def test_disconnected_device_is_refused(tmp_share):
    app = make_app(tmp_share)
    client = app.test_client()
    client.post("/api/devices/name", json={"name": "phone"})
    assert client.get("/").status_code == 200
    client.post("/api/devices/disconnect", json={"name": "phone"})
    assert client.get("/api/list").status_code == 403
    assert client.get("/").status_code == 403


def test_device_can_come_back_after_being_disconnected(tmp_share):
    app = make_app(tmp_share)
    client = app.test_client()
    client.post("/api/devices/name", json={"name": "phone"})
    client.post("/api/devices/disconnect", json={"name": "phone"})
    client.post("/api/devices/name", json={"name": "phone"})
    assert client.get("/").status_code == 200


def test_device_name_is_asked_for_on_first_visit(tmp_share):
    page = make_app(tmp_share).test_client().get("/").data
    assert b"Name this device" in page


def test_player_uses_the_named_device(tmp_share):
    with open(os.path.join(tmp_share, "movie.mp4"), "wb") as f:
        f.write(b"\x00")
    app = make_app(tmp_share)
    client = app.test_client()
    client.post("/api/devices/name", json={"name": "tv"})
    page = client.get("/watch/movie.mp4").data.decode()
    assert "var namedDevice = 'tv'" in page


def test_upload_label_uses_the_device_name(tmp_share):
    app = make_app(tmp_share, allow_upload=True, rename_upload=True)
    client = app.test_client()
    client.post("/api/devices/name", json={"name": "phone"})
    data = {"filetoupload": (io.BytesIO(b"x"), "photo.jpg")}
    client.post("/", data=data, content_type="multipart/form-data")
    names = os.listdir(tmp_share)
    assert any("from phone" in name for name in names)


def test_guest_link_serves_only_that_file(tmp_share):
    with open(os.path.join(tmp_share, "shared.txt"), "w", encoding="utf-8") as f:
        f.write("hello guest")
    with open(os.path.join(tmp_share, "private.txt"), "w", encoding="utf-8") as f:
        f.write("secret")
    app = make_app(tmp_share, password="secret")
    client = app.test_client()
    client.post("/login", data={"password": "secret"})
    token = csrf_from(client.get("/").data)
    created = client.post(
        "/api/guest-links",
        json={"path": "shared.txt", "minutes": 30},
        headers={"X-CSRF-Token": token},
    )
    assert created.status_code == 200
    url = created.get_json()["url"]

    guest = app.test_client()  # a different browser, not signed in
    page = guest.get(url)
    assert page.status_code == 200
    assert b"shared.txt" in page.data
    download = guest.get(url + "/file")
    assert download.status_code == 200
    assert download.data == b"hello guest"
    assert guest.get("/").status_code == 302
    assert guest.get("/files/private.txt").status_code == 302


def test_guest_link_expires(tmp_share):
    with open(os.path.join(tmp_share, "a.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    app = make_app(tmp_share)
    client = app.test_client()
    created = client.post(
        "/api/guest-links", json={"path": "a.txt", "minutes": 1}
    ).get_json()
    code = created["code"]
    assert client.get(f"/g/{code}").status_code == 200
    # age the link past its expiry
    app.extensions["localshare_guest_links"][code]["expires"] = 0
    assert client.get(f"/g/{code}").status_code == 404
    assert client.get(f"/g/{code}/file").status_code == 404


def test_guest_link_for_a_folder(tmp_share):
    os.makedirs(os.path.join(tmp_share, "album"))
    with open(os.path.join(tmp_share, "album", "one.jpg"), "wb") as f:
        f.write(b"\xff\xd8\xff")
    app = make_app(tmp_share)
    client = app.test_client()
    created = client.post(
        "/api/guest-links", json={"path": "album", "minutes": 10}
    ).get_json()
    page = client.get(created["url"])
    assert page.status_code == 200
    assert b"one.jpg" in page.data
    zipped = client.get(created["url"] + "/zip")
    assert zipped.status_code == 200


def test_guest_link_refuses_traversal(tmp_share):
    app = make_app(tmp_share)
    client = app.test_client()
    resp = client.post(
        "/api/guest-links", json={"path": "../etc/passwd", "minutes": 10}
    )
    assert resp.status_code == 404


def test_the_server_does_not_share_its_port_on_windows():
    """A second copy of the program must fail to bind, not quietly share."""
    from server_handler import create_wsgi_server

    class FakeApp:
        def __call__(self, environ, start_response):
            return []

    for os_name, expected in (("nt", False), ("posix", True)):
        server = create_wsgi_server(FakeApp(), "127.0.0.1", 0, os_name=os_name)
        try:
            assert server.allow_reuse_address is expected
        finally:
            server.server_close()


def test_a_busy_port_is_reported_in_words_on_every_platform():
    import errno

    from server_handler import describe_bind_error

    posix = describe_bind_error(OSError(errno.EADDRINUSE, "in use"), "127.0.0.1", 8000)
    windows = describe_bind_error(
        OSError(getattr(errno, "WSAEADDRINUSE", 10048), "in use"), "127.0.0.1", 8000
    )
    assert "already in use" in posix
    assert "already in use" in windows
