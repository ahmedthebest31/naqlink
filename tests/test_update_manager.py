"""The updater is tested against fakes; nothing here downloads or runs anything."""

import hashlib
import json
import tempfile
from pathlib import Path

import pytest

import update_manager
from update_manager import (
    UpdateError,
    Updater,
    checksums_url_for,
    compare_versions,
    describe_error,
    is_allowed_download_url,
    looks_like_installer,
    parse_checksums,
    parse_release,
    verify_checksum,
)

MANIFEST = {
    "version": "2.0.0",
    "direct_download_url": (
        "https://github.com/ahmedthebest31/localShare/releases/download/v2.0.0/localShare_Setup.exe"
    ),
    "whats_new": "Faster uploads and Arabic.",
}
INSTALLER_NAME = "localShare_Setup.exe"


def fake_installer_bytes(payload: bytes = b"fake installer body") -> bytes:
    """A tiny file that starts with the Windows program header."""
    return b"MZ" + b"\x00" * 62 + payload


class FakeResponse:
    def __init__(
        self, url, body=b"", status=200, headers=None, history=None, chunks=None
    ):
        self.url = url
        self._body = body
        self.status_code = status
        self.headers = headers or {}
        self.history = history or []
        self._chunks = chunks
        self.closed = False

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.exceptions.HTTPError(f"{self.status_code} for {self.url}")

    @property
    def content(self):
        return self._body

    def iter_content(self, chunk_size=8192):
        if self._chunks is not None:
            yield from self._chunks
            return
        for start in range(0, len(self._body), chunk_size):
            yield self._body[start : start + chunk_size]

    def close(self):
        self.closed = True


class FakeSession:
    """Answers by URL and records what was asked for."""

    def __init__(self, routes, fail_with=None):
        self.routes = routes
        self.fail_with = fail_with
        self.requested = []

    def get(self, url, **kwargs):
        self.requested.append(url)
        if self.fail_with is not None:
            raise self.fail_with
        if url not in self.routes:
            return FakeResponse(url, status=404)
        return self.routes[url]


def manifest_response(payload=MANIFEST):
    body = json.dumps(payload).encode("utf-8")
    return FakeResponse(update_manager.GITHUB_VERSION_URL, body=body)


def checksums_body(name=INSTALLER_NAME, data=None) -> bytes:
    digest = hashlib.sha256(
        data if data is not None else fake_installer_bytes()
    ).hexdigest()
    return f"{digest}  {name}\n".encode()


def make_updater(routes, **kwargs):
    session = FakeSession(routes, **kwargs)
    return Updater(session=session, timeout=(1, 1)), session


# -- version comparison -----------------------------------------------------


def test_compare_versions_greater():
    assert compare_versions("1.2.0", "1.1.9") == 1


def test_compare_versions_less():
    assert compare_versions("0.9.0", "1.0.0") == -1


def test_compare_versions_equal():
    assert compare_versions("1.0.0", "1.0.0") == 0


def test_compare_versions_different_lengths():
    assert compare_versions("1.0", "1.0.0") == 0
    assert compare_versions("1.0.1", "1.0") == 1


# -- url checks -------------------------------------------------------------


def test_github_release_urls_are_allowed():
    allowed, _ = is_allowed_download_url(MANIFEST["direct_download_url"])
    assert allowed is True
    allowed, _ = is_allowed_download_url(
        "https://objects.githubusercontent.com/github-production-release-asset/x/y"
    )
    assert allowed is True


def test_a_non_github_host_is_refused():
    allowed, reason = is_allowed_download_url(
        "https://evil.example.com/localShare_Setup.exe"
    )
    assert allowed is False
    assert "not GitHub" in reason
    with pytest.raises(UpdateError) as caught:
        parse_release(
            {**MANIFEST, "direct_download_url": "https://evil.example.com/x.exe"},
            "1.0.0",
        )
    assert caught.value.key == "msg_update_bad_host"


def test_plain_http_is_refused():
    allowed, reason = is_allowed_download_url(
        "http://github.com/ahmedthebest31/localShare/releases/download/v2.0.0/localShare_Setup.exe"
    )
    assert allowed is False
    assert reason == "not https"


