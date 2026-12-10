"""Advertise the share as <name>.local so devices need no IP address.

The zeroconf package is optional: when it is missing the share still works on
the IP address, and the window says so instead of pretending.
"""

from __future__ import annotations

import secrets
import socket
from pathlib import Path

SERVICE_TYPE = "_http._tcp.local."
ID_FILE = ".naqlink-id"
LEGACY_ID_FILE = ".localshare-id"


def machine_label(data_dir) -> str:
    """A short, stable label for this machine, kept in the data folder."""
    path = Path(data_dir) / ID_FILE
    try:
        label = path.read_text(encoding="utf-8").strip()
    except OSError:
        # Installs that predate the rename keep the identity they already
        # announced to the network; a new id would orphan their bookmarks.
        try:
            label = (Path(data_dir) / LEGACY_ID_FILE).read_text(encoding="utf-8").strip()
        except OSError:
            label = ""
    if not label or not label.isalnum() or len(label) < 6:
        label = secrets.token_hex(4)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(label, encoding="utf-8")
        except OSError:
            pass
    return label


def service_hostname(data_dir) -> str:
    """The mDNS host name, without the trailing dot."""
    return f"naqlink-{machine_label(data_dir)}.local"


def zeroconf_available() -> bool:
    try:
        import zeroconf  # noqa: F401
    except Exception:
        return False
    return True


class MdnsAdvertiser:
    """Publishes a hostname and an _http._tcp service for the share."""

    def __init__(
        self, hostname: str, port: int, address: str, secure: bool = False
    ) -> None:
        self.hostname = hostname
        self.port = port
        self.address = address
        self.secure = secure
        self._zeroconf = None
        self._info = None
        self.last_error = ""

    @property
    def url(self) -> str:
        scheme = "https" if self.secure else "http"
        return f"{scheme}://{self.hostname}:{self.port}"

    def start(self) -> str | None:
        """Register the name and return the URL, or None when it is not possible."""
        try:
            from zeroconf import IPVersion, ServiceInfo, Zeroconf
        except Exception:
            return None
        if not self.address:
            return None
        try:
            self._zeroconf = Zeroconf(ip_version=IPVersion.V4Only)
            self._info = ServiceInfo(
                SERVICE_TYPE,
                f"naqlink on {self.hostname}.{SERVICE_TYPE}",
                addresses=[socket.inet_aton(self.address)],
                port=self.port,
                properties={"path": "/"},
                server=self.hostname + ".",
            )
            self._zeroconf.register_service(self._info, allow_name_change=True)
        except Exception:
            self.stop()
            return None
        return self.url

    def stop(self) -> None:
        """Withdraw the name. Failures here must not stop the app from closing."""
        if self._zeroconf is not None and self._info is not None:
            try:
                self._zeroconf.unregister_service(self._info)
            except Exception as error:  # pragma: no cover - best effort teardown
                self.last_error = str(error)
        if self._zeroconf is not None:
            try:
                self._zeroconf.close()
            except Exception as error:  # pragma: no cover - best effort teardown
                self.last_error = str(error)
        self._zeroconf = None
        self._info = None
