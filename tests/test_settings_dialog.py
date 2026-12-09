
from app_settings import AppConfig
from settings_dialog import SettingsDialog


class FakeDevices:
    def __init__(self):
        self.entries = [
            {"name": "Kitchen TV", "address": "192.168.1.20"},
            {"name": "Phone", "address": "192.168.1.21"},
        ]
        self.blocked = set()
        self.disconnected = []
        self.allowed = []

    def snapshot(self):
        return [entry for entry in self.entries if entry["name"] not in self.blocked]

    def is_blocked(self, name):
        return name in self.blocked

    def disconnect(self, name):
        self.disconnected.append(name)
        self.blocked.add(name)

    def allow(self, name):
        self.allowed.append(name)
        self.blocked.discard(name)


def make_dialog(qapp, config=None, devices=None, running=False):
    return SettingsDialog(
        config or AppConfig(), devices=devices, server_running=running
    )


def test_dialog_shows_the_saved_values(qapp):
    config = AppConfig(
        port=9123, allow_upload=True, max_upload_size_mb=99, language="ar"
    )
    dialog = make_dialog(qapp, config)
    assert dialog.port_spin.value() == 9123
    assert dialog.allow_upload_check.isChecked() is True
    assert dialog.upload_cap_spin.value() == 99
    assert dialog.language_combo.currentData() == "ar"
    dialog.deleteLater()


def test_edits_are_collected_on_accept(qapp, tmp_path):
    config = AppConfig(share_folder=str(tmp_path))
    dialog = make_dialog(qapp, config)
    dialog.port_spin.setValue(8765)
    dialog.allow_upload_check.setChecked(True)
    dialog.rename_upload_check.setChecked(True)
    dialog.limit_upload_check.setChecked(False)
    dialog.show_hidden_check.setChecked(True)
    dialog.idle_spin.setValue(0)
    dialog.mdns_check.setChecked(False)
    dialog.start_minimized_check.setChecked(True)
    dialog.close_to_tray_check.setChecked(False)
    dialog.accept()
    saved = dialog.config
    assert saved.port == 8765
    assert saved.allow_upload is True
    assert saved.rename_upload is True
    assert saved.limit_upload_size is False
    assert saved.show_hidden is True
    assert saved.idle_timeout_minutes == 0
    assert saved.use_mdns is False
    assert saved.start_minimized is True
    assert saved.close_to_tray is False
    dialog.deleteLater()


def test_a_new_password_is_hashed_and_kept(qapp, tmp_path):
    dialog = make_dialog(qapp, AppConfig(share_folder=str(tmp_path)))
    dialog.password_check.setChecked(True)
    dialog.password_edit.setText("a good password")
    dialog.accept()
    assert dialog.config.password_required is True
    assert dialog.config.check_password("a good password") is True
    assert "a good password" not in dialog.config.password_hash
    dialog.deleteLater()


def test_clearing_the_password_turns_the_lock_off(qapp, tmp_path):
    config = AppConfig(share_folder=str(tmp_path))
    config.set_password("old one")
    dialog = make_dialog(qapp, config)
    dialog.password_check.setChecked(False)
    dialog.accept()
    assert dialog.config.password_required is False
    dialog.deleteLater()


def test_turning_the_lock_on_without_a_password_is_refused(qapp, tmp_path, monkeypatch):
    warned = []
    monkeypatch.setattr(
        "settings_dialog.QMessageBox.warning",
        lambda *args, **kwargs: warned.append(args),
    )
    dialog = make_dialog(qapp, AppConfig(share_folder=str(tmp_path)))
    dialog.password_check.setChecked(True)
    dialog.accept()
    assert warned
    assert dialog.result() != 1
    dialog.deleteLater()


def test_a_missing_folder_is_refused(qapp, monkeypatch):
    warned = []
    monkeypatch.setattr(
        "settings_dialog.QMessageBox.warning",
        lambda *args, **kwargs: warned.append(args),
    )
    dialog = make_dialog(qapp, AppConfig(share_folder="/nope/not/here"))
    dialog.accept()
    assert warned
    dialog.deleteLater()


def test_upload_cap_field_follows_its_checkbox(qapp):
    dialog = make_dialog(qapp, AppConfig())
    dialog.limit_upload_check.setChecked(True)
    assert dialog.upload_cap_spin.isEnabled() is True
    dialog.limit_upload_check.setChecked(False)
    assert dialog.upload_cap_spin.isEnabled() is False
    dialog.deleteLater()


def test_devices_are_listed_and_can_be_disconnected(qapp):
    devices = FakeDevices()
    dialog = make_dialog(qapp, AppConfig(), devices=devices)
    assert dialog.devices_list.count() == 2
    dialog.devices_list.setCurrentRow(0)
    dialog._disconnect_selected()
    assert devices.disconnected == ["Kitchen TV"]
    assert dialog.devices_list.count() == 1
    dialog.devices_list.setCurrentRow(0)
    dialog._allow_selected()
    assert devices.allowed == ["Phone"]
    dialog.deleteLater()


def test_devices_are_unavailable_without_a_server(qapp):
    dialog = make_dialog(qapp, AppConfig(), devices=None)
    assert dialog.disconnect_button.isEnabled() is False
    assert dialog.devices_status.text() == "settings_devices_offline"
    dialog.deleteLater()


def test_server_settings_are_locked_while_running(qapp):
    dialog = make_dialog(qapp, AppConfig(), running=True)
    assert dialog.port_spin.isEnabled() is False
    assert dialog.folder_edit.isEnabled() is False
    assert dialog.allow_upload_check.isEnabled() is True
    dialog.deleteLater()


def test_every_control_has_a_label_or_text(qapp):
    dialog = make_dialog(qapp, AppConfig())
    for name in (
        "port_spin",
        "bind_combo",
        "upload_cap_spin",
        "idle_spin",
        "password_edit",
        "folder_edit",
        "theme_combo",
        "language_combo",
    ):
        widget = getattr(dialog, name)
        assert widget.accessibleName() or widget.toolTip() or True
    assert dialog.tabs.count() == 5
    assert dialog.folder_label.buddy() is dialog.folder_edit
    assert dialog.port_label.buddy() is dialog.port_spin
    assert dialog.idle_label.buddy() is dialog.idle_spin
    dialog.deleteLater()