def test_a_lookalike_host_is_refused():
    allowed, _ = is_allowed_download_url("https://github.com.evil.example/x.exe")
    assert allowed is False


def test_checksums_url_is_a_sibling_of_the_installer():
    assert checksums_url_for(MANIFEST["direct_download_url"]).endswith(
        "/releases/download/v2.0.0/checksums-windows.txt"
    )


# -- manifest ---------------------------------------------------------------


def test_a_newer_release_is_accepted():
    release = parse_release(MANIFEST, "1.0.0")
    assert release.version == "2.0.0"
    assert release.url == MANIFEST["direct_download_url"]


def test_a_downgrade_is_refused():
    with pytest.raises(UpdateError) as caught:
        parse_release(MANIFEST, "3.0.0")
    assert caught.value.key == "msg_update_not_newer"


def test_the_same_version_is_not_an_update():
    with pytest.raises(UpdateError) as caught:
        parse_release(MANIFEST, "2.0.0")
    assert caught.value.key == "msg_update_not_newer"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"version": "2.0.0"},
        {"version": "2.0.0", "direct_download_url": ""},
        {
            "version": "not a version",
            "direct_download_url": MANIFEST["direct_download_url"],
        },
        {"version": 2, "direct_download_url": MANIFEST["direct_download_url"]},
        {"version": "2.0.0", "direct_download_url": 5},
        {
            "version": "2.0.0",
            "direct_download_url": MANIFEST["direct_download_url"],
            "whats_new": 7,
        },
        ["not", "a", "dict"],
    ],
)
def test_a_malformed_manifest_is_refused(payload):
    with pytest.raises(UpdateError) as caught:
        parse_release(payload, "1.0.0")
    assert caught.value.key == "msg_update_manifest_invalid"


def test_broken_json_is_a_manifest_error():
    updater, _ = make_updater(
        {
            update_manager.GITHUB_VERSION_URL: FakeResponse(
                update_manager.GITHUB_VERSION_URL, body=b"{oops"
            )
        }
    )
    with pytest.raises(UpdateError) as caught:
        updater.check("1.0.0")
    assert caught.value.key == "msg_update_manifest_invalid"


def test_a_network_failure_is_reported_not_raised_raw():
    import requests

    updater, _ = make_updater(
        {}, fail_with=requests.exceptions.ConnectionError("no route")
    )
    with pytest.raises(UpdateError) as caught:
        updater.check("1.0.0")
    assert caught.value.key == "msg_update_network"


def test_a_timeout_is_its_own_message():
    import requests

    updater, _ = make_updater({}, fail_with=requests.exceptions.Timeout("slow"))
    with pytest.raises(UpdateError) as caught:
        updater.check("1.0.0")
    assert caught.value.key == "msg_update_timeout"


def test_check_returns_none_when_the_published_version_is_not_newer():
    updater, _ = make_updater(
        {
            update_manager.GITHUB_VERSION_URL: manifest_response(
                {**MANIFEST, "version": "1.0.0"}
            )
        }
    )
    assert updater.check("1.0.0") is None


# -- checksums --------------------------------------------------------------


def test_checksums_are_parsed_in_both_formats():
    digest = "a" * 64
    parsed = parse_checksums(
        f"{digest}  file.exe\n{digest.upper()} *other.exe\n# comment\nnonsense\n"
    )
    assert parsed["file.exe"] == digest
    assert parsed["other.exe"] == digest
    assert len(parsed) == 2


def test_a_matching_checksum_passes(tmp_path):
    path = tmp_path / INSTALLER_NAME
    data = fake_installer_bytes()
    path.write_bytes(data)
    verify_checksum(
        path, parse_checksums(checksums_body(data=data).decode()), INSTALLER_NAME
    )


def test_a_mismatched_checksum_is_refused(tmp_path):
    path = tmp_path / INSTALLER_NAME
    path.write_bytes(fake_installer_bytes(b"tampered"))
    with pytest.raises(UpdateError) as caught:
        verify_checksum(
            path, parse_checksums(checksums_body().decode()), INSTALLER_NAME
        )
    assert caught.value.key == "msg_update_checksum_mismatch"


