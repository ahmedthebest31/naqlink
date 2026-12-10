"""Where the viewer stopped, kept per file and per device."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

MAX_ENTRIES = 500
DONE_RATIO = 0.95


class WatchStore:
    """Small JSON-backed store of playback positions.

    Keyed by a file identity that survives a rename of the folder above it and
    by a device id, so a phone and a TV keep their own place but can also read
    each other's when the user asks for that.
    """

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, dict]] = {}
        self._load()

    def _load(self) -> None:
        try:
            self._data = json.loads(self.path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            self._data = {}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self._data), encoding="utf-8")
        temp.replace(self.path)

    def record(
        self, key: str, device: str, position: float, duration: float, name: str = ""
    ) -> dict:
        position = max(0.0, float(position))
        duration = max(0.0, float(duration))
        with self._lock:
            entry = self._data.setdefault(key, {})
            entry[device] = {
                "position": position,
                "duration": duration,
                "name": name,
                "updated": time.time(),
                "finished": bool(duration and position / duration >= DONE_RATIO),
            }
            self._trim()
            self._save()
            return entry[device]

    def get(self, key: str, device: str | None = None) -> dict | None:
        with self._lock:
            entry = self._data.get(key)
            if not entry:
                return None
            if device:
                return entry.get(device)
            latest = max(
                entry.values(), key=lambda item: item.get("updated", 0), default=None
            )
            return latest

    def get_for_device(self, key: str, device: str | None = None) -> dict | None:
        """This device's position, or the most recent one from any device.

        A video started on the television has to continue on the phone, so a
        device that has never played the file reads the latest position anyone
        saved instead of starting from the beginning.
        """
        entry = self.get(key, device)
        if entry is None and device:
            entry = self.get(key)
        return entry

    def continue_watching(
        self, device: str | None = None, limit: int = 10
    ) -> list[dict]:
        items = []
        with self._lock:
            for key, entry in self._data.items():
                best = entry.get(device) if device else None
                if best is None:
                    best = max(
                        entry.values(),
                        key=lambda item: item.get("updated", 0),
                        default=None,
                    )
                if not best or best.get("finished"):
                    continue
                if best.get("position", 0) < 5:
                    continue
                items.append(
                    {
                        "key": key,
                        "name": best.get("name", ""),
                        "position": best.get("position", 0),
                        "duration": best.get("duration", 0),
                        "updated": best.get("updated", 0),
                    }
                )
        items.sort(key=lambda item: item["updated"], reverse=True)
        return items[:limit]

    def _trim(self) -> None:
        flat = [
            (key, device, entry.get("updated", 0))
            for key, devices in self._data.items()
            for device, entry in devices.items()
        ]
        if len(flat) <= MAX_ENTRIES:
            return
        flat.sort(key=lambda item: item[2])
        for key, device, _updated in flat[: len(flat) - MAX_ENTRIES]:
            self._data.get(key, {}).pop(device, None)
            if not self._data.get(key):
                self._data.pop(key, None)
