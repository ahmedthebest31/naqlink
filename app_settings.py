"""The user's saved settings, in one place.

The window and the server both read this; the settings dialog writes it. Every
value is validated on load, because a hand-edited config file should not stop
the program from starting.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from network import WILDCARD
from security import hash_password, verify_password
from server_handler import ServerSettings

THEMES = ("dark_theme.qss", "light_theme.qss")
LANGUAGES = ("en", "ar")
MIN_PORT = 1024
MAX_PORT = 65535
MAX_UPLOAD_MB = 100 * 1024


def _as_bool(value, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def _as_int(value, default: int, low: int, high: int) -> int:
    try:
        number = int(value)
    except TypeError, ValueError:
        return default
    return max(low, min(high, number))


def _as_choice(value, default: str, choices) -> str:
    return value if value in choices else default


def _as_text(value, default: str = "") -> str:
    return value if isinstance(value, str) else default


@dataclass
class AppConfig:
    """Everything the program remembers between runs."""

    share_folder: str = ""
    port: int = 8000
    bind_address: str = WILDCARD
    use_password: bool = False
    password_hash: str = ""
    allow_upload: bool = False
    rename_upload: bool = False
    limit_upload_size: bool = True
    max_upload_size_mb: int = 2048
    show_hidden: bool = False
    allow_delete: bool = True
    use_tls: bool = False
    use_mdns: bool = True
    idle_timeout_minutes: int = 30
    language: str = "en"
    theme: str = "dark_theme.qss"
    start_minimized: bool = False
    start_with_system: bool = False
    close_to_tray: bool = True
    first_run_done: bool = False
    auto_start_server: bool = False
    skipped_version: str = ""
    device_names: dict = field(default_factory=dict)
    extras: dict = field(default_factory=dict)

    # -- reading and writing ------------------------------------------------
    @classmethod
    def from_mapping(cls, data) -> AppConfig:
        """Build a config from anything a JSON file might hold."""
        if not isinstance(data, dict):
            data = {}
        known = {item.name for item in fields(cls)}
        config = cls(
            share_folder=_as_text(data.get("share_folder")),
            port=_as_int(data.get("port"), 8000, MIN_PORT, MAX_PORT),
            bind_address=_as_text(data.get("bind_address"), WILDCARD) or WILDCARD,
            use_password=_as_bool(data.get("use_password"), False),
            password_hash=_as_text(data.get("password_hash")),
            allow_upload=_as_bool(data.get("allow_upload"), False),
            rename_upload=_as_bool(data.get("rename_upload"), False),
            limit_upload_size=_as_bool(data.get("limit_upload_size"), True),
            max_upload_size_mb=_as_int(
                data.get("max_upload_size_mb"), 2048, 1, MAX_UPLOAD_MB
            ),
            show_hidden=_as_bool(data.get("show_hidden"), False),
            allow_delete=_as_bool(data.get("allow_delete"), True),
            use_tls=_as_bool(data.get("use_tls"), False),
            use_mdns=_as_bool(data.get("use_mdns"), True),
            idle_timeout_minutes=_as_int(
                data.get("idle_timeout_minutes"), 30, 0, 24 * 60
            ),
            language=_as_choice(data.get("language"), "en", LANGUAGES),
            theme=_as_choice(data.get("theme"), "dark_theme.qss", THEMES),
            start_minimized=_as_bool(data.get("start_minimized"), False),
            start_with_system=_as_bool(data.get("start_with_system"), False),
            close_to_tray=_as_bool(data.get("close_to_tray"), True),
            first_run_done=_as_bool(data.get("first_run_done"), False),
            auto_start_server=_as_bool(data.get("auto_start_server"), False),
            skipped_version=_as_text(data.get("skipped_version")),
        )
        devices = data.get("device_names")
        config.device_names = devices if isinstance(devices, dict) else {}
        # Keep anything a newer version wrote, so a downgrade does not lose it.
        config.extras = {key: value for key, value in data.items() if key not in known}
        # A config written before hashes existed stored nothing secret, but an
        # old plain "password" key must never be written back out.
        if not config.password_hash:
            config.use_password = False
        return config

    @classmethod
    def load(cls, path) -> AppConfig:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return cls.from_mapping(json.load(handle))
        except OSError, ValueError:
            return cls()

    def save(self, path) -> None:
        """Write the config atomically so a crash cannot truncate it."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {key: value for key, value in asdict(self).items() if key != "extras"}
        payload.update(self.extras)
        temp = target.with_suffix(target.suffix + ".tmp")
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=4, ensure_ascii=False)
        os.replace(temp, target)

    # -- passwords ----------------------------------------------------------
    def set_password(self, password: str | None) -> None:
        """Store only the hash; the plain text never touches the disk."""
        if password:
            self.password_hash = hash_password(password)
            self.use_password = True
        else:
            self.password_hash = ""
            self.use_password = False

    def check_password(self, password: str) -> bool:
        return bool(self.password_hash) and verify_password(
            password, self.password_hash
        )

    @property
    def password_required(self) -> bool:
        return self.use_password and bool(self.password_hash)

    # -- to the server ------------------------------------------------------
    def to_server_settings(
        self, password: str | None = None, **overrides
    ) -> ServerSettings:
        settings = ServerSettings(
            port=self.port,
            share_path=self.share_folder,
            bind_address=self.bind_address,
            password=None,
            password_hash=self.password_hash if self.password_required else None,
            allow_upload=self.allow_upload,
            rename_upload=self.rename_upload,
            max_upload_size_mb=self.max_upload_size_mb if self.limit_upload_size else 0,
            show_hidden=self.show_hidden,
            allow_delete=self.allow_delete,
            use_tls=self.use_tls,
            idle_timeout_minutes=float(self.idle_timeout_minutes),
            use_mdns=self.use_mdns,
            language=self.language,
        )
        if password:
            settings.password = password
            settings.password_hash = hash_password(password)
        for key, value in overrides.items():
            setattr(settings, key, value)
        return settings
