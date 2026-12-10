"""The LAN file server: a Flask app factory plus the thread that runs it."""

from __future__ import annotations

import errno
import functools
import mimetypes
import os
import re
import secrets
import socket
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote

from flask import (
    Flask,
    Response,
    abort,
    g,
    jsonify,
    redirect,
    render_template_string,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from markupsafe import escape
from PySide6.QtCore import QObject, Signal
from werkzeug.serving import WSGIRequestHandler

from network import get_local_ip, probe_bind
from security import (
    FILE_CSP,
    LoginThrottle,
    apply_security_headers,
    csrf_token_is_valid,
    ensure_csrf_token,
    hash_password,
    verify_password,
)
from storage import (
    UnsafePath,
    build_zip,
    free_space,
    human_size,
    human_time,
    list_directory,
    path_is_hidden,
    remove_entry,
    rename_entry,
    reserve_path,
    resolve_within,
    sanitize_filename,
    temp_dir,
)
from subtitles import find_sidecar, load_track
from watch_state import WatchStore
from web_strings import file_count, translate
from web_template import (
    GUEST_TEMPLATE,
    HTML_TEMPLATE,
    LOGIN_TEMPLATE,
    PLAYER_TEMPLATE,
    ROW_TEMPLATE,
)

SESSION_HOURS = 12
SERVER_NAME = "naqlink"


class WorkerSignals(QObject):
    server_started = Signal(str, int)
    log_message = Signal(str)
    server_stopped = Signal()


class NullSignals:
    """Stand-in for WorkerSignals so the app can run without the GUI (tests)."""

    class _Signal:
        def emit(self, *args) -> None:
            return None

    def __init__(self) -> None:
        self.server_started = self._Signal()
        self.log_message = self._Signal()
        self.server_stopped = self._Signal()


DEVICE_COOKIE = "naqlink_device"
DEVICE_NAME_MAX = 40


class DeviceRegistry:
    """Which devices are connected, so the window can list them and disconnect one."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._devices: dict[str, dict] = {}
        self._blocked: set[str] = set()

    def touch(self, name: str, address: str) -> None:
        if not name:
            return
        with self._lock:
            entry = self._devices.setdefault(name, {"name": name, "address": address})
            entry["address"] = address
            entry["last_seen"] = time.time()

    def is_blocked(self, name: str) -> bool:
        with self._lock:
            return name in self._blocked

    def disconnect(self, name: str) -> None:
        with self._lock:
            self._devices.pop(name, None)
            self._blocked.add(name)

    def allow(self, name: str) -> None:
        with self._lock:
            self._blocked.discard(name)

    def snapshot(self) -> list[dict]:
        with self._lock:
            return sorted(
                self._devices.values(),
                key=lambda item: item.get("last_seen", 0),
                reverse=True,
            )


def clean_device_name(raw: str) -> str:
    """Trim a device name to something printable and short."""
    text = "".join(character for character in str(raw or "") if character.isprintable())
    return " ".join(text.split())[:DEVICE_NAME_MAX]


@dataclass
class ServerSettings:
    """Everything the server needs to know, independent of the GUI."""

    port: int = 8000
    share_path: str = ""
    bind_address: str = "0.0.0.0"
    password: str | None = None
    password_hash: str | None = None
    allow_upload: bool = False
    rename_upload: bool = False
    max_upload_size_mb: int = 1024
    show_hidden: bool = False
    allow_delete: bool = False
    use_tls: bool = False
    cert_dir: str | None = None
    state_dir: str | None = None
    media_sync: bool = True
    idle_timeout_minutes: float = 30
    use_mdns: bool = True
    language: str = "en"
    device_registry: object | None = None


# Types a browser may render in place: media needs to stream, PDFs need the
# viewer, plain text is inert with nosniff.
INLINE_EXTENSIONS = frozenset(
    {
        "png",
        "jpg",
        "jpeg",
        "gif",
        "webp",
        "bmp",
        "avif",
        "ico",
        "mp4",
        "webm",
        "ogv",
        "m4v",
        "mov",
        "mp3",
        "wav",
        "ogg",
        "oga",
        "m4a",
        "aac",
        "flac",
        "opus",
        "pdf",
        "txt",
        "log",
        "csv",
        "md",
    }
)


def is_inline_safe(filename: str) -> bool:
    """True when the file may be shown in place instead of downloaded."""
    extension = os.path.splitext(filename)[1].lower().lstrip(".")
    return extension in INLINE_EXTENSIONS


ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Drop the colour escapes werkzeug wraps around its status codes.

    The activity log is shown in the window and read aloud by a screen reader,
    which spells out every escape sequence as characters, so the escapes never
    reach it.
    """
    return ANSI_ESCAPE.sub("", text)


def make_request_handler(log: Callable[[str], None]):
    """Build a werkzeug request handler that hides its identity.

    The default handler advertises 'Werkzeug/3.1.5 Python/3.14.10' on every
    response, which tells a stranger on the network exactly what to try.
    """

    class Handler(WSGIRequestHandler):
        def version_string(self) -> str:
            return SERVER_NAME

        def log(self, type, message, *args) -> None:
            text = message % args if args else message
            log(f"[Server] {strip_ansi(text)}")

        def log_message(self, format, *args) -> None:
            text = format % args if args else format
            log(f"[Server] {strip_ansi(text)}")

    return Handler


# The Windows socket error numbers, named so the check above reads plainly.
WINDOWS_ADDR_IN_USE = 10048
WINDOWS_ACCESS_DENIED = 10013


def remove_quietly(path: Path) -> None:
    """Delete a temporary file, tolerating a platform that still holds it open.

    Windows refuses to delete a file another handle has open, and the response
    that is finishing may not have released the archive yet. A leftover file in
    the share's own temporary folder is harmless; an exception inside the
    response would end the download for the visitor.
    """
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def describe_bind_error(error: OSError, host: str, port: int) -> str:
    """Turn a socket error into a sentence the window can show."""
    import errno

    # Windows reports these conditions under its own numbers, and Python passes
    # them through unchanged: 10048 is "address already in use" and 10013 is the
    # access denial a reserved port gives. Comparing only against the POSIX
    # codes would drop a Windows user onto the generic message.
    in_use = {errno.EADDRINUSE, WINDOWS_ADDR_IN_USE}
    refused = {errno.EACCES, WINDOWS_ACCESS_DENIED}

    if error.errno in in_use:
        return (
            f"Port {port} is already in use by another program. Pick a different port."
        )
    if error.errno in refused:
        return f"Permission denied for port {port}. Ports below 1024 need administrator rights."
    if error.errno == errno.EADDRNOTAVAIL:
        return f"The address {host} is not available on this computer any more. Pick another interface."
    return f"Could not start the server on {host}:{port}: {error}"


def check_bind_available(host: str, port: int) -> str | None:
    """Return a readable error when the address cannot be bound, else None."""
    error = probe_bind(host, port)
    if error is None:
        return None
    return describe_bind_error(error, host, port)


def create_wsgi_server(
    app,
    host: str,
    port: int,
    ssl_context=None,
    request_handler=None,
    os_name: str | None = None,
):
    """Build the threaded WSGI server, without port sharing where it is unsafe.

    werkzeug sets SO_REUSEADDR on the listening socket. On POSIX that only skips
    TIME_WAIT, but on Windows it lets a second copy of the program bind the same
    port while the first is listening, so the two silently split the visitors
    between them and the second window looks like it started when it did not.
    Turning the option off there means the second copy fails to bind, which the
    caller already turns into "this port is in use, try the next one".
    """
    from werkzeug.serving import ThreadedWSGIServer

    name = os.name if os_name is None else os_name
    server_class = ThreadedWSGIServer
    if name == "nt":

        class ExclusiveAddressServer(ThreadedWSGIServer):
            allow_reuse_address = False

        server_class = ExclusiveAddressServer
    return server_class(
        host,
        port,
        app,
        handler=request_handler,
        ssl_context=ssl_context,
    )


def create_app(
    settings: ServerSettings, log: Callable[[str], None] | None = None
) -> Flask:
    """Build the Flask application described by settings."""
    if log is None:

        def log(message: str) -> None:
            return None

    app = Flask(__name__)
    app.secret_key = os.urandom(32)

    # Page text in the language the share was set to. A missing entry falls back
    # to English instead of showing a raw key.
    def page_text(text: str) -> str:
        return translate(text, settings.language)

    app.jinja_env.globals["t"] = page_text
    app.config.update(
        SHARE_PATH=os.path.abspath(settings.share_path),
        PASSWORD_HASH=settings.password_hash
        or (hash_password(settings.password) if settings.password else None),
        ALLOW_UPLOAD=settings.allow_upload,
        RENAME_UPLOAD=settings.rename_upload,
        SHOW_HIDDEN=settings.show_hidden,
        ALLOW_DELETE=settings.allow_delete,
        MEDIA_SYNC=settings.media_sync,
        USE_TLS=settings.use_tls,
        LANGUAGE=settings.language,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=settings.use_tls,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=SESSION_HOURS),
    )
    if settings.max_upload_size_mb > 0:
        app.config["MAX_CONTENT_LENGTH"] = settings.max_upload_size_mb * 1024 * 1024

    throttle = LoginThrottle()

    devices = settings.device_registry or DeviceRegistry()
    app.config["DEVICE_REGISTRY"] = devices

    def client_ip() -> str:
        return request.remote_addr or "unknown"

    def device_name() -> str:
        return clean_device_name(request.cookies.get(DEVICE_COOKIE, ""))

    def password_required() -> bool:
        return bool(app.config["PASSWORD_HASH"])

    def is_authenticated() -> bool:
        return not password_required() or session.get("auth") is True

    def login_required(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if is_authenticated():
                return view(*args, **kwargs)
            if request.method in ("GET", "HEAD"):
                return redirect(url_for("login", next=request.path))
            return Response("Login required", 401, mimetype="text/plain")

        return wrapped

    def csrf_ok() -> bool:
        """State-changing requests must carry the token from this session.

        Only meaningful when a session exists at all: with no password there
        is no ambient credential for another page to borrow.
        """
        if not password_required():
            return True
        token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
        return csrf_token_is_valid(session, token)

    def safe_next(target: str | None) -> str | None:
        """Only follow same-origin relative redirects."""
        if not target or not target.startswith("/") or target.startswith("//"):
            return None
        return target

    def get_device_name() -> str:
        """The name this device gave itself, or its reverse-DNS name."""
        named = device_name()
        if named:
            return named
        try:
            return socket.gethostbyaddr(request.remote_addr)[0]
        except Exception:
            return request.remote_addr or "unknown"

    def hidden_allowed() -> bool:
        return bool(app.config["SHOW_HIDDEN"])

    def may_serve(relative: str) -> bool:
        return hidden_allowed() or not path_is_hidden(relative)

    def breadcrumbs(relative: str) -> list[dict]:
        """Crumbs from the share root down to the current folder."""
        crumbs = [{"name": "naqlink", "path": ""}]
        walked = []
        for part in relative.split("/"):
            if not part:
                continue
            walked.append(part)
            crumbs.append({"name": part, "path": "/".join(walked)})
        return crumbs

    def serve_share_file(relative: str, as_attachment: bool | None = None):
        """Send one file out of the share with a content type we trust.

        A file that the browser would treat as a document (HTML, SVG, XML) is
        always a download, because rendering it on this origin would let it
        read the rest of the share.
        """
        download_name = os.path.basename(relative)
        if as_attachment is None:
            as_attachment = not is_inline_safe(download_name)
        response = send_from_directory(
            app.config["SHARE_PATH"],
            relative,
            as_attachment=as_attachment,
            download_name=download_name,
            conditional=True,
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        if as_attachment:
            response.headers["Content-Security-Policy"] = FILE_CSP
        else:
            mime_type = (response.mimetype or "").lower()
            if mime_type.startswith("text/"):
                response.headers["Content-Security-Policy"] = (
                    "sandbox; default-src 'none'"
                )
        return response

    def save_upload(stream, raw_name: str, target_dir, declared_size: int = 0) -> str:
        """Store one upload, keeping its script, its space and its name safe.

        The bytes land in a temporary file inside the share, which is then
        renamed into place, so a dropped connection can never leave a half
        written file under the real name.
        """
        name = sanitize_filename(raw_name)
        if not name:
            raise UnsafePath(raw_name)

        device = get_device_name()
        if app.config["RENAME_UPLOAD"] and device != client_ip():
            stem, extension = os.path.splitext(name)
            name = f"{stem} (from {device}){extension}"

        share = app.config["SHARE_PATH"]
        limit = app.config.get("MAX_CONTENT_LENGTH") or 0
        if declared_size and limit and declared_size > limit:
            raise OverflowError("too large")
        if declared_size and free_space(share) < declared_size:
            raise OSError(errno.ENOSPC, "not enough space")

        reserved = reserve_path(target_dir, name)
        temp_fd, temp_name = tempfile.mkstemp(
            dir=str(temp_dir(share)), prefix="upload-"
        )
        temp_path = Path(temp_name)
        written = 0
        try:
            with os.fdopen(temp_fd, "wb") as handle:
                while True:
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    written += len(block)
                    if limit and written > limit:
                        raise OverflowError("too large")
                    if free_space(share) <= 0:
                        raise OSError(errno.ENOSPC, "not enough space")
                    handle.write(block)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, reserved)
        except BaseException:
            temp_path.unlink(missing_ok=True)
            reserved.unlink(missing_ok=True)
            raise
        return reserved.name

    state_path = (
        Path(settings.state_dir or tempfile.gettempdir()) / "naqlink-watch.json"
    )
    watch_store = WatchStore(state_path)

    def media_key(relative: str) -> str:
        """A stable identity for a media file: its path, size and modified time."""
        try:
            stats = resolve_within(app.config["SHARE_PATH"], relative).stat()
        except UnsafePath, OSError:
            return relative
        return f"{relative}|{stats.st_size}|{int(stats.st_mtime)}"

    def media_kind(relative: str) -> str:
        mime_type, _ = mimetypes.guess_type(relative)
        if not mime_type:
            return ""
        if mime_type.startswith("video/"):
            return "video"
        if mime_type.startswith("audio/"):
            return "audio"
        return ""

    def render_rows(entries) -> list[str]:
        return [
            render_template_string(
                ROW_TEMPLATE,
                file=entry,
                allow_delete=app.config["ALLOW_DELETE"],
            )
            for entry in entries
        ]

    def new_nonce() -> str:
        nonce = secrets.token_urlsafe(16)
        g.csp_nonce = nonce
        return nonce

    def page_context(**extra) -> dict:
        context = {
            "title": "naqlink",
            "csp_nonce": new_nonce(),
            "allow_upload": app.config["ALLOW_UPLOAD"],
            "allow_delete": app.config["ALLOW_DELETE"],
            "lang": app.config["LANGUAGE"],
            "csrf_token": ensure_csrf_token(session),
            "password_enabled": password_required(),
            "direction": "rtl" if app.config["LANGUAGE"] == "ar" else "ltr",
            "device_name": device_name(),
        }
        context.update(extra)
        return context

    app.jinja_env.filters["human_size"] = human_size
    app.jinja_env.filters["human_time"] = human_time

    activity = {"last": time.time()}
    app.config["ACTIVITY"] = activity

    @app.before_request
    def note_activity():
        activity["last"] = time.time()

    @app.before_request
    def track_device():
        name = device_name()
        if not name:
            return None
        if request.endpoint == "api_device_name":
            return None  # the way back in after a disconnect
        if devices.is_blocked(name):
            if request.path.startswith("/api/"):
                return Response("Disconnected", 403, mimetype="text/plain")
            return Response(
                '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
                "<title>Disconnected</title></head><body><h1>Disconnected</h1>"
                "<p>This device was disconnected from the share. Reload the page to ask for access again.</p>"
                "</body></html>",
                403,
                mimetype="text/html",
            )
        devices.touch(name, client_ip())
        return None

    @app.after_request
    def harden(response):
        return apply_security_headers(
            response,
            nonce=getattr(g, "csp_nonce", None),
            tls=app.config["USE_TLS"],
        )

    # A manifest is what lets a phone or a television install the share as an
    # app with its own icon instead of a browser tab.
    manifest_icon = "data:image/svg+xml," + quote(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect width="64" height="64" rx="14" fill="#2563eb"/>'
        '<path d="M12 22a4 4 0 0 1 4-4h9l5 6h18a4 4 0 0 1 4 4v18a4 4 0 0 1-4 4H16a4 4 0 0 1-4-4z" fill="#ffffff"/>'
        "</svg>"
    )

    @app.get("/manifest.webmanifest")
    def manifest():
        payload = {
            "name": "naqlink",
            "short_name": "naqlink",
            "description": "Share files with anyone on your local network.",
            "start_url": "/",
            "scope": "/",
            "display": "standalone",
            "orientation": "any",
            "background_color": "#121214",
            "theme_color": "#2563eb",
            "icons": [
                {
                    "src": manifest_icon,
                    "sizes": "any",
                    "type": "image/svg+xml",
                    "purpose": "any",
                }
            ],
        }
        response = jsonify(payload)
        response.headers["Content-Type"] = "application/manifest+json"
        response.headers["Cache-Control"] = "public, max-age=3600"
        return response

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not password_required():
            return redirect(url_for("index"))

        error = ""
        status = 200
        retry_after = 0
        next_url = safe_next(request.values.get("next")) or ""
        if request.method == "POST":
            ip = client_ip()
            waiting = throttle.locked_for(ip)
            if waiting > 0:
                retry_after = int(waiting) + 1
                log(
                    f"[Auth] Refused a login from {ip}: locked out for {retry_after}s more."
                )
                error = f"Too many failed attempts. Try again in {retry_after} seconds."
                status = 429
            elif verify_password(
                request.form.get("password", ""), app.config["PASSWORD_HASH"]
            ):
                throttle.record_success(ip)
                session.clear()
                session["auth"] = True
                session.permanent = True
                log(f"[Auth] {ip} signed in.")
                return redirect(next_url or url_for("index"))
            else:
                locked = throttle.record_failure(ip)
                if locked:
                    retry_after = int(locked)
                    log(
                        f"[Auth] Locked out {ip} for {retry_after}s after repeated failed logins."
                    )
                log(f"[Auth] Failed login attempt from {ip}.")
                error = translate("Wrong password. Try again.", app.config["LANGUAGE"])
                status = 401

        html = render_template_string(
            LOGIN_TEMPLATE,
            title="Sign in - naqlink",
            csp_nonce=new_nonce(),
            error=error,
            next_url=next_url,
            lang=app.config["LANGUAGE"],
        )
        response = Response(html, status=status, mimetype="text/html")
        if retry_after:
            response.headers["Retry-After"] = str(retry_after)
        return response

    @app.post("/logout")
    def logout():
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        session.clear()
        log(f"[Auth] {client_ip()} signed out.")
        return redirect(url_for("login"))

    @app.route("/", methods=["GET", "POST"])
    @login_required
    def index():
        if request.method == "GET":
            log(f"[Access] ({client_ip()}) - GET /")

        if request.method == "POST":
            if not csrf_ok():
                log(
                    f"[Security] Rejected a request from {client_ip()} with a bad CSRF token."
                )
                abort(400, "Bad CSRF token")
            if not app.config["ALLOW_UPLOAD"]:
                log(f"[Upload] Rejected upload from {client_ip()} (disabled).")
                abort(403)

            try:
                target_dir = resolve_within(
                    app.config["SHARE_PATH"], request.args.get("path", "")
                )
            except UnsafePath:
                abort(404)
            if not target_dir.is_dir():
                abort(404)

            upload = request.files.get("filetoupload")
            if upload and upload.filename:
                try:
                    saved_name = save_upload(upload.stream, upload.filename, target_dir)
                except UnsafePath:
                    log(
                        f"[Upload] Rejected upload from {get_device_name()}: unusable file name."
                    )
                    abort(400)
                except OverflowError:
                    abort(413)
                except OSError as error:
                    log(f"[Error] Upload failed: {error}")
                    abort(507, "Not enough free disk space for that upload.")
                log(f"[Upload] Success: '{saved_name}' from {get_device_name()}")

        current = request.args.get("path", "")
        try:
            entries = list_directory(
                app.config["SHARE_PATH"], current, hidden_allowed()
            )
        except UnsafePath:
            log(
                f"[Security] Blocked a listing request from {client_ip()} for '{current}'"
            )
            abort(404)
        except OSError as e:
            log(f"[Error] Could not list files: {e}")
            entries = []

        rows = render_rows(entries)
        watching = []
        for item in watch_store.continue_watching(limit=6):
            relative = item["key"].split("|", 1)[0]
            if not may_serve(relative):
                continue
            watching.append(
                {
                    "name": item.get("name") or os.path.basename(relative),
                    "href": url_for("watch", filename=relative),
                    "position": item["position"],
                    "duration": item["duration"],
                }
            )
        html = render_template_string(
            HTML_TEMPLATE,
            rows=rows,
            watching=watching,
            files=entries,
            file_count_label=file_count(len(entries), settings.language),
            current_path=current,
            crumbs=breadcrumbs(current),
            parent_path=current.rsplit("/", 1)[0] if "/" in current else "",
            **page_context(),
        )
        response = Response(html, mimetype="text/html")
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        return response

    @app.route("/files/<path:filename>")
    @login_required
    def download_file(filename):
        share_path_real = os.path.realpath(app.config["SHARE_PATH"])
        requested_path_real = os.path.realpath(os.path.join(share_path_real, filename))

        if requested_path_real == share_path_real or not requested_path_real.startswith(
            share_path_real + os.sep
        ):
            log(
                f"[Security] Path traversal attempt blocked from {client_ip()} for '{filename}'"
            )
            abort(404)

        if not os.path.isfile(requested_path_real):
            abort(404)

        if not may_serve(filename):
            log(
                f"[Security] Blocked a request for a hidden path from {client_ip()}: '{filename}'"
            )
            abort(404)

        log(f"[Access] ({client_ip()}) - GET /files/{filename}")
        return serve_share_file(filename)

    def json_payload() -> dict:
        return request.get_json(silent=True) or request.form.to_dict()

    @app.post("/api/delete")
    @login_required
    def api_delete():
        if not app.config["ALLOW_DELETE"]:
            log(f"[Files] Refused a delete from {client_ip()}: deleting is turned off.")
            abort(403)
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        relative = json_payload().get("path", "")
        try:
            remove_entry(app.config["SHARE_PATH"], relative)
        except UnsafePath:
            log(f"[Security] Blocked a delete from {client_ip()} for '{relative}'")
            abort(400)
        except FileNotFoundError:
            abort(404)
        except OSError as e:
            log(f"[Error] Could not delete '{relative}': {e}")
            abort(500)
        log(f"[Files] Deleted '{relative}' for {client_ip()}")
        return {"ok": True}

    @app.post("/api/rename")
    @login_required
    def api_rename():
        if not app.config["ALLOW_DELETE"]:
            abort(403)
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        payload = json_payload()
        relative = payload.get("path", "")
        new_name = payload.get("name", "")
        try:
            target = rename_entry(app.config["SHARE_PATH"], relative, new_name)
        except UnsafePath:
            log(f"[Security] Blocked a rename from {client_ip()} for '{relative}'")
            abort(400)
        except FileExistsError:
            abort(409, "A file with that name already exists")
        except FileNotFoundError:
            abort(404)
        except OSError as e:
            log(f"[Error] Could not rename '{relative}': {e}")
            abort(500)
        log(f"[Files] Renamed '{relative}' to '{target.name}' for {client_ip()}")
        return {"ok": True, "name": target.name}

    guest_links: dict[str, dict] = {}
    app.extensions["naqlink_guest_links"] = guest_links
    guest_lock = threading.Lock()
    guest_ttl_max = 24 * 3600

    def prune_guest_links() -> None:
        now = time.time()
        with guest_lock:
            for code in [
                key for key, item in guest_links.items() if item["expires"] < now
            ]:
                guest_links.pop(code, None)

    def guest_entry(code: str) -> dict:
        prune_guest_links()
        with guest_lock:
            entry = guest_links.get(code)
        if not entry:
            abort(404)
        return entry

    uploads: dict[str, dict] = {}
    uploads_lock = threading.Lock()
    chunk_size = 4 * 1024 * 1024
    upload_ttl = 2 * 3600

    def prune_uploads() -> None:
        now = time.time()
        with uploads_lock:
            stale = [
                key
                for key, item in uploads.items()
                if now - item["created"] > upload_ttl
            ]
            for key in stale:
                session = uploads.pop(key)
                Path(session["path"]).unlink(missing_ok=True)

    def upload_session(upload_id: str) -> dict:
        with uploads_lock:
            session = uploads.get(upload_id)
        if not session:
            abort(404, "Unknown upload")
        return session

    def upload_guards() -> None:
        if not app.config["ALLOW_UPLOAD"]:
            abort(403)
        if not csrf_ok():
            abort(400, "Bad CSRF token")

    @app.post("/api/upload/init")
    @login_required
    def api_upload_init():
        upload_guards()
        payload = json_payload()
        name = sanitize_filename(payload.get("name", ""))
        if not name:
            abort(400, "Unusable file name")
        try:
            size = int(payload.get("size") or 0)
        except TypeError, ValueError:
            abort(400, "Bad size")
        if size <= 0:
            abort(400, "Empty file")
        limit = app.config.get("MAX_CONTENT_LENGTH") or 0
        if limit and size > limit:
            log(
                f"[Upload] Refused '{name}': larger than the {limit // (1024 * 1024)} MB limit."
            )
            abort(413)
        try:
            target_dir = resolve_within(
                app.config["SHARE_PATH"], payload.get("folder", "")
            )
        except UnsafePath:
            abort(404)
        if not target_dir.is_dir():
            abort(404)
        if free_space(app.config["SHARE_PATH"]) < size:
            log(f"[Upload] Refused '{name}': not enough free disk space.")
            abort(507)

        prune_uploads()
        upload_id = secrets.token_urlsafe(18)
        parts = temp_dir(app.config["SHARE_PATH"]) / "uploads"
        parts.mkdir(exist_ok=True)
        part_path = parts / f"{upload_id}.part"
        part_path.touch()
        with uploads_lock:
            uploads[upload_id] = {
                "name": name,
                "size": size,
                "folder": payload.get("folder", ""),
                "target": str(target_dir),
                "path": str(part_path),
                "received": 0,
                "created": time.time(),
                "client": client_ip(),
            }
        log(f"[Upload] Started '{name}' ({size} bytes) from {get_device_name()}")
        return {"upload_id": upload_id, "chunk_size": chunk_size, "received": 0}

    @app.post("/api/upload/chunk")
    @login_required
    def api_upload_chunk():
        upload_guards()
        session = upload_session(request.args.get("upload_id", ""))
        try:
            offset = int(request.args.get("offset", "0"))
        except ValueError:
            abort(400, "Bad offset")
        if offset != session["received"]:
            return {"received": session["received"], "retry": True}, 409
        block = request.stream.read(chunk_size + 1)
        if len(block) > chunk_size:
            abort(413)
        if session["received"] + len(block) > session["size"]:
            abort(413)
        with open(session["path"], "ab") as handle:
            handle.write(block)
        session["received"] += len(block)
        return {
            "received": session["received"],
            "complete": session["received"] == session["size"],
        }

    @app.post("/api/upload/complete")
    @login_required
    def api_upload_complete():
        upload_guards()
        payload = json_payload()
        upload_id = payload.get("upload_id", "")
        session = upload_session(upload_id)
        if session["received"] != session["size"]:
            return {"received": session["received"], "retry": True}, 409

        name = session["name"]
        device = get_device_name()
        if app.config["RENAME_UPLOAD"] and device != client_ip():
            stem, extension = os.path.splitext(name)
            name = f"{stem} (from {device}){extension}"
        try:
            reserved = reserve_path(session["target"], name)
            os.replace(session["path"], reserved)
        except OSError as error:
            log(f"[Error] Could not finish the upload: {error}")
            abort(507, "Could not write the file")
        finally:
            with uploads_lock:
                uploads.pop(upload_id, None)
        log(f"[Upload] Success: '{reserved.name}' from {device}")
        return {"ok": True, "name": reserved.name}

    @app.post("/api/upload/abort")
    @login_required
    def api_upload_abort():
        upload_guards()
        upload_id = json_payload().get("upload_id", "")
        with uploads_lock:
            session = uploads.pop(upload_id, None)
        if session:
            Path(session["path"]).unlink(missing_ok=True)
        return {"ok": True}

    @app.get("/watch/<path:filename>")
    @login_required
    def watch(filename):
        if not may_serve(filename):
            abort(404)
        kind = media_kind(filename)
        if not kind:
            abort(404)
        try:
            target = resolve_within(app.config["SHARE_PATH"], filename)
        except UnsafePath:
            abort(404)
        if not target.is_file():
            abort(404)

        sidecar = find_sidecar(target)
        mime_type, _ = mimetypes.guess_type(filename)
        html = render_template_string(
            PLAYER_TEMPLATE,
            name=os.path.basename(filename),
            media_key=media_key(filename),
            media_url=url_for("download_file", filename=filename),
            mime_type=mime_type or "",
            subtitle_url=url_for("subtitles", filename=filename) if sidecar else "",
            subtitle_label=os.path.basename(str(sidecar)) if sidecar else "",
            index_url=url_for("index", path=os.path.dirname(filename)),
            media_sync=app.config["MEDIA_SYNC"],
            device_name=device_name(),
            csp_nonce=new_nonce(),
            csrf_token=ensure_csrf_token(session),
            lang=app.config["LANGUAGE"],
            direction="rtl" if app.config["LANGUAGE"] == "ar" else "ltr",
        )
        return Response(html, mimetype="text/html")

    @app.get("/subtitles/<path:filename>")
    @login_required
    def subtitles(filename):
        if not may_serve(filename):
            abort(404)
        try:
            target = resolve_within(app.config["SHARE_PATH"], filename)
        except UnsafePath:
            abort(404)
        sidecar = find_sidecar(target)
        if not sidecar:
            abort(404)
        return Response(load_track(sidecar), mimetype="text/vtt")

    @app.get("/api/media/state")
    @login_required
    def api_media_state():
        key = request.args.get("key", "")
        device = request.args.get("device") or None
        # A device that has not played this file yet continues from the most
        # recent position any other device saved, which is the whole point of
        # starting a video on the television and finishing it on the phone.
        entry = watch_store.get_for_device(key, device) if key else None
        return {
            "position": (entry or {}).get("position", 0),
            "updated": (entry or {}).get("updated", 0),
        }

    @app.post("/api/media/state")
    @login_required
    def api_media_save_state():
        if not app.config["MEDIA_SYNC"]:
            abort(403)
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        payload = json_payload()
        key = payload.get("key", "")
        if not key:
            abort(400, "Missing key")
        entry = watch_store.record(
            key,
            str(payload.get("device") or "unknown"),
            float(payload.get("position") or 0),
            float(payload.get("duration") or 0),
            str(payload.get("name") or ""),
        )
        return {"ok": True, "position": entry["position"]}

    @app.get("/api/media/continue")
    @login_required
    def api_media_continue():
        device = request.args.get("device") or None
        return {"items": watch_store.continue_watching(device)}

    @app.post("/api/devices/name")
    @login_required
    def api_device_name():
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        name = clean_device_name(json_payload().get("name", ""))
        if not name:
            abort(400, "A device needs a name")
        devices.allow(name)
        devices.touch(name, client_ip())
        log(f"[Devices] {name} joined from {client_ip()}")
        response = app.make_response({"ok": True, "name": name})
        response.set_cookie(
            DEVICE_COOKIE,
            name,
            max_age=365 * 24 * 3600,
            httponly=True,
            samesite="Lax",
            secure=app.config["USE_TLS"],
        )
        return response

    @app.get("/api/devices")
    @login_required
    def api_devices():
        return {"devices": devices.snapshot(), "current": device_name()}

    @app.post("/api/devices/disconnect")
    @login_required
    def api_device_disconnect():
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        name = clean_device_name(json_payload().get("name", ""))
        if not name:
            abort(400, "Missing device name")
        devices.disconnect(name)
        log(f"[Devices] Disconnected {name} at the owner's request.")
        return {"ok": True}

    @app.post("/api/guest-links")
    @login_required
    def api_guest_link():
        if not csrf_ok():
            abort(400, "Bad CSRF token")
        payload = json_payload()
        relative = payload.get("path", "")
        try:
            resolve_within(app.config["SHARE_PATH"], relative)
        except UnsafePath:
            abort(404)
        if not may_serve(relative):
            abort(404)
        try:
            minutes = int(payload.get("minutes") or 60)
        except TypeError, ValueError:
            abort(400, "Bad expiry")
        minutes = max(1, min(minutes, guest_ttl_max // 60))
        prune_guest_links()
        code = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        with guest_lock:
            guest_links[code] = {
                "path": relative,
                "expires": time.time() + minutes * 60,
                "created": time.time(),
            }
        log(
            f"[Share] Guest link for '{relative or '/'}' created, valid for {minutes} minutes."
        )
        return {
            "code": code,
            "url": url_for("guest_page", code=code, _external=False),
            "expires_in": minutes * 60,
        }

    def guest_target(code: str):
        entry = guest_entry(code)
        relative = entry["path"]
        try:
            target = resolve_within(app.config["SHARE_PATH"], relative)
        except UnsafePath:
            abort(404)
        if not target.exists():
            abort(404)
        return entry, target

    @app.get("/g/<code>")
    def guest_page(code):
        entry, target = guest_target(code)
        is_dir = target.is_dir()
        entries = []
        if is_dir:
            try:
                entries = list_directory(app.config["SHARE_PATH"], entry["path"], False)
            except UnsafePath, OSError:
                entries = []
        rows = [
            '<li><a href="'
            + url_for("guest_file", code=code, filename=item.relative)
            + '">'
            + '<span class="file-name">'
            + escape(item.name)
            + '</span><span class="file-meta">'
            + ("" if item.is_dir else human_size(item.size))
            + "</span></a></li>"
            if not item.is_dir
            else '<li><span class="file-name">' + escape(item.name) + "/</span></li>"
            for item in entries
        ]
        html = render_template_string(
            GUEST_TEMPLATE,
            name=os.path.basename(entry["path"]) or "naqlink",
            is_dir=is_dir,
            rows=rows,
            file_url=url_for("guest_file", code=code, filename=entry["path"])
            if not is_dir
            else "",
            zip_url=url_for("guest_zip", code=code) if is_dir else "",
            watch_url=url_for("guest_watch", code=code)
            if not is_dir and media_kind(entry["path"])
            else "",
            expires_at=time.strftime("%H:%M", time.localtime(entry["expires"])),
            csp_nonce=new_nonce(),
            lang=app.config["LANGUAGE"],
            direction="rtl" if app.config["LANGUAGE"] == "ar" else "ltr",
        )
        return Response(html, mimetype="text/html")

    @app.get("/g/<code>/file")
    def guest_file(code):
        entry, target = guest_target(code)
        if target.is_dir():
            abort(404)
        return serve_share_file(entry["path"])

    @app.get("/g/<code>/zip")
    def guest_zip(code):
        entry, target = guest_target(code)
        if not target.is_dir():
            abort(404)
        archive_path = build_zip(app.config["SHARE_PATH"], entry["path"], False)
        response = send_file(
            archive_path,
            as_attachment=True,
            download_name=(os.path.basename(entry["path"]) or "naqlink") + ".zip",
            mimetype="application/zip",
        )
        response.call_on_close(lambda: remove_quietly(archive_path))
        return response

    @app.get("/g/<code>/watch")
    def guest_watch(code):
        entry, target = guest_target(code)
        if target.is_dir() or not media_kind(entry["path"]):
            abort(404)
        mime_type, _ = mimetypes.guess_type(entry["path"])
        html = render_template_string(
            PLAYER_TEMPLATE,
            name=os.path.basename(entry["path"]),
            media_key=media_key(entry["path"]),
            media_url=url_for("guest_file", code=code, filename=entry["path"]),
            mime_type=mime_type or "",
            subtitle_url="",
            subtitle_label="",
            index_url=url_for("guest_page", code=code),
            media_sync=False,
            device_name="",
            csp_nonce=new_nonce(),
            csrf_token=ensure_csrf_token(session),
            lang=app.config["LANGUAGE"],
            direction="rtl" if app.config["LANGUAGE"] == "ar" else "ltr",
        )
        return Response(html, mimetype="text/html")

    @app.get("/api/list")
    @login_required
    def api_list():
        current = request.args.get("path", "")
        try:
            entries = list_directory(
                app.config["SHARE_PATH"], current, hidden_allowed()
            )
        except UnsafePath:
            abort(404)
        return {"rows": render_rows(entries), "count": len(entries)}

    @app.get("/zip/", defaults={"folder": ""})
    @app.get("/zip/<path:folder>")
    @login_required
    def download_folder_zip(folder):
        if not may_serve(folder):
            abort(404)
        share = app.config["SHARE_PATH"]
        estimated = 0
        try:
            target = resolve_within(share, folder)
            for path in target.rglob("*"):
                if path.is_file():
                    estimated += path.stat().st_size
        except UnsafePath, OSError:
            abort(404)
        if free_space(share) < estimated:
            log("[Error] Not enough disk space to build that archive.")
            abort(507, "Not enough free disk space to build the archive.")
        try:
            archive_path = build_zip(share, folder, hidden_allowed())
        except UnsafePath:
            abort(404)
        except OSError as e:
            log(f"[Error] Could not build the archive: {e}")
            abort(500)

        log(f"[Files] Sending an archive of '{folder or '/'}' to {client_ip()}")
        download_name = (folder.rsplit("/", 1)[-1] if folder else "naqlink") + ".zip"
        response = send_file(
            archive_path,
            as_attachment=True,
            download_name=download_name,
            mimetype="application/zip",
        )
        response.headers["Content-Security-Policy"] = FILE_CSP
        response.call_on_close(lambda: remove_quietly(archive_path))
        return response

    @app.errorhandler(413)
    def file_too_large(e):
        log("[Upload] Rejected upload: file exceeds the configured size limit.")
        return "File too large.", 413

    return app


class ServerThread(threading.Thread):
    def __init__(self, settings: ServerSettings | None = None, **kwargs):
        super().__init__(daemon=True)
        if settings is None:
            settings = ServerSettings(**kwargs)
        self.settings = settings
        self.port = settings.port
        self.share_path = os.path.abspath(settings.share_path)
        self.password = settings.password
        self.allow_upload = settings.allow_upload
        self.rename_upload = settings.rename_upload
        self.max_upload_size = settings.max_upload_size_mb
        self.signals = WorkerSignals()
        if settings.device_registry is None:
            settings.device_registry = DeviceRegistry()
        self.devices = settings.device_registry
        self.flask_app = create_app(settings, log=self.signals.log_message.emit)
        self.server = None
        self.started_event = threading.Event()
        self.error_message: str | None = None
        self.idle_check_seconds = 5.0
        self._idle_watcher: threading.Thread | None = None
        self.mdns = None
        self.mdns_url: str | None = None

    def run(self):
        try:
            log_emit = self.signals.log_message.emit

            class Server(threading.Thread):
                def __init__(self, app, host, port, ssl_context=None):
                    super().__init__()
                    self.srv = create_wsgi_server(
                        app,
                        host,
                        port,
                        ssl_context=ssl_context,
                        request_handler=make_request_handler(log_emit),
                    )
                    self.ctx = app.app_context()
                    self.ctx.push()
                    self.serving = threading.Event()

                def run(self):
                    self.serving.set()
                    try:
                        self.srv.serve_forever()
                    except ValueError:
                        # The listening socket was closed while we were starting.
                        pass

                def shutdown(self):
                    self.srv.shutdown()

                def close(self):
                    self.srv.server_close()
                    try:
                        self.ctx.pop()
                    except Exception as error:  # pragma: no cover - teardown only
                        log_emit(f"[Error] {error}")

            ip = self.get_local_ip()
            ssl_context = self._build_ssl_context(ip)
            if ssl_context is False:
                return

            busy = check_bind_available(self.settings.bind_address, self.port)
            if busy:
                self.error_message = busy
                self.signals.log_message.emit(f"[Error] {busy}")
                return

            try:
                self.server = Server(
                    self.flask_app, self.settings.bind_address, self.port, ssl_context
                )
            except SystemExit:
                # werkzeug calls sys.exit(1) instead of raising when the port is taken.
                self.error_message = describe_bind_error(
                    OSError(errno.EADDRINUSE, "address already in use"),
                    self.settings.bind_address,
                    self.port,
                )
                self.signals.log_message.emit(f"[Error] {self.error_message}")
                return

            self.server.start()
            self.server.serving.wait(timeout=5)
            self.started_event.set()
            self.signals.server_started.emit(ip, self.port)
            self._start_idle_watch()
            self._start_mdns(ip)
            self.server.join()

        except OSError as e:
            self.error_message = describe_bind_error(
                e, self.settings.bind_address, self.port
            )
            self.signals.log_message.emit(f"[Error] {self.error_message}")
        except Exception as e:
            self.error_message = str(e)
            self.signals.log_message.emit(f"[Error] {e}")
        finally:
            self.signals.server_stopped.emit()

    def _start_mdns(self, address: str) -> None:
        """Publish a stable .local name in the background, when available."""
        if not self.settings.use_mdns:
            return
        threading.Thread(
            target=self._publish_mdns, args=(address,), daemon=True
        ).start()

    def _publish_mdns(self, address: str) -> None:
        from mdns import MdnsAdvertiser, service_hostname, zeroconf_available

        if not zeroconf_available():
            self.signals.log_message.emit(
                "[Info] The .local name is not available in this build. Devices can use the IP address."
            )
            return
        data_dir = self.settings.state_dir or tempfile.gettempdir()
        try:
            hostname = service_hostname(data_dir)
            self.mdns = MdnsAdvertiser(
                hostname, self.port, address, secure=self.settings.use_tls
            )
            self.mdns_url = self.mdns.start()
        except Exception as error:
            self.signals.log_message.emit(
                f"[Info] Could not publish the .local name: {error}"
            )
            return
        if self.mdns_url:
            self.signals.log_message.emit(f"[Info] Also reachable at {self.mdns_url}")
        else:
            self.signals.log_message.emit(
                "[Info] The .local name could not be published. Devices can use the IP address."
            )

    def _start_idle_watch(self) -> None:
        """Stop the server when nobody has asked for anything for a while."""
        timeout_minutes = self.settings.idle_timeout_minutes
        if not timeout_minutes or timeout_minutes <= 0:
            return
        activity = self.flask_app.config["ACTIVITY"]
        limit = float(timeout_minutes) * 60

        def watch() -> None:
            while self.server is not None and self.server.is_alive():
                time.sleep(self.idle_check_seconds)
                idle_for = time.time() - activity["last"]
                if idle_for >= limit:
                    minutes = int(limit // 60) or round(limit / 60, 1)
                    self.signals.log_message.emit(
                        f"[Info] Stopping the server after {minutes} minutes without visitors."
                    )
                    self.stop()
                    return

        self._idle_watcher = threading.Thread(
            target=watch, name="naqlinkIdle", daemon=True
        )
        self._idle_watcher.start()

    def _build_ssl_context(self, primary_ip):
        """Return a werkzeug ssl_context tuple, None for plain HTTP, or False on failure."""
        if not self.settings.use_tls:
            return None
        from tls import ensure_certificate

        cert_dir = self.settings.cert_dir or os.path.join(
            tempfile.gettempdir(), "naqlink-certs"
        )
        hosts = [primary_ip, self.get_local_ip()]
        try:
            cert_path, key_path = ensure_certificate(cert_dir, hosts)
        except Exception as e:
            self.signals.log_message.emit(
                f"[Error] Could not create a TLS certificate: {e}"
            )
            return False
        self.signals.log_message.emit(
            f"[Info] HTTPS enabled, certificate at {cert_path}"
        )
        return (cert_path, key_path)

    def stop(self):
        """Stop the server and close the listening socket.

        shutdown() alone only ends the serve_forever loop; the socket stays
        bound until server_close(), so a second start on the same port failed
        with 'address already in use' until this was fixed.
        """
        if self.mdns is not None:
            self.mdns.stop()
            self.mdns = None
        server = self.server
        if server is None:
            return
        if server.is_alive():
            self.signals.log_message.emit("log_server_stopping")
            server.serving.wait(timeout=5)
            server.shutdown()
            server.join(timeout=5)
        server.close()

    def get_local_ip(self):
        """The address to advertise in the share URL."""
        return get_local_ip(self.settings.bind_address)
