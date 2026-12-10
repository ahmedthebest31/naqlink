# main.py
"""naqlink desktop window.

The window is built for a screen reader first: every control has a label tied
to it, the status is announced as text, and everything the window does is also
on a menu or a tray entry, so nothing depends on seeing where something is.
"""

import io
import json
import os
import shutil
import sys
import time
from pathlib import Path

import qrcode
from PySide6.QtCore import QCoreApplication, QStandardPaths, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QActionGroup,
    QDesktopServices,
    QGuiApplication,
    QIcon,
    QImage,
    QKeySequence,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from app_settings import AppConfig
from network import WILDCARD, find_free_port, is_reachable_from_network
from server_handler import ServerThread, check_bind_available

# --- 1. Constants ---
APP_VERSION = "1.0.0"
GITHUB_REPO_URL = "https://github.com/ahmedthebest31/naqlink"


def get_app_version() -> str:
    """Return the installed version, falling back to the constant when frozen."""
    try:
        import importlib.metadata

        return importlib.metadata.version("naqlink")
    except Exception:
        return APP_VERSION


class PathProvider:
    """Resolves resource and data directories for both source and frozen runs."""

    @staticmethod
    def is_frozen() -> bool:
        return getattr(sys, "frozen", False)

    @classmethod
    def resource_dir(cls) -> Path:
        if cls.is_frozen():
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass and Path(meipass) != Path(sys.executable).parent:
                return Path(meipass)
            return Path(sys.executable).parent
        return Path(__file__).resolve().parent

    @staticmethod
    def _migrate_legacy_data(data: Path) -> None:
        """Copy settings from the pre-rename folder, once.

        The data folder is named after the application, so renaming the app
        left every existing config behind under the old name. Copy it across
        on first run so nobody loses their share folder, password or settings.
        """
        if (data / "config.json").exists():
            return
        legacy = data.parent / LEGACY_APP_NAME
        if not legacy.is_dir():
            return
        try:
            shutil.copytree(legacy, data, dirs_exist_ok=True)
        except OSError:
            pass

    @classmethod
    def data_dir(cls) -> Path:
        if cls.is_frozen():
            base = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppDataLocation
            )
            data = Path(base)
            data.mkdir(parents=True, exist_ok=True)
            cls._migrate_legacy_data(data)
            return data
        return Path(__file__).resolve().parent


LEGACY_APP_NAME = "localShare"
QCoreApplication.setApplicationName("naqlink")

RESOURCE_DIR = PathProvider.resource_dir()
DATA_DIR = PathProvider.data_dir()
CONFIG_FILE = str(DATA_DIR / "config.json")
LANGUAGES_DIR = str(RESOURCE_DIR / "languages")
THEMES_DIR = str(RESOURCE_DIR / "themes")
ICON_PATH = RESOURCE_DIR / "assets" / "icon_64.png"

TRANSLATIONS = {}
CURRENT_LANG = "en"


# --- 2. Config and translation helpers ---
def load_config() -> AppConfig:
    return AppConfig.load(CONFIG_FILE)


def save_config(config: AppConfig) -> None:
    try:
        config.save(CONFIG_FILE)
    except OSError as error:
        print(f"[Error] Could not save config to {CONFIG_FILE}: {error}")


def load_translations() -> None:
    global CURRENT_LANG
    if not os.path.exists(LANGUAGES_DIR):
        print("Warning: 'languages' directory not found.")
        return
    for filename in os.listdir(LANGUAGES_DIR):
        if filename.endswith(".json"):
            lang_code = filename.split(".")[0]
            try:
                with open(
                    os.path.join(LANGUAGES_DIR, filename), "r", encoding="utf-8"
                ) as f:
                    TRANSLATIONS[lang_code] = json.load(f)
            except Exception as error:
                print(f"Failed to load language {lang_code}: {error}")
    CURRENT_LANG = load_config().language


