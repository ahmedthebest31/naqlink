"""Password hashing, login throttling, CSRF tokens and response hardening."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import threading
import time
from collections.abc import Callable, MutableMapping

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SALT_BYTES = 16
KEY_BYTES = 32
CSRF_SESSION_KEY = "csrf_token"

# A page needs its own inline style and script, so it carries a per-response
# nonce instead of 'unsafe-inline'.
PAGE_CSP = (
    "default-src 'none'; "
    "img-src 'self' data:; "
    "media-src 'self'; "
    "style-src 'self' 'nonce-{nonce}'; "
    "script-src 'self' 'nonce-{nonce}'; "
    "connect-src 'self'; "
    "form-action 'self'; "
    "base-uri 'none'; "
    "frame-ancestors 'none'"
)
# Anything served out of the share is untrusted content: it may render in a
# sandboxed document, never as part of this origin.
FILE_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))


def hash_password(password: str) -> str:
    """Return a scrypt hash string, safe to keep in memory or on disk."""
    if not isinstance(password, str):
        raise TypeError("password must be a string")
    salt = os.urandom(SALT_BYTES)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=KEY_BYTES,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str | None) -> bool:
    """Check a password against a stored scrypt hash in constant time."""
    if not password or not stored:
        return False
    try:
        scheme, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt = _unb64(salt_b64)
        expected = _unb64(digest_b64)
        candidate = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
    except ValueError, TypeError:
        return False
    return hmac.compare_digest(candidate, expected)


class LoginThrottle:
    """Per-client failure counter with escalating lockouts.

    Kept in memory on purpose: a restart clears it, which is the right
    trade-off for a program that runs for hours at a time.
    """

    def __init__(
        self,
        max_failures: int = 5,
        lockout_seconds: float = 60.0,
        max_lockout_seconds: float = 900.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_failures = max_failures
        self.lockout_seconds = lockout_seconds
        self.max_lockout_seconds = max_lockout_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._state: dict[str, dict[str, float]] = {}

    def locked_for(self, client: str) -> float:
        """Seconds the client must still wait, or 0 when it may try again."""
        with self._lock:
            entry = self._state.get(client)
            if not entry:
                return 0.0
            remaining = entry["until"] - self._clock()
            return remaining if remaining > 0 else 0.0

    def record_failure(self, client: str) -> float:
        """Count one failed attempt and return the lockout applied, if any."""
        with self._lock:
            now = self._clock()
            entry = self._state.setdefault(
                client, {"failures": 0.0, "until": 0.0, "lockouts": 0.0}
            )
            entry["failures"] += 1
            if entry["failures"] < self.max_failures:
                return 0.0
            entry["failures"] = 0.0
            entry["lockouts"] += 1
            duration = min(
                self.lockout_seconds * (2 ** (entry["lockouts"] - 1)),
                self.max_lockout_seconds,
            )
            entry["until"] = now + duration
            return duration

    def record_success(self, client: str) -> None:
        with self._lock:
            self._state.pop(client, None)

    def prune(self, older_than_seconds: float = 3600.0) -> None:
        """Drop clients whose lockout expired long ago."""
        now = self._clock()
        with self._lock:
            for client in [
                c
                for c, e in self._state.items()
                if e["until"] < now - older_than_seconds
            ]:
                del self._state[client]


def ensure_csrf_token(session: MutableMapping) -> str:
    token = session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def csrf_token_is_valid(session: MutableMapping, token: str | None) -> bool:
    expected = session.get(CSRF_SESSION_KEY)
    if not expected or not token:
        return False
    return hmac.compare_digest(str(expected), str(token))


def apply_security_headers(response, nonce: str | None = None, tls: bool = False):
    """Add the hardening headers every response should carry."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault(
        "Permissions-Policy", "geolocation=(), camera=(), microphone=(), usb=()"
    )
    if nonce:
        response.headers.setdefault(
            "Content-Security-Policy", PAGE_CSP.format(nonce=nonce)
        )
    if tls:
        response.headers.setdefault("Strict-Transport-Security", "max-age=86400")
    return response