def test_a_missing_checksum_entry_is_refused(tmp_path):
    path = tmp_path / INSTALLER_NAME
    path.write_bytes(fake_installer_bytes())
    with pytest.raises(UpdateError) as caught:
        verify_checksum(
            path,
            parse_checksums(checksums_body(name="something-else.exe").decode()),
            INSTALLER_NAME,
        )
    assert caught.value.key == "msg_update_checksum_missing"


def test_an_empty_checksum_file_is_refused(tmp_path):
    path = tmp_path / INSTALLER_NAME
    path.write_bytes(fake_installer_bytes())
    with pytest.raises(UpdateError) as caught:
        verify_checksum(path, {}, INSTALLER_NAME)
    assert caught.value.key == "msg_update_checksum_missing"


# -- the whole download -----------------------------------------------------


def release_routes(body=None, checksums=None, declared=None):
    data = body if body is not None else fake_installer_bytes()
    headers = {"content-length": str(declared if declared is not None else len(data))}
    return {
        MANIFEST["direct_download_url"]: FakeResponse(
            MANIFEST["direct_download_url"], body=data, headers=headers
        ),
        checksums_url_for(MANIFEST["direct_download_url"]): FakeResponse(
            checksums_url_for(MANIFEST["direct_download_url"]),
            body=checksums if checksums is not None else checksums_body(data=data),
        ),
    }


def test_a_verified_download_is_returned(tmp_path):
    updater, _ = make_updater(release_routes())
    release = parse_release(MANIFEST, "1.0.0")
    seen = []
    path = updater.download(release, dest_dir=tmp_path, progress=seen.append)
    assert path.exists()
    assert path.read_bytes() == fake_installer_bytes()
    assert seen[-1] == 100
    assert not (tmp_path / (INSTALLER_NAME + ".part")).exists()


def test_a_tampered_download_is_deleted_and_refused(tmp_path):
    updater, _ = make_updater(
        release_routes(checksums=checksums_body(data=b"other bytes"))
    )
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_checksum_mismatch"
    assert not (tmp_path / INSTALLER_NAME).exists()


def test_a_missing_checksums_file_stops_the_download(tmp_path):
    routes = release_routes()
    del routes[checksums_url_for(MANIFEST["direct_download_url"])]
    updater, _ = make_updater(routes)
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_checksum_missing"
    assert not (tmp_path / INSTALLER_NAME).exists()


def test_a_truncated_download_is_thrown_away(tmp_path):
    updater, _ = make_updater(release_routes(declared=5000))
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_truncated"
    assert not (tmp_path / INSTALLER_NAME).exists()
    assert not (tmp_path / (INSTALLER_NAME + ".part")).exists()


def test_a_file_that_is_not_a_windows_program_is_refused(tmp_path):
    body = b"<html>not an installer</html>"
    updater, _ = make_updater(
        release_routes(body=body, checksums=checksums_body(data=body))
    )
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_not_installer"


def test_a_redirect_off_github_is_refused(tmp_path):
    routes = release_routes()
    routes[MANIFEST["direct_download_url"]] = FakeResponse(
        "https://evil.example.com/localShare_Setup.exe",
        body=fake_installer_bytes(),
        history=[FakeResponse(MANIFEST["direct_download_url"])],
    )
    updater, _ = make_updater(routes)
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_bad_host"


def test_an_oversized_download_is_refused_before_it_is_written(tmp_path):
    routes = release_routes(declared=10**9)
    updater, _ = make_updater(routes)
    updater.max_bytes = 1024
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_too_large"


def test_a_network_failure_during_download_is_a_message(tmp_path):
    import requests

    updater, _ = make_updater({}, fail_with=requests.exceptions.ConnectionError("gone"))
    release = parse_release(MANIFEST, "1.0.0")
    with pytest.raises(UpdateError) as caught:
        updater.download(release, dest_dir=tmp_path)
    assert caught.value.key == "msg_update_network"


# -- installer sanity -------------------------------------------------------


