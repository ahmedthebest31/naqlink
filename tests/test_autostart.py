import sys
import types

import autostart


def test_launch_command_mentions_the_script(monkeypatch):
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    command = autostart.launch_command(start_minimized=True)
    assert command[0] == sys.executable
    assert command[-1] == "--minimized"
    assert "main.py" in command[1]


def test_frozen_build_uses_the_executable(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    command = autostart.launch_command(start_minimized=False)
    assert command == [sys.executable]


def test_linux_entry_is_written_and_removed(tmp_path):
    assert autostart.enable(True, platform_name="linux", home=tmp_path) is True
    path = autostart.desktop_file_path(tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "[Desktop Entry]" in text
    assert "Exec=" in text
    assert "--minimized" in text
    assert autostart.is_enabled("linux", home=tmp_path) is True
    assert autostart.disable("linux", home=tmp_path) is True
    assert autostart.is_enabled("linux", home=tmp_path) is False
    assert autostart.disable("linux", home=tmp_path) is True


def test_unsupported_platform_reports_failure():
    assert autostart.is_supported("darwin") is False
    assert autostart.enable(True, platform_name="darwin", home=None) is False
    assert autostart.is_enabled("darwin") is False
    assert autostart.disable("darwin") is False


def test_windows_uses_the_run_key(monkeypatch):
    store = {}

    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def create_key(root, path):
        store["path"] = path
        return Key()

    def set_value(key, name, reserved, kind, value):
        store[name] = value

    def open_key(root, path, reserved=0, access=0):
        if store.get("deleted"):
            raise FileNotFoundError
        return Key()

    def query_value(key, name):
        if name not in store:
            raise FileNotFoundError
        return store[name], 1

    def delete_value(key, name):
        store.pop(name, None)
        store["deleted"] = True

    fake = types.SimpleNamespace(
        HKEY_CURRENT_USER=object(),
        KEY_SET_VALUE=2,
        REG_SZ=1,
        CreateKey=create_key,
        SetValueEx=set_value,
        OpenKey=open_key,
        QueryValueEx=query_value,
        DeleteValue=delete_value,
    )
    monkeypatch.setitem(sys.modules, "winreg", fake)

    assert autostart.enable(True, platform_name="win32") is True
    assert store["localShare"].endswith("--minimized")
    assert autostart.is_enabled("win32") is True
    assert autostart.disable("win32") is True
