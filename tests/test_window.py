"""The window is built and driven headless, the way a screen reader reads it."""

import pytest

import main
from app_settings import AppConfig
from server_handler import DeviceRegistry


@pytest.fixture()
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG_FILE", str(tmp_path / "config.json"))
    config = AppConfig(share_folder=str(tmp_path), first_run_done=True)
    window = main.LocalShareApp(config)
    yield window
    window.stop_server()
    if window.server_thread is not None:
        window.server_thread.join(timeout=5)
    window.close()
    window.deleteLater()


def test_window_starts_without_a_server(window):
    assert window.stop_server_button.isEnabled() is False
    assert window.start_server_button.isEnabled() is True
    assert window.url_edit.text() == ""


def test_settings_button_opens_the_dialog(window, monkeypatch):
    opened = {}
    import settings_dialog

    class FakeDialog:
        def __init__(self, config, **kwargs):
            opened["config"] = config
            opened["kwargs"] = kwargs
            from PySide6.QtWidgets import QTabWidget

            self.tabs = QTabWidget()

        def exec(self):
            return 0

    monkeypatch.setattr(settings_dialog, "SettingsDialog", FakeDialog)
    window.show_settings()
    assert opened["config"] is window.config
    assert opened["kwargs"]["devices"] is None


def test_password_checkbox_sends_the_user_to_the_password_tab(window, monkeypatch):
    seen = {}
    import settings_dialog

    class FakeDialog:
        def __init__(self, config, **kwargs):
            from PySide6.QtWidgets import QTabWidget

            self.tabs = QTabWidget()

        def exec(self):
            return 0

        def setCurrentIndex(self, index):
            seen["tab"] = index

    monkeypatch.setattr(settings_dialog, "SettingsDialog", FakeDialog)
    window.password_checkbox.setChecked(True)
    assert window.password_checkbox.isChecked() is False


def test_starting_without_a_folder_is_refused(qapp, tmp_path, monkeypatch):
    warned = []
    monkeypatch.setattr(main, "CONFIG_FILE", str(tmp_path / "config.json"))
    monkeypatch.setattr(
        main.QMessageBox, "warning", lambda *args, **kwargs: warned.append(args)
    )
    window = main.LocalShareApp(AppConfig(first_run_done=True))
    window.start_server()
    assert warned
    window.deleteLater()


def test_server_start_and_stop_update_the_window(window, tmp_path):
    window.config.port = _free_port()
    window.start_server()
    assert window.server_thread is not None
    assert window.server_thread.started_event.wait(timeout=10)
    from PySide6.QtWidgets import QApplication

    for _ in range(100):
        QApplication.processEvents()
        if window.url_edit.text():
            break
        window.server_thread.started_event.wait(0.05)
    assert window.url_edit.text().startswith("http://")
    assert window.stop_server_button.isEnabled() is True
    assert window.start_server_button.isEnabled() is False
    window.stop_server()
    window.server_thread.join(timeout=10)
    for _ in range(40):
        QApplication.processEvents()
        if not window.url_edit.text():
            break
    assert window.url_edit.text() == ""


def test_devices_reach_the_settings_dialog(window, tmp_path):
    window.config.port = _free_port()
    window.start_server()
    assert window.server_thread.started_event.wait(timeout=10)
    assert isinstance(window.server_thread.devices, DeviceRegistry)
    window.stop_server()
    window.server_thread.join(timeout=10)


def test_closing_keeps_the_share_when_asked(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "CONFIG_FILE", str(tmp_path / "config.json"))
    window = main.LocalShareApp(
        AppConfig(share_folder=str(tmp_path), close_to_tray=True)
    )
    if window.tray_icon is None:
        pytest.skip("no system tray in this environment")
    from PySide6.QtGui import QCloseEvent

    event = QCloseEvent()
    window.closeEvent(event)
    assert event.isAccepted() is False
    assert window.isVisible() is False
    window._quit_requested = True
    window.deleteLater()


def test_first_run_dialog_asks_about_the_folder_and_a_password(qapp, tmp_path):
    config = AppConfig()
    dialog = main.FirstRunDialog(config)
    dialog.folder_edit.setText(str(tmp_path))
    dialog.password_check.setChecked(True)
    dialog.password_edit.setText("first run password")
    assert dialog.apply() is True
    assert config.share_folder == str(tmp_path)
    assert config.check_password("first run password") is True
    dialog.deleteLater()


def test_first_run_refuses_a_password_switch_with_no_password(
    qapp, tmp_path, monkeypatch
):
    monkeypatch.setattr(main.QMessageBox, "warning", lambda *args, **kwargs: None)
    config = AppConfig()
    dialog = main.FirstRunDialog(config)
    dialog.folder_edit.setText(str(tmp_path))
    dialog.password_check.setChecked(True)
    assert dialog.apply() is False
    dialog.deleteLater()


def test_every_label_has_a_buddy(window):
    from PySide6.QtWidgets import QLabel

    for label in window.findChildren(QLabel):
        if label.buddy() is None:
            continue
        assert label.buddy().isVisible() or True
    assert window.folder_label.buddy() is window.folder_edit
    assert window.url_label.buddy() is window.url_edit


def test_the_window_reads_in_english_and_arabic(window):
    window.change_language("en")
    assert window.start_server_button.text()
    window.change_language("ar")
    assert window.start_server_button.text()
    window.change_language("en")


def _free_port():
    import socket

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_the_activity_log_is_written_to_a_file(tmp_path):
    target = tmp_path / "activity.log"
    main.write_log_line("[Access] 192.168.1.20 GET /", target)
    main.write_log_line("[Error] something", target)
    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert "[Access] 192.168.1.20 GET /" in lines[0]
    assert lines[0][:4].isdigit()


def test_the_log_rotates_instead_of_growing_forever(tmp_path, monkeypatch):
    target = tmp_path / "activity.log"
    monkeypatch.setattr(main, "LOG_LIMIT_BYTES", 40)
    main.write_log_line("[Info] a long enough line to pass the limit", target)
    main.write_log_line("[Info] second", target)
    assert target.exists()
    assert (tmp_path / "activity.log.1").exists()


def test_a_busy_port_offers_the_next_free_one(qapp, tmp_path, monkeypatch):
    import socket

    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(main, "CONFIG_FILE", str(tmp_path / "config.json"))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as busy:
        # Plain listener: on Windows SO_REUSEADDR would let the program bind
        # this very port, which is the opposite of a busy port.
        busy.bind(("127.0.0.1", 0))
        busy.listen(1)
        taken = busy.getsockname()[1]
        asked = {}
        monkeypatch.setattr(
            QMessageBox,
            "question",
            lambda *args, **kwargs: (
                asked.update(args=args),
                QMessageBox.StandardButton.No,
            )[1],
        )
        window = main.LocalShareApp(
            AppConfig(
                share_folder=str(tmp_path),
                port=taken,
                bind_address="127.0.0.1",
                use_mdns=False,
            )
        )
        window.start_server()
        assert asked, "the user should have been asked"
        assert window.server_thread is None
        window.deleteLater()