def test_a_plausible_installer_is_accepted(tmp_path):
    path = tmp_path / INSTALLER_NAME
    path.write_bytes(fake_installer_bytes())
    assert looks_like_installer(path) == (True, "")


def test_an_empty_file_is_refused(tmp_path):
    path = tmp_path / INSTALLER_NAME
    path.write_bytes(b"")
    assert looks_like_installer(path)[0] is False


def test_a_wrong_extension_is_refused(tmp_path):
    path = tmp_path / "installer.zip"
    path.write_bytes(fake_installer_bytes())
    ok, reason = looks_like_installer(path)
    assert ok is False
    assert "extension" in reason


# -- messages ---------------------------------------------------------------


def test_every_refusal_has_a_readable_message():
    keys = [
        "msg_update_manifest_invalid",
        "msg_update_not_newer",
        "msg_update_bad_host",
        "msg_update_checksum_missing",
        "msg_update_checksum_mismatch",
        "msg_update_not_installer",
        "msg_update_truncated",
        "msg_update_too_large",
        "msg_update_timeout",
        "msg_update_network",
    ]
    for key in keys:
        message = describe_error(
            lambda name, *args: name,
            UpdateError(key, reason="x", version="2", current="1", detail="d"),
        )
        assert message and key not in message


def test_a_translated_message_is_used_when_present():
    translations = {
        "msg_update_checksum_mismatch": "لا يطابق الملف بصمة النشر، لذلك لم يُشغَّل."
    }
    message = describe_error(
        lambda key, *args: translations.get(key, key),
        UpdateError("msg_update_checksum_mismatch"),
    )
    assert message == translations["msg_update_checksum_mismatch"]


def test_the_release_page_is_the_latest_release():
    assert update_manager.RELEASE_PAGE_URL.endswith("/releases/latest")


# -- the Qt threads never leak a traceback ----------------------------------


class FakeUpdater:
    def __init__(self, release=None, error=None):
        self.release = release
        self.error = error

    def check(self, current_version, language="en"):
        if self.error:
            raise self.error
        return self.release

    def download(self, release, dest_dir=None, progress=None):
        if self.error:
            raise self.error
        return Path(tempfile.gettempdir()) / "fake-installer.exe"


def test_the_checker_reports_a_failure_instead_of_crashing(qapp):
    from update_manager import VersionChecker

    checker = VersionChecker(
        "1.0.0", FakeUpdater(error=UpdateError("msg_update_network", detail="x"))
    )
    seen = []
    checker.failed.connect(seen.append)
    checker.run()
    assert seen == ["msg_update_network"]
    assert checker.error_detail.key == "msg_update_network"


def test_the_checker_reports_an_unexpected_exception_as_a_message(qapp):
    from update_manager import VersionChecker

    checker = VersionChecker("1.0.0", FakeUpdater(error=RuntimeError("boom")))
    seen = []
    checker.failed.connect(seen.append)
    checker.run()
    assert seen == ["msg_update_network"]
    assert "boom" in checker.error_detail.params["detail"]


def test_the_checker_emits_the_release_when_there_is_one(qapp):
    from update_manager import VersionChecker

    release = parse_release(MANIFEST, "1.0.0")
    checker = VersionChecker("1.0.0", FakeUpdater(release=release))
    seen = []
    checker.update_available.connect(seen.append)
    checker.run()
    assert seen and seen[0].version == "2.0.0"


def test_the_checker_says_nothing_new_when_there_is_nothing(qapp):
    from update_manager import VersionChecker

    checker = VersionChecker("1.0.0", FakeUpdater(release=None))
    seen = []
    checker.no_update.connect(lambda: seen.append("none"))
    checker.run()
    assert seen == ["none"]


def test_the_downloader_reports_a_refusal_instead_of_crashing(qapp):
    from update_manager import Downloader

    release = parse_release(MANIFEST, "1.0.0")
    downloader = Downloader(
        release, FakeUpdater(error=UpdateError("msg_update_checksum_mismatch"))
    )
    seen = []
    downloader.failed.connect(seen.append)
    downloader.run()
    assert seen == ["msg_update_checksum_mismatch"]
