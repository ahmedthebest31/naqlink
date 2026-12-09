"""One dialog for every setting, so the main window can stay simple.

Every field has a visible label tied to it with a buddy, and every group is a
titled box, so a screen reader announces what each control changes instead of
reading a grid of anonymous inputs.
"""

from __future__ import annotations

import copy
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import autostart
from app_settings import LANGUAGES, MAX_UPLOAD_MB, AppConfig
from network import WILDCARD, list_ipv4_addresses

THEME_LABEL_KEYS = {
    "dark_theme.qss": "theme_dark",
    "light_theme.qss": "theme_light",
}


def _group(title: str) -> tuple[QGroupBox, QFormLayout]:
    box = QGroupBox(title)
    layout = QFormLayout(box)
    layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    return box, layout


def _page(*boxes) -> QWidget:
    """A scrollable tab, so a small screen never cuts a setting off."""
    page = QWidget()
    layout = QVBoxLayout(page)
    for box in boxes:
        layout.addWidget(box)
    layout.addStretch()
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(page)
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    return scroll


class SettingsDialog(QDialog):
    """Edit a copy of the config; the caller reads `.config` after accept()."""

    def __init__(
        self,
        config: AppConfig,
        translate=None,
        devices=None,
        server_running: bool = False,
        languages=None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._t = translate or (lambda key, *args: key.format(*args) if args else key)
        self.config = copy.deepcopy(config)
        self.devices = devices
        self.server_running = server_running
        self.languages = languages or list(LANGUAGES)
        self.setWindowTitle(self._t("settings_title"))
        self.resize(760, 620)
        self.setAccessibleName(self._t("settings_title"))
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName(self._t("settings_title"))
        self._build_sharing()
        self._build_security()
        self._build_network()
        self._build_appearance()
        self._build_behaviour()
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        # Qt's own translations are not always installed, so name the buttons here.
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            self._t("button_ok")
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(
            self._t("button_cancel")
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        layout.addWidget(self.buttons)
        self._load()
        self._refresh_devices()

    # -- tabs ---------------------------------------------------------------
    def _build_sharing(self) -> None:
        folder_box, folder_form = _group(self._t("settings_group_folder"))
        folder_row = QWidget()
        folder_layout = QHBoxLayout(folder_row)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        self.folder_edit = QLineEdit()
        self.folder_button = QPushButton(self._t("settings_browse"))
        self.folder_button.clicked.connect(self._pick_folder)
        folder_layout.addWidget(self.folder_edit)
        folder_layout.addWidget(self.folder_button)
        self.folder_label = QLabel(self._t("settings_folder"))
        self.folder_label.setBuddy(self.folder_edit)
        folder_form.addRow(self.folder_label, folder_row)

        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_label = QLabel(self._t("port_label"))
        self.port_label.setBuddy(self.port_spin)
        folder_form.addRow(self.port_label, self.port_spin)

        self.bind_combo = QComboBox()
        self.bind_combo.setAccessibleName(self._t("bind_label"))
        self.bind_label = QLabel(self._t("bind_label"))
        self.bind_label.setBuddy(self.bind_combo)
        folder_form.addRow(self.bind_label, self.bind_combo)

        upload_box, upload_form = _group(self._t("settings_group_upload"))
        self.allow_upload_check = QCheckBox(self._t("allow_upload_checkbox"))
        upload_form.addRow(self.allow_upload_check)
        self.rename_upload_check = QCheckBox(self._t("rename_uploads_checkbox"))
        upload_form.addRow(self.rename_upload_check)
        self.limit_upload_check = QCheckBox(self._t("limit_upload_size_checkbox"))
        upload_form.addRow(self.limit_upload_check)
        self.upload_cap_spin = QSpinBox()
        self.upload_cap_spin.setRange(1, MAX_UPLOAD_MB)
        self.upload_cap_spin.setSuffix(" MB")
        self.upload_cap_label = QLabel(self._t("upload_size_limit_label"))
        self.upload_cap_label.setBuddy(self.upload_cap_spin)
        upload_form.addRow(self.upload_cap_label, self.upload_cap_spin)
        self.limit_upload_check.toggled.connect(self.upload_cap_spin.setEnabled)

        files_box, files_form = _group(self._t("settings_group_files"))
        self.allow_delete_check = QCheckBox(self._t("settings_allow_delete"))
        files_form.addRow(self.allow_delete_check)
        self.show_hidden_check = QCheckBox(self._t("show_hidden_checkbox"))
        files_form.addRow(self.show_hidden_check)

        self.tabs.addTab(
            _page(folder_box, upload_box, files_box), self._t("settings_tab_sharing")
        )

    def _build_security(self) -> None:
        lock_box, lock_form = _group(self._t("settings_group_lock"))
        self.password_check = QCheckBox(self._t("password_checkbox"))
        lock_form.addRow(self.password_check)
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_label = QLabel(self._t("password_label"))
        self.password_label.setBuddy(self.password_edit)
        lock_form.addRow(self.password_label, self.password_edit)
        self.password_hint = QLabel()
        self.password_hint.setWordWrap(True)
        lock_form.addRow(self.password_hint)
        self.password_check.toggled.connect(self._password_toggled)

        tls_box, tls_form = _group(self._t("settings_group_encryption"))
        self.tls_check = QCheckBox(self._t("tls_checkbox"))
        tls_form.addRow(self.tls_check)
        tls_note = QLabel(self._t("settings_tls_note"))
        tls_note.setWordWrap(True)
        tls_form.addRow(tls_note)

        idle_box, idle_form = _group(self._t("settings_group_idle"))
        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(0, 24 * 60)
        self.idle_spin.setSuffix(" " + self._t("settings_minutes"))
        self.idle_spin.setSpecialValueText(self._t("settings_never"))
        self.idle_label = QLabel(self._t("settings_idle_timeout"))
        self.idle_label.setBuddy(self.idle_spin)
        idle_form.addRow(self.idle_label, self.idle_spin)
        idle_note = QLabel(self._t("settings_idle_note"))
        idle_note.setWordWrap(True)
        idle_form.addRow(idle_note)

        self.tabs.addTab(
            _page(lock_box, tls_box, idle_box), self._t("settings_tab_security")
        )

    def _build_network(self) -> None:
        name_box, name_form = _group(self._t("settings_group_name"))
        self.mdns_check = QCheckBox(self._t("settings_use_mdns"))
        name_form.addRow(self.mdns_check)
        name_note = QLabel(self._t("settings_mdns_note"))
        name_note.setWordWrap(True)
        name_form.addRow(name_note)

        device_box, device_form = _group(self._t("settings_group_devices"))
        self.devices_list = QListWidget()
        self.devices_list.setAccessibleName(self._t("settings_group_devices"))
        device_form.addRow(self.devices_list)
        button_row = QWidget()
        button_layout = QHBoxLayout(button_row)
        button_layout.setContentsMargins(0, 0, 0, 0)
        self.refresh_devices_button = QPushButton(self._t("settings_refresh"))
        self.refresh_devices_button.clicked.connect(self._refresh_devices)
        self.disconnect_button = QPushButton(self._t("settings_disconnect"))
        self.disconnect_button.clicked.connect(self._disconnect_selected)
        self.allow_button = QPushButton(self._t("settings_allow_again"))
        self.allow_button.clicked.connect(self._allow_selected)
        button_layout.addWidget(self.refresh_devices_button)
        button_layout.addWidget(self.disconnect_button)
        button_layout.addWidget(self.allow_button)
        device_form.addRow(button_row)
        self.devices_status = QLabel()
        self.devices_status.setWordWrap(True)
        device_form.addRow(self.devices_status)

        self.tabs.addTab(_page(name_box, device_box), self._t("settings_tab_network"))

    def _build_appearance(self) -> None:
        look_box, look_form = _group(self._t("settings_group_look"))
        self.theme_combo = QComboBox()
        for filename, key in THEME_LABEL_KEYS.items():
            self.theme_combo.addItem(self._t(key), filename)
        self.theme_label = QLabel(self._t("menu_settings_themes"))
        self.theme_label.setBuddy(self.theme_combo)
        look_form.addRow(self.theme_label, self.theme_combo)
        self.language_combo = QComboBox()
        for code in self.languages:
            self.language_combo.addItem(self._language_name(code), code)
        self.language_label = QLabel(self._t("menu_settings_language"))
        self.language_label.setBuddy(self.language_combo)
        look_form.addRow(self.language_label, self.language_combo)
        language_note = QLabel(self._t("settings_language_note"))
        language_note.setWordWrap(True)
        look_form.addRow(language_note)
        self.tabs.addTab(_page(look_box), self._t("settings_tab_appearance"))

    def _build_behaviour(self) -> None:
        start_box, start_form = _group(self._t("settings_group_start"))
        self.start_minimized_check = QCheckBox(self._t("settings_start_minimized"))
        start_form.addRow(self.start_minimized_check)
        self.start_with_system_check = QCheckBox(self._t("settings_start_with_system"))
        start_form.addRow(self.start_with_system_check)
        self.auto_start_check = QCheckBox(self._t("settings_auto_start_server"))
        start_form.addRow(self.auto_start_check)
        if not autostart.is_supported():
            self.start_with_system_check.setEnabled(False)
            self.start_with_system_check.setToolTip(
                self._t("settings_start_with_system_unsupported")
            )

        window_box, window_form = _group(self._t("settings_group_window"))
        self.close_to_tray_check = QCheckBox(self._t("settings_close_to_tray"))
        window_form.addRow(self.close_to_tray_check)
        tray_note = QLabel(self._t("settings_tray_note"))
        tray_note.setWordWrap(True)
        window_form.addRow(tray_note)
        self.tabs.addTab(
            _page(start_box, window_box), self._t("settings_tab_behaviour")
        )

    # -- helpers ------------------------------------------------------------
    def _language_name(self, code: str) -> str:
        names = {"en": "English", "ar": "العربية"}
        return names.get(code, code)

    def _pick_folder(self) -> None:
        start = self.folder_edit.text() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(
            self, self._t("settings_folder"), start
        )
        if chosen:
            self.folder_edit.setText(chosen)

    def _password_toggled(self, checked: bool) -> None:
        self.password_edit.setEnabled(checked)
        if checked:
            self.password_edit.setFocus()
        self._update_password_hint()

    def _update_password_hint(self) -> None:
        if not self.password_check.isChecked():
            self.password_hint.setText(self._t("settings_password_off"))
            return
        if self.config.password_required:
            self.password_hint.setText(self._t("settings_password_keep"))
        else:
            self.password_hint.setText(self._t("settings_password_new"))

    def _load(self) -> None:
        config = self.config
        self.folder_edit.setText(config.share_folder)
        self.port_spin.setValue(config.port)
        self.bind_combo.clear()
        self.bind_combo.addItem(self._t("bind_all_interfaces"), WILDCARD)
        self.bind_combo.addItem(self._t("bind_localhost"), "127.0.0.1")
        for item in list_ipv4_addresses(include_loopback=False):
            label = (
                item.address
                if not item.interface
                else f"{item.address} ({item.interface})"
            )
            self.bind_combo.addItem(label, item.address)
        index = self.bind_combo.findData(config.bind_address)
        if index < 0:
            self.bind_combo.addItem(config.bind_address, config.bind_address)
            index = self.bind_combo.count() - 1
        self.bind_combo.setCurrentIndex(index)

        self.allow_upload_check.setChecked(config.allow_upload)
        self.rename_upload_check.setChecked(config.rename_upload)
        self.limit_upload_check.setChecked(config.limit_upload_size)
        self.upload_cap_spin.setValue(config.max_upload_size_mb)
        self.upload_cap_spin.setEnabled(config.limit_upload_size)
        self.allow_delete_check.setChecked(config.allow_delete)
        self.show_hidden_check.setChecked(config.show_hidden)

        self.password_check.setChecked(config.password_required)
        self.password_edit.clear()
        self.password_edit.setEnabled(config.password_required)
        self._update_password_hint()
        self.tls_check.setChecked(config.use_tls)
        self.idle_spin.setValue(config.idle_timeout_minutes)

        self.mdns_check.setChecked(config.use_mdns)

        theme_index = self.theme_combo.findData(config.theme)
        self.theme_combo.setCurrentIndex(max(theme_index, 0))
        language_index = self.language_combo.findData(config.language)
        self.language_combo.setCurrentIndex(max(language_index, 0))

        self.start_minimized_check.setChecked(config.start_minimized)
        self.start_with_system_check.setChecked(
            config.start_with_system and autostart.is_enabled()
        )
        self.auto_start_check.setChecked(config.auto_start_server)
        self.close_to_tray_check.setChecked(config.close_to_tray)

        if self.server_running:
            for widget in (
                self.folder_edit,
                self.folder_button,
                self.port_spin,
                self.bind_combo,
                self.password_check,
                self.password_edit,
                self.tls_check,
                self.mdns_check,
            ):
                widget.setEnabled(False)
            self.upload_cap_spin.setEnabled(False)
            self.limit_upload_check.setEnabled(False)

    def _collect(self) -> None:
        config = self.config
        config.share_folder = self.folder_edit.text().strip()
        config.port = self.port_spin.value()
        config.bind_address = self.bind_combo.currentData() or WILDCARD
        config.allow_upload = self.allow_upload_check.isChecked()
        config.rename_upload = self.rename_upload_check.isChecked()
        config.limit_upload_size = self.limit_upload_check.isChecked()
        config.max_upload_size_mb = self.upload_cap_spin.value()
        config.allow_delete = self.allow_delete_check.isChecked()
        config.show_hidden = self.show_hidden_check.isChecked()
        config.use_tls = self.tls_check.isChecked()
        config.idle_timeout_minutes = self.idle_spin.value()
        config.use_mdns = self.mdns_check.isChecked()
        config.theme = self.theme_combo.currentData() or "dark_theme.qss"
        config.language = self.language_combo.currentData() or "en"
        config.start_minimized = self.start_minimized_check.isChecked()
        config.start_with_system = self.start_with_system_check.isChecked()
        config.auto_start_server = self.auto_start_check.isChecked()
        config.close_to_tray = self.close_to_tray_check.isChecked()
        typed = self.password_edit.text()
        if not self.password_check.isChecked():
            config.set_password(None)
        elif typed:
            config.set_password(typed)

    def accept(self) -> None:
        folder = self.folder_edit.text().strip()
        if folder and not os.path.isdir(folder):
            QMessageBox.warning(
                self, self._t("dialog_title_error"), self._t("settings_folder_missing")
            )
            self.tabs.setCurrentIndex(0)
            return
        needs_password = (
            self.password_check.isChecked() and not self.config.password_required
        )
        if needs_password and not self.password_edit.text():
            QMessageBox.warning(
                self, self._t("dialog_title_error"), self._t("msg_password_empty")
            )
            self.tabs.setCurrentIndex(1)
            return
        self._collect()
        want_autostart = self.start_with_system_check.isChecked()
        if want_autostart != autostart.is_enabled():
            ok = (
                autostart.enable(self.start_minimized_check.isChecked())
                if want_autostart
                else autostart.disable()
            )
            if not ok:
                self.config.start_with_system = autostart.is_enabled()
                QMessageBox.warning(
                    self,
                    self._t("dialog_title_error"),
                    self._t("settings_start_with_system_failed"),
                )
        super().accept()

    # -- devices ------------------------------------------------------------
    def _refresh_devices(self) -> None:
        self.devices_list.clear()
        if self.devices is None:
            self.devices_status.setText(self._t("settings_devices_offline"))
            self.disconnect_button.setEnabled(False)
            self.allow_button.setEnabled(False)
            return
        entries = self.devices.snapshot()
        if not entries:
            self.devices_status.setText(self._t("settings_devices_none"))
        else:
            self.devices_status.setText(self._t("settings_devices_count", len(entries)))
        blocked = getattr(self.devices, "is_blocked", lambda name: False)
        for entry in entries:
            name = entry.get("name", "")
            state = self._t("settings_device_blocked") if blocked(name) else ""
            address = entry.get("address", "")
            label = f"{name}  {address}  {state}".strip()
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.devices_list.addItem(item)
        self.disconnect_button.setEnabled(bool(entries))
        self.allow_button.setEnabled(bool(entries))

    def _selected_device(self) -> str | None:
        item = self.devices_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _disconnect_selected(self) -> None:
        name = self._selected_device()
        if not name or self.devices is None:
            return
        self.devices.disconnect(name)
        self._refresh_devices()

    def _allow_selected(self) -> None:
        name = self._selected_device()
        if not name or self.devices is None:
            return
        self.devices.allow(name)
        self._refresh_devices()
