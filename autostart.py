"""Start localShare when the user logs in.

Windows uses the per-user Run key, Linux uses an XDG autostart entry. Both are
per-user and reversible, and both are described in plain words in the settings
dialog so nobody has to go hunting for them.
"""

from __future__ import annotations

import shlex
import sys
from pathlib import Path

APP_NAME = "localShare"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
DESKTOP_FILE = "localshare.desktop"


def launch_command(start_minimized: bool = True) -> list[str]:
    """The command that starts this copy of the program."""
    if getattr(sys, "frozen", False):
        command = [sys.executable]
    else:
        script = Path(__file__).resolve().with_name("main.py")
        command = [sys.executable, str(script)]
    if start_minimized:
        command.append("--minimized")
    return command


def is_supported(platform_name: str | None = None) -> bool:
    platform_name = platform_name or sys.platform
    return platform_name.startswith(("win", "linux"))


def _desktop_entry(command: list[str]) -> str:
    quoted = " ".join(shlex.quote(part) for part in command)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={APP_NAME}\n"
        "Comment=Share a folder with this network\n"
        f"Exec={quoted}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def desktop_file_path(home: Path | None = None) -> Path:
    home = home or Path.home()
    return home / ".config" / "autostart" / DESKTOP_FILE


def enable(
    start_minimized: bool = True, platform_name: str | None = None, home=None
) -> bool:
    """Register the autostart entry. Returns whether it worked."""
    platform_name = platform_name or sys.platform
    command = launch_command(start_minimized)
    if platform_name.startswith("win"):
        try:
            import winreg
        except ImportError:  # pragma: no cover - only reachable off Windows
            return False
        value = " ".join(f'"{part}"' if " " in part else part for part in command)
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, value)
        except OSError:
            return False
        return True
    if platform_name.startswith("linux"):
        path = desktop_file_path(Path(home) if home else None)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_desktop_entry(command), encoding="utf-8")
            path.chmod(0o644)
        except OSError:
            return False
        return True
    return False


def disable(platform_name: str | None = None, home=None) -> bool:
    platform_name = platform_name or sys.platform
    if platform_name.startswith("win"):
        try:
            import winreg
        except ImportError:  # pragma: no cover - only reachable off Windows
            return False
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
            ) as key:
                winreg.DeleteValue(key, APP_NAME)
        except FileNotFoundError:
            return True
        except OSError:
            return False
        return True
    if platform_name.startswith("linux"):
        try:
            desktop_file_path(Path(home) if home else None).unlink()
        except FileNotFoundError:
            return True
        except OSError:
            return False
        return True
    return False


def is_enabled(platform_name: str | None = None, home=None) -> bool:
    platform_name = platform_name or sys.platform
    if platform_name.startswith("win"):
        try:
            import winreg
        except ImportError:  # pragma: no cover - only reachable off Windows
            return False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.QueryValueEx(key, APP_NAME)
        except OSError:
            return False
        return True
    if platform_name.startswith("linux"):
        return desktop_file_path(Path(home) if home else None).exists()
    return False
