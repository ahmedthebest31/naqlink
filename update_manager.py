# update_manager.py
"""Check for, fetch and verify a new version, then hand it to Windows to install.

The update information comes from GitHub, so this module treats it as untrusted
input: the manifest must have the right shape, the version must really be newer,
the download link must be https on a GitHub release host, the file must look
like a Windows installer, and its SHA-256 must match the checksum published with
the same release before anything is run.

The limit of that, stated plainly: version.json and the checksum file are
published from the same repository. This protects against a corrupted or
hijacked download, not against the repository itself being taken over.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from PySide6.QtCore import QCoreApplication, QObject, Qt, QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

GITHUB_VERSION_URL = (
    "https://raw.githubusercontent.com/ahmedthebest31/naqlink/main/version.json"
)
RELEASE_PAGE_URL = "https://github.com/ahmedthebest31/naqlink/releases/latest"

# Only these hosts may serve an update. GitHub's release assets redirect to its
# object storage, so those hosts are allowed for the redirect and no other.
ALLOWED_DOWNLOAD_HOSTS = frozenset(
    {
        "github.com",
        "www.github.com",
        "objects.githubusercontent.com",
        "github-releases.githubusercontent.com",
        "release-assets.githubusercontent.com",
    }
)
CHECKSUMS_FILENAME = "checksums-windows-x64.txt"
MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024
USER_AGENT = "naqlink-updater"
VERSION_PATTERN = re.compile(r"^\d+(\.\d+)*$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
PE_MAGIC = b"MZ"


class UpdateError(Exception):
    """A refusal or a failure with a message the window can show."""

    def __init__(self, key: str, **params: Any) -> None:
        super().__init__(key)
        self.key = key
        self.params = params


@dataclass(frozen=True)
class Release:
    """A published version that is safe to offer."""

    version: str
    url: str
    whats_new: str


def _tr(tr_func: Callable, key: str, fallback: str, *args) -> str:
    """Return a translated string with a fallback when the key is missing."""
    text = tr_func(key, *args)
    if not text or text == key:
        return fallback
    return text


def _version_tuple(text: str) -> tuple[int, ...]:
    parts = [int(part) for part in str(text).strip().split(".") if part.isdigit()]
    return tuple(parts) or (0,)


def compare_versions(v1: str, v2: str) -> int:
    """Compare dotted version strings numerically. Returns 1, -1, or 0."""
    p1 = list(_version_tuple(v1))
    p2 = list(_version_tuple(v2))
    length = max(len(p1), len(p2))
    p1.extend([0] * (length - len(p1)))
    p2.extend([0] * (length - len(p2)))
    if p1 > p2:
        return 1
    if p1 < p2:
        return -1
    return 0


def is_allowed_download_url(url: str) -> tuple[bool, str]:
    """Only https on a GitHub release host may be downloaded from."""
    if not url or not isinstance(url, str):
        return False, "empty"
    from urllib.parse import urlsplit

    parts = urlsplit(url.strip())
    if parts.scheme != "https":
        return False, "not https"
    host = (parts.hostname or "").lower()
    if host not in ALLOWED_DOWNLOAD_HOSTS:
        return False, f"host {host or 'unknown'} is not GitHub"
    return True, ""


def checksums_url_for(download_url: str) -> str:
    """The checksum file sits next to the installer in the same release."""
    base, _, _ = download_url.rstrip("/").rpartition("/")
    return f"{base}/{CHECKSUMS_FILENAME}"


def parse_checksums(text: str) -> dict[str, str]:
    """Read a sha256sum-style file into {file name: hash}."""
    found: dict[str, str] = {}
    for line in str(text).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+)$", line)
        if not match:
            continue
        digest, name = match.group(1).lower(), match.group(2).strip()
        found[Path(name).name] = digest
    return found


def parse_release(payload: Any, current_version: str, language: str = "en") -> Release:
    """Validate the manifest and return the release, or raise UpdateError."""
    if not isinstance(payload, dict):
        raise UpdateError("msg_update_manifest_invalid")
    version = payload.get("version")
    url = payload.get("direct_download_url")
    whats_new = payload.get("whats_new", "")
    if not isinstance(version, str) or not VERSION_PATTERN.match(version.strip()):
        raise UpdateError("msg_update_manifest_invalid")
    if not isinstance(url, str) or not url.strip():
        raise UpdateError("msg_update_manifest_invalid")
    if not isinstance(whats_new, (str, dict)):
        raise UpdateError("msg_update_manifest_invalid")
    version = version.strip()
    if compare_versions(version, current_version) <= 0:
        # Older and equal are both refused: an update never moves backwards.
        raise UpdateError(
            "msg_update_not_newer", version=version, current=current_version
        )
    allowed, reason = is_allowed_download_url(url)
    if not allowed:
        raise UpdateError("msg_update_bad_host", reason=reason, url=url)
    if isinstance(whats_new, dict):
        chosen = whats_new.get(language) or whats_new.get("en")
        if chosen is None and whats_new:
            chosen = next(iter(whats_new.values()))
        whats_new = str(chosen or "")
    return Release(version=version, url=url.strip(), whats_new=str(whats_new))


def looks_like_installer(path: Path) -> tuple[bool, str]:
    """Cheap sanity checks before a file is allowed to run."""
    try:
        size = path.stat().st_size
    except OSError:
        return False, "missing"
    if size <= 0:
        return False, "empty"
    if path.suffix.lower() not in {".exe", ".msi"}:
        return False, "wrong extension"
    try:
        with open(path, "rb") as handle:
            head = handle.read(2)
    except OSError:
        return False, "unreadable"
    if head != PE_MAGIC:
        return False, "not a Windows program"
    return True, ""


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 256), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_checksum(
    path: Path, checksums: dict[str, str], filename: str | None = None
) -> str:
    """Compare the file with the published checksum, or raise UpdateError."""
    if not checksums:
        raise UpdateError("msg_update_checksum_missing")
    name = Path(filename or path.name).name
    expected = checksums.get(name)
    if not expected:
        raise UpdateError("msg_update_checksum_missing", file=name)
    actual = sha256_of(path)
    if actual != expected:
        raise UpdateError("msg_update_checksum_mismatch", file=name)
    return actual


class Updater:
    """The network side, with no Qt in it, so it can be tested with fakes."""

    def __init__(
        self,
        manifest_url: str = GITHUB_VERSION_URL,
        session: Any | None = None,
        timeout: tuple[float, float] = (10, 30),
        max_bytes: int = MAX_DOWNLOAD_BYTES,
    ) -> None:
        self.manifest_url = manifest_url
        self.session = session or requests.Session()
        self.timeout = timeout
        self.max_bytes = max_bytes

    # -- manifest -----------------------------------------------------------
    def fetch_manifest(self) -> dict:
        try:
            response = self.session.get(
                self.manifest_url,
                timeout=self.timeout,
                headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"},
            )
            response.raise_for_status()
            return json.loads(response.content.decode("utf-8", "replace"))
        except UpdateError:
            raise
        except requests.exceptions.Timeout as error:
            raise UpdateError("msg_update_timeout", detail=str(error)) from error
        except requests.exceptions.RequestException as error:
            raise UpdateError("msg_update_network", detail=str(error)) from error
        except (ValueError, UnicodeDecodeError) as error:
            raise UpdateError("msg_update_manifest_invalid") from error

    def check(self, current_version: str, language: str = "en") -> Release | None:
        """Return the release to offer, or None when there is nothing newer."""
        payload = self.fetch_manifest()
        try:
            return parse_release(payload, current_version, language)
        except UpdateError as error:
            if error.key == "msg_update_not_newer":
                return None
            raise

    # -- download -----------------------------------------------------------
    def _open_stream(self, url: str):
        allowed, reason = is_allowed_download_url(url)
        if not allowed:
            raise UpdateError("msg_update_bad_host", reason=reason, url=url)
        try:
            response = self.session.get(
                url,
                stream=True,
                timeout=self.timeout,
                headers={"User-Agent": USER_AGENT},
                allow_redirects=True,
            )
            response.raise_for_status()
        except requests.exceptions.Timeout as error:
            raise UpdateError("msg_update_timeout", detail=str(error)) from error
        except requests.exceptions.RequestException as error:
            raise UpdateError("msg_update_network", detail=str(error)) from error
        # Every hop, including the redirect to object storage, must stay on GitHub.
        for hop in list(getattr(response, "history", []) or []) + [response]:
            final_url = getattr(hop, "url", "") or ""
            allowed, reason = is_allowed_download_url(final_url)
            if not allowed:
                response.close()
                raise UpdateError("msg_update_bad_host", reason=reason, url=final_url)
        declared = int(response.headers.get("content-length", 0) or 0)
        if declared > self.max_bytes:
            response.close()
            raise UpdateError("msg_update_too_large")
        return response, declared

    def fetch_text(self, url: str, not_found_key: str = "msg_update_network") -> str:
        try:
            response, _ = self._open_stream(url)
        except UpdateError as error:
            if error.key == "msg_update_network" and "404" in str(error.params.get("detail", "")):
                raise UpdateError(not_found_key) from error
            raise
        try:
            chunks = []
            size = 0
            for chunk in response.iter_content(chunk_size=8192):
                if not chunk:
                    continue
                size += len(chunk)
                if size > 1024 * 1024:
                    raise UpdateError("msg_update_checksum_missing")
                chunks.append(chunk)
            return b"".join(chunks).decode("utf-8", "replace")
        except requests.exceptions.RequestException as error:
            raise UpdateError("msg_update_network", detail=str(error)) from error
        finally:
            response.close()

    def download(
        self,
        release: Release,
        dest_dir: Path | None = None,
        progress: Callable[[int], None] | None = None,
    ) -> Path:
        """Download, sanity check and checksum the installer. Nothing runs here."""
        dest_dir = Path(dest_dir or tempfile.gettempdir())
        dest_dir.mkdir(parents=True, exist_ok=True)
        filename = Path(release.url.split("?")[0]).name or "naqlink-windows-x64-setup.exe"
        target = dest_dir / filename
        partial = target.with_suffix(target.suffix + ".part")

        response, declared = self._open_stream(release.url)
        downloaded = 0
        try:
            with open(partial, "wb") as handle:
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if not chunk:
                        continue
                    downloaded += len(chunk)
                    if downloaded > self.max_bytes:
                        raise UpdateError("msg_update_too_large")
                    handle.write(chunk)
                    if progress and declared > 0:
                        progress(min(100, int(downloaded * 100 / declared)))
        except requests.exceptions.RequestException as error:
            partial.unlink(missing_ok=True)
            raise UpdateError("msg_update_network", detail=str(error)) from error
        except UpdateError:
            partial.unlink(missing_ok=True)
            raise
        finally:
            response.close()

        if declared and downloaded < declared:
            partial.unlink(missing_ok=True)
            raise UpdateError("msg_update_truncated", got=downloaded, expected=declared)

        partial.replace(target)
        plausible, reason = looks_like_installer(target)
        if not plausible:
            target.unlink(missing_ok=True)
            raise UpdateError("msg_update_not_installer", reason=reason)

        try:
            checksums_text = self.fetch_text(
                checksums_url_for(release.url), not_found_key="msg_update_checksum_missing"
            )
            verify_checksum(target, parse_checksums(checksums_text), filename)
        except UpdateError:
            # A file that could not be checked is not left where it could be run.
            target.unlink(missing_ok=True)
            raise
        if progress:
            progress(100)
        return target


# --- Qt layer --------------------------------------------------------------


def describe_error(tr_func: Callable, error: UpdateError) -> str:
    """Turn an UpdateError into a sentence in the user's language.

    A translation is used when the language file has one; it states the same
    fact without the technical detail, which stays in the English fallback so a
    bug report can carry it.
    """
    fallbacks = {
        "msg_update_manifest_invalid": (
            "The update information published on GitHub could not be read, so nothing was changed."
        ),
        "msg_update_not_newer": (
            f"The published version ({error.params.get('version', '?')}) is not newer than the "
            f"one you have ({error.params.get('current', '?')})."
        ),
        "msg_update_bad_host": (
            "The update link does not point at a GitHub release, so it was not used: "
            f"{error.params.get('reason', 'unknown')}."
        ),
        "msg_update_checksum_missing": (
            "The release publishes no checksum for this file, so the download was not run."
        ),
        "msg_update_checksum_mismatch": (
            "The downloaded file does not match the checksum published with the release, so it "
            "was not run. Download it yourself from the release page if you trust it."
        ),
        "msg_update_not_installer": (
            "The downloaded file is not a Windows installer, so it was not run."
        ),
        "msg_update_truncated": (
            "The download stopped before it finished, so it was thrown away. Try again."
        ),
        "msg_update_too_large": "The download is larger than this program will accept.",
        "msg_update_timeout": f"GitHub did not answer in time: {error.params.get('detail', '')}",
        "msg_update_network": f"Could not reach GitHub: {error.params.get('detail', '')}",
    }
    fallback = fallbacks.get(error.key, "The update could not be completed.")
    try:
        return _tr(tr_func, error.key, fallback)
    except IndexError, KeyError, TypeError:
        return fallback


class VersionChecker(QThread):
    update_available = Signal(object)
    no_update = Signal()
    failed = Signal(str)

    def __init__(
        self,
        current_version: str,
        updater: Updater | None = None,
        language: str = "en",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.current_version = current_version
        self.updater = updater or Updater()
        self.language = language
        self.error_detail: UpdateError | None = None

    def run(self) -> None:
        try:
            release = self.updater.check(self.current_version, self.language)
        except UpdateError as error:
            self.failed.emit(error.key)
            self.error_detail = error
            return
        except Exception as error:  # never let a traceback reach the window
            self.error_detail = UpdateError("msg_update_network", detail=str(error))
            self.failed.emit(self.error_detail.key)
            return
        if release is None:
            self.no_update.emit()
        else:
            self.update_available.emit(release)


class Downloader(QThread):
    progress = Signal(int)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(
        self, release: Release, updater: Updater | None = None, parent=None
    ) -> None:
        super().__init__(parent)
        self.release = release
        self.updater = updater or Updater()
        self.error_detail: UpdateError | None = None

    def run(self) -> None:
        try:
            path = self.updater.download(self.release, progress=self.progress.emit)
        except UpdateError as error:
            self.error_detail = error
            self.failed.emit(error.key)
            return
        except Exception as error:  # never let a traceback reach the window
            self.error_detail = UpdateError("msg_update_network", detail=str(error))
            self.failed.emit(self.error_detail.key)
            return
        self.finished.emit(str(path))


class UpdateDialog(QDialog):
    def __init__(
        self,
        new_version: str,
        whats_new: str,
        tr_func: Callable,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.tr_func = tr_func
        self.setWindowTitle(
            _tr(tr_func, "dialog_title_update_available", "Update Available")
        )
        self.setMinimumSize(450, 350)
        self.setAccessibleName(
            _tr(tr_func, "dialog_title_update_available", "Update Available")
        )

        layout = QVBoxLayout(self)
        title_label = QLabel(
            f"<b>{_tr(tr_func, 'dialog_title_update_available', 'Update Available')} - v{new_version}</b>"
        )
        title_label.setAccessibleName(f"New version {new_version} available")
        layout.addWidget(title_label)
        layout.addWidget(
            QLabel(f"<b>{_tr(tr_func, 'whats_new_title', 'Whats New')}:</b>")
        )

        self.text_area = QPlainTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setPlainText(whats_new)
        self.text_area.setAccessibleName(_tr(tr_func, "whats_new_title", "Whats New"))
        layout.addWidget(self.text_area)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_skip = QPushButton(
            _tr(tr_func, "button_skip_version", "Skip This Version")
        )
        self.btn_remind = QPushButton(
            _tr(tr_func, "button_remind_later", "Remind Me Later")
        )
        self.btn_update = QPushButton(_tr(tr_func, "button_update_now", "Update Now"))
        self.btn_update.setStyleSheet("font-weight: bold;")
        for button in (self.btn_skip, self.btn_remind, self.btn_update):
            btn_layout.addWidget(button)
        layout.addLayout(btn_layout)
        self.btn_skip.clicked.connect(self.reject_skip)
        self.btn_remind.clicked.connect(self.reject_remind)
        self.btn_update.clicked.connect(self.accept_update)
        self.action: str = "remind"

    def reject_skip(self) -> None:
        self.action = "skip"
        self.reject()

    def reject_remind(self) -> None:
        self.action = "remind"
        self.reject()

    def accept_update(self) -> None:
        self.action = "update"
        self.accept()


class UpdateManager(QObject):
    """What the window talks to: a check, a download, and honest messages."""

    def __init__(
        self,
        parent_widget: QWidget,
        tr_func: Callable,
        load_config: Callable,
        save_config: Callable,
        current_version: str,
        updater: Updater | None = None,
    ) -> None:
        super().__init__(parent_widget)
        self.parent_widget = parent_widget
        self.tr = tr_func
        self.load_config = load_config
        self.save_config = save_config
        self.current_version = current_version
        self.updater = updater or Updater()
        self.silent = False
        self.progress_dialog: QProgressDialog | None = None
        self.checker_thread: VersionChecker | None = None
        self.downloader_thread: Downloader | None = None
        self.last_release: Release | None = None

    # -- checking -----------------------------------------------------------
    def check_for_updates(self, silent: bool = True) -> None:
        self.silent = silent
        if sys.platform != "win32":
            if not silent:
                QMessageBox.information(
                    self.parent_widget,
                    _tr(self.tr, "dialog_title_no_update", "No Update"),
                    _tr(
                        self.tr,
                        "msg_updates_windows_only",
                        "Automatic updates are available on Windows only. "
                        "Download the latest release from the release page.",
                    ),
                )
            return
        if not silent:
            self.progress_dialog = QProgressDialog(
                _tr(self.tr, "checking_updates", "Checking for updates..."),
                "",
                0,
                0,
                self.parent_widget,
            )
            self.progress_dialog.setWindowTitle(_tr(self.tr, "app_name", "naqlink"))
            self.progress_dialog.setCancelButton(None)
            self.progress_dialog.setModal(True)
            self.progress_dialog.show()
        language = getattr(self.load_config(), "language", "en")
        self.checker_thread = VersionChecker(
            self.current_version, self.updater, language, self
        )
        self.checker_thread.update_available.connect(self._on_update_available)
        self.checker_thread.no_update.connect(self._on_no_update)
        self.checker_thread.failed.connect(self._on_check_failed)
        self.checker_thread.finished.connect(self._cleanup_progress)
        self.checker_thread.start()

    def _cleanup_progress(self) -> None:
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None

    def _on_update_available(self, release: Release) -> None:
        self.last_release = release
        config = self.load_config()
        if self.silent and getattr(config, "skipped_version", None) == release.version:
            return
        whats_new = release.whats_new
        if not whats_new:
            whats_new = _tr(self.tr, "msg_no_new_features", "No new features listed.")
        dialog = UpdateDialog(release.version, whats_new, self.tr, self.parent_widget)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.action == "update":
            self._start_download(release)
        elif dialog.action == "skip":
            config.skipped_version = release.version
            self.save_config(config)

    def _on_no_update(self) -> None:
        if not self.silent:
            QMessageBox.information(
                self.parent_widget,
                _tr(self.tr, "dialog_title_no_update", "No Update"),
                _tr(self.tr, "msg_no_update", "You are using the latest version."),
            )

    def _on_check_failed(self, _key: str) -> None:
        error = getattr(self.checker_thread, "error_detail", None) or UpdateError(_key)
        if not self.silent:
            self._report_error(
                describe_error(self.tr, error), retry=self.check_for_updates
            )

    # -- downloading --------------------------------------------------------
    def _start_download(self, release: Release) -> None:
        self.progress_dialog = QProgressDialog(
            _tr(self.tr, "downloading_update_label", "Downloading update..."),
            _tr(self.tr, "button_cancel", "Cancel"),
            0,
            100,
            self.parent_widget,
        )
        self.progress_dialog.setWindowTitle(
            _tr(self.tr, "downloading_update_title", "Downloading Update")
        )
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setAutoClose(True)
        self.progress_dialog.setAutoReset(True)

        self.downloader_thread = Downloader(release, self.updater, self)
        self.progress_dialog.canceled.connect(self.downloader_thread.terminate)
        self.downloader_thread.progress.connect(self.progress_dialog.setValue)
        self.downloader_thread.finished.connect(self._on_download_finished)
        self.downloader_thread.failed.connect(self._on_download_failed)
        self.downloader_thread.start()
        self.progress_dialog.show()

    def _on_download_finished(self, file_path: str) -> None:
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        plausible, reason = looks_like_installer(Path(file_path))
        if not plausible:
            self._report_error(
                describe_error(
                    self.tr, UpdateError("msg_update_not_installer", reason=reason)
                ),
                retry=lambda: (
                    self._start_download(self.last_release)
                    if self.last_release
                    else None
                ),
            )
            return
        try:
            subprocess.Popen([file_path, "/VERYSILENT", "/SUPPRESSMSGBOXES"])
        except OSError as error:
            self._report_error(
                _tr(
                    self.tr,
                    "msg_update_launch_failed",
                    "Could not start the installer: {0}",
                ).replace("{0}", str(error)),
                retry=lambda: (
                    self._start_download(self.last_release)
                    if self.last_release
                    else None
                ),
            )
            return
        QCoreApplication.quit()

    def _on_download_failed(self, key: str) -> None:
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        error = getattr(self.downloader_thread, "error_detail", None) or UpdateError(
            key
        )
        release = self.last_release
        self._report_error(
            describe_error(self.tr, error),
            retry=(lambda: self._start_download(release)) if release else None,
        )

    def _report_error(self, message: str, retry: Callable | None = None) -> None:
        """One place for a failure: the reason, a way to retry, and the release page."""
        box = QMessageBox(self.parent_widget)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(_tr(self.tr, "dialog_title_error", "Error"))
        box.setText(message)
        retry_button = None
        if retry is not None:
            retry_button = box.addButton(
                _tr(self.tr, "button_retry", "Try again"),
                QMessageBox.ButtonRole.AcceptRole,
            )
        page_button = box.addButton(
            _tr(self.tr, "button_open_release_page", "Open the release page"),
            QMessageBox.ButtonRole.ActionRole,
        )
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        clicked = box.clickedButton()
        if retry_button is not None and clicked is retry_button:
            retry()
        elif clicked is page_button:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices

            QDesktopServices.openUrl(QUrl(RELEASE_PAGE_URL))