def available_languages() -> list[str]:
    """Only offer a language that really has a file behind it."""
    try:
        found = sorted(
            name.split(".")[0]
            for name in os.listdir(LANGUAGES_DIR)
            if name.endswith(".json")
        )
    except OSError:
        return ["en"]
    return found or ["en"]


def tr(key, *args):
    text = TRANSLATIONS.get(CURRENT_LANG, {}).get(
        key, TRANSLATIONS.get("en", {}).get(key)
    )
    if text is None:
        text = key
    try:
        return text.format(*args)
    except IndexError, KeyError, TypeError:
        return text


def is_rtl(language: str) -> bool:
    return language in {"ar", "he", "fa", "ur"}


def apply_layout_direction(app: QApplication, language: str) -> None:
    """Right-to-left languages mirror the whole window."""
    layout = app.layoutDirection()
    wanted = (
        Qt.LayoutDirection.RightToLeft
        if is_rtl(language)
        else Qt.LayoutDirection.LeftToRight
    )
    if layout != wanted:
        app.setLayoutDirection(wanted)


# --- 2b. Activity log on disk ---
LOG_FILE = DATA_DIR / "activity.log"
LOG_LIMIT_BYTES = 512 * 1024


def write_log_line(text: str, path: Path | None = None) -> None:
    """Append one line to the activity log, rotating it when it grows.

    The window shows the log while it is open; the file is what is left when a
    problem has to be reported after the program was closed.
    """
    target = Path(path) if path is not None else LOG_FILE
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.stat().st_size > LOG_LIMIT_BYTES:
            target.replace(target.with_suffix(target.suffix + ".1"))
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + str(text) + "\n")
    except OSError:
        return


# --- 3. About dialog ---
class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("dialog_title_about"))
        self.setMinimumWidth(420)
        self.setAccessibleName(tr("dialog_title_about"))
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(QLabel(f"<b>{tr('app_name')}</b>"))
        layout.addWidget(
            QLabel(f"<b>{tr('about_dialog_version', get_app_version())}</b>")
        )
        description = QLabel(tr("about_dialog_description_text"))
        description.setWordWrap(True)
        layout.addWidget(description)
        layout.addWidget(QLabel(f"{tr('about_dialog_developer')}: Ahmed Samy"))
        email = QLabel(
            '<a href="mailto:ahmedthebest31@gmail.com">ahmedthebest31@gmail.com</a>'
        )
        email.setOpenExternalLinks(True)
        layout.addWidget(email)
        layout.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(
            tr("about_dialog_close_button")
        )
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


# --- 4. First run ---
class FirstRunDialog(QDialog):
    """Says plainly what the program does before it does it."""

    def __init__(self, config: AppConfig, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle(tr("first_run_title"))
        self.setMinimumWidth(560)
        self.setAccessibleName(tr("first_run_title"))
        layout = QVBoxLayout(self)

        title = QLabel(f"<b>{tr('first_run_heading')}</b>")
        title.setWordWrap(True)
        layout.addWidget(title)

        warning = QLabel(tr("first_run_warning"))
        warning.setWordWrap(True)
        warning.setStyleSheet("font-size: 14px;")
        layout.addWidget(warning)

        folder_box = QGroupBox(tr("first_run_folder_group"))
        folder_form = QFormLayout(folder_box)
        folder_row = QWidget()
        folder_layout = QHBoxLayout(folder_row)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        self.folder_edit = QLineEdit(config.share_folder or str(Path.home()))
        self.browse_button = QPushButton(tr("settings_browse"))
        self.browse_button.clicked.connect(self._pick_folder)
        folder_layout.addWidget(self.folder_edit)
        folder_layout.addWidget(self.browse_button)
        self.folder_label = QLabel(tr("settings_folder"))
        self.folder_label.setBuddy(self.folder_edit)
        folder_form.addRow(self.folder_label, folder_row)
        layout.addWidget(folder_box)

        lock_box = QGroupBox(tr("first_run_password_group"))
        lock_form = QFormLayout(lock_box)
        self.password_check = QCheckBox(tr("first_run_password_check"))
        self.password_check.setChecked(False)
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setEnabled(False)
        self.password_check.toggled.connect(self._toggle_password)
        self.password_label = QLabel(tr("password_label"))
        self.password_label.setBuddy(self.password_edit)
        self.password_hint = QLabel(tr("first_run_password_hint"))
        self.password_hint.setWordWrap(True)
        lock_form.addRow(self.password_check)
        lock_form.addRow(self.password_label, self.password_edit)
        lock_form.addRow(self.password_hint)
        layout.addWidget(lock_box)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            tr("first_run_continue")
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(
            tr("button_cancel")
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def _pick_folder(self):
        chosen = QFileDialog.getExistingDirectory(
            self, tr("settings_folder"), self.folder_edit.text() or str(Path.home())
        )
        if chosen:
            self.folder_edit.setText(chosen)

    def _toggle_password(self, checked):
        self.password_edit.setEnabled(checked)
        if checked:
            self.password_edit.setFocus()

    def apply(self) -> bool:
        """Write the answers into the config. False when the input is unusable."""
        folder = self.folder_edit.text().strip()
        if folder and not os.path.isdir(folder):
            QMessageBox.warning(
                self, tr("dialog_title_error"), tr("settings_folder_missing")
            )
            return False
        if self.password_check.isChecked() and not self.password_edit.text():
            QMessageBox.warning(
                self, tr("dialog_title_error"), tr("msg_password_empty")
            )
            return False
        self.config.share_folder = folder
        if self.password_check.isChecked():
            self.config.set_password(self.password_edit.text())
        return True


# --- 5. Main window ---
class NaqlinkApp(QMainWindow):
    def __init__(self, config: AppConfig | None = None, parent=None):
        super().__init__(parent)
        global CURRENT_LANG
        self.config = config if config is not None else load_config()
        CURRENT_LANG = self.config.language
        self.share_path = self.config.share_folder or None
        self.server_thread = None
        self.tray_icon: QSystemTrayIcon | None = None
        self._quit_requested = False

        self.apply_theme(self.config.theme)
        self.setWindowTitle(tr("app_name"))
        self.resize(980, 660)
        self.setup_ui()
        self.retranslate_ui()
        self.connect_signals()
        self.load_themes_to_menu()
        self.set_ui_state(running=False)
        self.update_share_warning()
        self.setup_tray()

        from update_manager import UpdateManager

        self.update_manager = UpdateManager(
            self, tr, load_config, save_config, get_app_version()
        )
        self.update_manager.check_for_updates(silent=True)

    # -- menus --------------------------------------------------------------
    def setup_menubar(self):
        menubar = self.menuBar()
        menubar.clear()
        file_menu = menubar.addMenu(tr("menu_file"))
        self.select_folder_action = file_menu.addAction(tr("menu_file_select_folder"))
        self.select_folder_action.setShortcut(QKeySequence.StandardKey.Open)
        self.open_page_action = file_menu.addAction(tr("menu_file_open_page"))
        file_menu.addSeparator()
        exit_action = file_menu.addAction(tr("menu_file_exit"))
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.quit_application)

        settings_menu = menubar.addMenu(tr("menu_settings"))
        self.settings_action = settings_menu.addAction(tr("settings_title"))
        self.settings_action.setShortcut(QKeySequence("Ctrl+,"))
        self.settings_action.triggered.connect(self.show_settings)
        self.themes_menu = settings_menu.addMenu(tr("menu_settings_themes"))
        self.language_menu = settings_menu.addMenu(tr("menu_settings_language"))
        lang_group = QActionGroup(self)
        lang_group.setExclusive(True)
        for lang_code in available_languages():
            action = self.language_menu.addAction(language_name(lang_code))
            action.setCheckable(True)
            action.setChecked(lang_code == CURRENT_LANG)
            action.triggered.connect(
                lambda checked=False, lang=lang_code: self.change_language(lang)
            )
            lang_group.addAction(action)

        help_menu = menubar.addMenu(tr("menu_help"))
        about_action = help_menu.addAction(tr("about_action"))
        about_action.triggered.connect(self.show_about_dialog)
        check_action = help_menu.addAction(tr("check_for_updates_action"))
        check_action.triggered.connect(self.check_for_updates)
        help_menu.addSeparator()
        github_action = help_menu.addAction(tr("about_dialog_github"))
        github_action.triggered.connect(
            lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL))
        )

    def load_themes_to_menu(self):
        self.themes_menu.clear()
        current = self.config.theme
        group = QActionGroup(self)
        group.setExclusive(True)
        try:
            theme_files = sorted(
                f for f in os.listdir(THEMES_DIR) if f.endswith(".qss")
            )
        except OSError as error:
            QMessageBox.critical(
                self, tr("dialog_title_error"), f"Could not load themes: {error}"
            )
            return
        for filename in theme_files:
            action = self.themes_menu.addAction(theme_name(filename))
            action.setCheckable(True)
            action.setChecked(filename == current)
            action.triggered.connect(
                lambda checked=False, file=filename: self.change_theme(file)
            )
            group.addAction(action)

    def change_theme(self, theme_file):
        self.apply_theme(theme_file)
        self.config.theme = theme_file
        save_config(self.config)
        self.load_themes_to_menu()

    def apply_theme(self, theme_file):
        theme_path = os.path.join(THEMES_DIR, theme_file)
        try:
            with open(theme_path, "r", encoding="utf-8") as handle:
                QApplication.instance().setStyleSheet(handle.read())
        except FileNotFoundError:
            print(f"Warning: Theme file not found at {theme_path}. Using default.")
            QApplication.instance().setStyleSheet("")
        except OSError as error:
            QMessageBox.critical(
                self, tr("dialog_title_error"), f"Could not apply theme: {error}"
            )

    # -- layout -------------------------------------------------------------
    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setSpacing(12)

        folder_box = QGroupBox(tr("group_folder"))
        folder_row = QHBoxLayout(folder_box)
        self.folder_edit = QLineEdit(self.share_path or "")
        self.folder_edit.setReadOnly(True)
        self.folder_label = QLabel(tr("settings_folder"))
        self.folder_label.setBuddy(self.folder_edit)
        self.choose_folder_button = QPushButton(tr("choose_folder_button"))
        self.choose_folder_button.setMinimumHeight(34)
        folder_row.addWidget(self.folder_label)
        folder_row.addWidget(self.folder_edit, 1)
        folder_row.addWidget(self.choose_folder_button)
        outer.addWidget(folder_box)

        action_row = QHBoxLayout()
        self.start_server_button = QPushButton()
        self.start_server_button.setMinimumHeight(44)
        self.start_server_button.setDefault(True)
        self.stop_server_button = QPushButton()
        self.stop_server_button.setMinimumHeight(44)
        action_row.addWidget(self.start_server_button, 1)
        action_row.addWidget(self.stop_server_button, 1)
        outer.addLayout(action_row)

        self.status_label = QLabel()
        self.status_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.status_label.setWordWrap(True)
        self.status_label.setAccessibleName(tr("status_label_name"))
        outer.addWidget(self.status_label)

        # The code belongs next to the address it encodes, so it is built here
        # and not at the end of the layout: a widget with no parent is a window
        # of its own, which is what this label used to become.
        self.qr_code_label = QLabel()
        self.qr_code_label.setFixedSize(200, 200)
        self.qr_code_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_code_label.setAccessibleName(tr("qr_code_placeholder"))
        self.qr_code_label.hide()

        url_box = QGroupBox(tr("group_address"))
        url_row = QHBoxLayout(url_box)
        self.url_label = QLabel(tr("url_label"))
        self.url_edit = QLineEdit()
        self.url_edit.setReadOnly(True)
        self.url_label.setBuddy(self.url_edit)
        self.copy_url_button = QPushButton(tr("copy_url_button"))
        self.open_page_button = QPushButton(tr("open_page_button"))
        url_row.addWidget(self.url_label)
        url_row.addWidget(self.url_edit, 1)
        url_row.addWidget(self.copy_url_button)
        url_row.addWidget(self.open_page_button)
        address_row = QHBoxLayout()
        address_row.addWidget(url_box, 1)
        address_row.addWidget(self.qr_code_label)
        outer.addLayout(address_row)

        self.alias_label = QLabel()
        self.alias_label.setWordWrap(True)
        outer.addWidget(self.alias_label)

        self.warning_label = QLabel()
        self.warning_label.setWordWrap(True)
        self.warning_label.setStyleSheet("color: #B45309; font-weight: 600;")
        self.warning_label.hide()
        outer.addWidget(self.warning_label)

        quick_row = QHBoxLayout()
        self.allow_upload_checkbox = QCheckBox()
        self.allow_upload_checkbox.setChecked(self.config.allow_upload)
        self.password_checkbox = QCheckBox()
        self.password_checkbox.setChecked(self.config.password_required)
        self.settings_button = QPushButton(tr("settings_title"))
        quick_row.addWidget(self.allow_upload_checkbox)
        quick_row.addWidget(self.password_checkbox)
        quick_row.addStretch()
        quick_row.addWidget(self.settings_button)
        outer.addLayout(quick_row)

        log_box = QGroupBox(tr("log_label"))
        log_layout = QHBoxLayout(log_box)
        self.log_display = QPlainTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setAccessibleName(tr("log_label"))
        log_layout.addWidget(self.log_display)
        outer.addWidget(log_box, 1)


    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icon = QIcon(str(ICON_PATH)) if ICON_PATH.exists() else self.windowIcon()
        self.tray_icon = QSystemTrayIcon(icon, self)
        self.tray_icon.setToolTip(tr("app_name"))
        menu = QMenu()
        self.tray_show_action = menu.addAction(tr("tray_show"))
        self.tray_show_action.triggered.connect(self.show_window)
        self.tray_start_action = menu.addAction(tr("start_server_button"))
        self.tray_start_action.triggered.connect(self.start_server)
        self.tray_stop_action = menu.addAction(tr("stop_server_button"))
        self.tray_stop_action.triggered.connect(self.stop_server)
        self.tray_open_action = menu.addAction(tr("menu_file_open_page"))
        self.tray_open_action.triggered.connect(self.open_share_page)
        menu.addSeparator()
        self.tray_settings_action = menu.addAction(tr("settings_title"))
        self.tray_settings_action.triggered.connect(self.show_settings)
        menu.addSeparator()
        self.tray_quit_action = menu.addAction(tr("menu_file_exit"))
        self.tray_quit_action.triggered.connect(self.quit_application)
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._tray_activated)
        self.tray_icon.show()

    def _tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window()

    # -- state --------------------------------------------------------------
    def connect_signals(self):
        self.choose_folder_button.clicked.connect(self.select_folder)
        self.start_server_button.clicked.connect(self.start_server)
        self.stop_server_button.clicked.connect(self.stop_server)
        self.copy_url_button.clicked.connect(self.copy_url)
        self.open_page_button.clicked.connect(self.open_share_page)
        self.settings_button.clicked.connect(self.show_settings)
        self.allow_upload_checkbox.toggled.connect(self._allow_upload_toggled)
        self.password_checkbox.toggled.connect(self._password_toggled)

    def _allow_upload_toggled(self, checked):
        self.config.allow_upload = checked
        save_config(self.config)
        if self.server_thread and self.server_thread.is_alive():
            self.log(tr("log_setting_needs_restart"))

    def _password_toggled(self, checked):
        if checked and not self.config.password_required:
            # A password needs words, so send the user to the dialog that has a field.
            self.password_checkbox.blockSignals(True)
            self.password_checkbox.setChecked(False)
            self.password_checkbox.blockSignals(False)
            self.show_settings(tab=1)
            return
        self.config.use_password = checked
        save_config(self.config)
        self.update_share_warning()
        if self.server_thread and self.server_thread.is_alive():
            self.log(tr("log_setting_needs_restart"))

    def retranslate_ui(self):
        self.setWindowTitle(tr("app_name"))
        self.setup_menubar()
        self.start_server_button.setText(tr("start_server_button"))
        self.stop_server_button.setText(tr("stop_server_button"))
        self.choose_folder_button.setText(tr("choose_folder_button"))
        self.allow_upload_checkbox.setText(tr("allow_upload_checkbox"))
        self.password_checkbox.setText(tr("password_checkbox"))
        self.url_label.setText(tr("url_label"))
        self.copy_url_button.setText(tr("copy_url_button"))
        self.open_page_button.setText(tr("open_page_button"))
        self.settings_button.setText(tr("settings_title"))
        self.folder_label.setText(tr("settings_folder"))
        self.qr_code_label.setText(tr("qr_code_placeholder"))
        for box, title in zip(
            self.findChildren(QGroupBox),
            (tr("group_folder"), tr("group_address"), tr("log_label")),
        ):
            box.setTitle(title)
        if self.tray_icon is not None:
            self.tray_show_action.setText(tr("tray_show"))
            self.tray_start_action.setText(tr("start_server_button"))
            self.tray_stop_action.setText(tr("stop_server_button"))
            self.tray_open_action.setText(tr("menu_file_open_page"))
            self.tray_settings_action.setText(tr("settings_title"))
            self.tray_quit_action.setText(tr("menu_file_exit"))
        if not self.server_thread or not self.server_thread.is_alive():
            self.status_label.setText(tr("status_stopped"))
        self.update_share_warning()

    def update_share_warning(self):
        """Warn about the two situations that quietly break the share."""
        messages = []
        if self.config.bind_address == WILDCARD and not self.config.password_required:
            messages.append(tr("warning_public_share"))
        if not is_reachable_from_network():
            messages.append(tr("warning_no_network"))
        self.warning_label.setText(" ".join(messages))
        self.warning_label.setVisible(bool(messages))

    # -- actions ------------------------------------------------------------
    def select_folder(self):
        start = self.share_path or str(Path.home())
        path = QFileDialog.getExistingDirectory(
            self, tr("menu_file_select_folder"), start
        )
        if path:
            self.share_path = path
            self.config.share_folder = path
            save_config(self.config)
            self.folder_edit.setText(path)
            self.log(tr("log_share_folder_selected", path))
            self.start_server_button.setEnabled(True)
            self.set_ui_state(running=False)

    def show_settings(self, tab: int | None = None):
        from settings_dialog import SettingsDialog

        running = bool(self.server_thread and self.server_thread.is_alive())
        devices = self.server_thread.devices if running else None
        dialog = SettingsDialog(
            self.config,
            translate=tr,
            devices=devices,
            server_running=running,
            languages=available_languages(),
            parent=self,
        )
        if tab is not None:
            dialog.tabs.setCurrentIndex(tab)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.config = dialog.config
            save_config(self.config)
            self.share_path = self.config.share_folder or None
            self.folder_edit.setText(self.config.share_folder)
            self.allow_upload_checkbox.setChecked(self.config.allow_upload)
            self.password_checkbox.blockSignals(True)
            self.password_checkbox.setChecked(self.config.password_required)
            self.password_checkbox.blockSignals(False)
            self.apply_theme(self.config.theme)
            self.load_themes_to_menu()
            if self.config.language != CURRENT_LANG:
                self.change_language(self.config.language)
            self.update_share_warning()
            self.set_ui_state(running=running)
            if running:
                self.log(tr("log_setting_needs_restart"))

    def start_server(self):
        if not self.share_path:
            QMessageBox.warning(
                self, tr("dialog_title_error"), tr("msg_select_folder_first")
            )
            return
        if not os.path.isdir(self.share_path):
            QMessageBox.warning(
                self, tr("dialog_title_error"), tr("settings_folder_missing")
            )
            return
        if self.server_thread and self.server_thread.is_alive():
            return

        busy = check_bind_available(self.config.bind_address, self.config.port)
        if busy:
            suggestion = find_free_port(self.config.bind_address, self.config.port)
            if suggestion is None:
                QMessageBox.warning(self, tr("dialog_title_error"), busy)
                self.set_ui_state(running=False)
                return
            answer = QMessageBox.question(
                self,
                tr("dialog_title_port_busy"),
                tr("msg_port_busy_offer", self.config.port, suggestion),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                self.set_ui_state(running=False)
                return
            self.config.port = suggestion
            save_config(self.config)

        settings = self.config.to_server_settings(
            cert_dir=str(DATA_DIR), state_dir=str(DATA_DIR)
        )
        self.log(tr("log_server_starting", settings.port))
        self.set_ui_state(running=True)
        self.status_label.setText(tr("status_starting"))
        self.server_thread = ServerThread(settings)
        self.server_thread.signals.server_started.connect(self.on_server_started)
        self.server_thread.signals.log_message.connect(self.log)
        self.server_thread.signals.server_stopped.connect(self.on_server_stopped)
        self.server_thread.start()
        if self.tray_icon is not None:
            self.tray_icon.setToolTip(tr("status_running_short", settings.port))

    def stop_server(self):
        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.stop()
            self.status_label.setText(tr("status_stopping"))

    def on_server_started(self, ip, port):
        scheme = "https" if self.config.use_tls else "http"
        url = f"{scheme}://{ip}:{port}"
        self.log(tr("log_server_started", url))
        self.status_label.setText(tr("status_running", url))
        self.url_edit.setText(url)
        self.generate_qr_pixmap(url)
        alias = getattr(self.server_thread, "mdns_url", None)
        if alias:
            self.alias_label.setText(tr("alias_available", alias))
        elif self.config.use_mdns:
            self.alias_label.setText(tr("alias_unavailable", url))
        else:
            self.alias_label.setText(tr("alias_off"))
        if self.tray_icon is not None:
            self.tray_icon.setToolTip(tr("status_running", url))

    def on_server_stopped(self):
        self.log(tr("log_server_stopped"))
        self.set_ui_state(running=False)
        self.server_thread = None
        if self.tray_icon is not None:
            self.tray_icon.setToolTip(tr("app_name"))

    def log(self, message):
        if isinstance(message, str) and message.startswith(
            (
                "[Access]",
                "[Error]",
                "[Auth]",
                "[Upload]",
                "[Security]",
                "[Info]",
                "[Files]",
            )
        ):
            text = message
        else:
            text = tr(message)
        self.log_display.appendPlainText(text)
        self.status_label.setAccessibleDescription(text)
        write_log_line(text)

    def copy_url(self):
        if self.url_edit.text():
            QGuiApplication.clipboard().setText(self.url_edit.text())
            self.log(tr("log_url_copied"))

    def open_share_page(self):
        url = self.url_edit.text()
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def set_ui_state(self, running: bool):
        self.start_server_button.setEnabled(not running and bool(self.share_path))
        self.stop_server_button.setEnabled(running)
        self.choose_folder_button.setEnabled(not running)
        self.select_folder_action.setEnabled(not running)
        self.allow_upload_checkbox.setEnabled(not running)
        self.password_checkbox.setEnabled(not running)
        self.copy_url_button.setEnabled(running)
        self.open_page_button.setEnabled(running)
        if self.tray_icon is not None:
            self.tray_start_action.setEnabled(not running and bool(self.share_path))
            self.tray_stop_action.setEnabled(running)
            self.tray_open_action.setEnabled(running)
        if not running:
            self.status_label.setText(tr("status_stopped"))
            self.url_edit.clear()
            self.alias_label.clear()
            self.qr_code_label.setPixmap(QPixmap())
            self.qr_code_label.setText(tr("qr_code_placeholder"))
            self.qr_code_label.hide()

    def generate_qr_pixmap(self, text):
        try:
            qr = qrcode.QRCode(version=1, box_size=10, border=4)
            qr.add_data(text)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = io.BytesIO()
            img.save(buffer, "PNG")
            qt_image = QImage.fromData(buffer.getvalue(), "PNG")
            pixmap = QPixmap.fromImage(qt_image)
            self.qr_code_label.setPixmap(
                pixmap.scaled(
                    self.qr_code_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            self.qr_code_label.setAccessibleName(tr("qr_code_desc", text))
            self.qr_code_label.show()
        except Exception as error:
            self.log(f"[Error] Could not generate QR code: {error}")

    def show_about_dialog(self):
        AboutDialog(self).exec()

    def check_for_updates(self):
        self.update_manager.check_for_updates(silent=False)

    def change_language(self, lang_code):
        global CURRENT_LANG
        CURRENT_LANG = lang_code
        self.config.language = lang_code
        save_config(self.config)
        apply_layout_direction(QApplication.instance(), lang_code)
        self.retranslate_ui()
        self.load_themes_to_menu()

    # -- window and tray ----------------------------------------------------
    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.start_server_button.setFocus()

    def quit_application(self):
        self._quit_requested = True
        self.stop_server()
        if self.server_thread is not None:
            self.server_thread.join(timeout=5)
        if self.tray_icon is not None:
            self.tray_icon.hide()
        QApplication.quit()

    def closeEvent(self, event):
        """Closing the window keeps the share running when the user asked for that."""
        keep_running = (
            self.config.close_to_tray
            and self.tray_icon is not None
            and not self._quit_requested
        )
        if keep_running:
            event.ignore()
            self.hide()
            if self.server_thread and self.server_thread.is_alive():
                self.tray_icon.showMessage(
                    tr("app_name"),
                    tr("tray_still_sharing"),
                    QSystemTrayIcon.MessageIcon.Information,
                    4000,
                )
            else:
                self.tray_icon.showMessage(
                    tr("app_name"),
                    tr("tray_still_open"),
                    QSystemTrayIcon.MessageIcon.Information,
                    4000,
                )
            return
        self.stop_server()
        if self.server_thread is not None:
            self.server_thread.join(timeout=5)
        if self.tray_icon is not None:
            self.tray_icon.hide()
        event.accept()


def language_name(code: str) -> str:
    names = {"en": "English", "ar": "العربية"}
    return names.get(code, code)


def theme_name(filename: str) -> str:
    key = {"dark_theme.qss": "theme_dark", "light_theme.qss": "theme_light"}.get(
        filename
    )
    return tr(key) if key else os.path.splitext(filename)[0].replace("_", " ").title()


# --- 6. Main execution ---
def run_first_run(config: AppConfig) -> None:
    dialog = FirstRunDialog(config)
    if dialog.exec() == QDialog.DialogCode.Accepted and dialog.apply():
        config.first_run_done = True
        save_config(config)


def main():
    # --smoke-test opens the window, waits one paint, prints a marker and exits 0.
    # CI uses it to prove a freshly built artifact really starts on a clean machine.
    arguments = sys.argv[1:]
    smoke_test = "--smoke-test" in arguments
    start_hidden = "--minimized" in arguments
    load_translations()
    app = QApplication(sys.argv)
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    config = load_config()
    if not config.first_run_done and not smoke_test:
        run_first_run(config)

    app.setQuitOnLastWindowClosed(not config.close_to_tray)
    apply_layout_direction(app, config.language)
    window = NaqlinkApp(config)

    if start_hidden or (config.start_minimized and not smoke_test):
        if window.tray_icon is not None:
            window.tray_icon.showMessage(
                tr("app_name"),
                tr("tray_still_open"),
                QSystemTrayIcon.MessageIcon.Information,
                4000,
            )
        else:
            window.show()
    else:
        window.show()
    if config.auto_start_server and window.share_path:
        QTimer.singleShot(200, window.start_server)
    if smoke_test:

        def _finish_smoke_test():
            try:
                print("smoke-test: window shown", flush=True)
            except OSError, ValueError:
                pass
            app.quit()

        QTimer.singleShot(1500, _finish_smoke_test)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
