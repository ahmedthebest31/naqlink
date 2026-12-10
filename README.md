# localShare

![License](https://img.shields.io/badge/License-GPLv3-blue)
![Python](https://img.shields.io/badge/Python-3.14-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Release](https://img.shields.io/github/v/release/ahmedthebest31/localShare)
![Downloads](https://img.shields.io/github/downloads/ahmedthebest31/localShare/total)

**Seamless file sharing over your local network.**

**localShare** is a lightweight, cross-platform desktop app that turns your PC into a local server. Share files between your computer and any other device (Android, iPhone, tablet, or another PC) on the same Wi-Fi network.

The core philosophy is simplicity: the receiving device needs **no app at all** — just a web browser.

## ✨ Key Features

- 📡 **No Receiver App Required** — any device with a browser downloads or uploads files directly.
- 🔀 **Two-Way Transfer** — download from the PC and upload to the PC, with drag and drop, a size cap, a free-space check, and resumable chunked uploads that show speed and time left.
- 🎬 **Video and Audio in the Browser** — a player page that remembers where each device stopped, a **Continue watching** list, subtitle conversion (`.srt` to WebVTT), and a plain download link for browsers that cannot play the file.
- 📺 **Television Mode** — larger rows and buttons, thick focus rings and arrow-key movement for a remote control, switched on by the TV mode button or by adding `?tv=1` to the address.
- 🔐 **Password Protection** — a login page with a scrypt hash, a per-client lockout after repeated wrong passwords, and a saved password so it survives a restart.
- 📏 **Upload Size Limit** — cap uploads from 1 MB to 100 GB.
- 🗂️ **Folder Browsing** — subfolders, breadcrumbs, sizes and dates, delete and rename from the browser, and one click to download a whole folder as a zip.
- 🏷️ **Named Devices** — each device names itself, the window lists who is connected, and one device can be disconnected without disturbing the others.
- 🔗 **Guest Links** — hand out a short link for one file with an expiry, without giving the password away.
- 📱 **QR Code Access** — scan the code with your phone to open the share instantly.
- 🌙 **Dark & Light Themes** — switchable from the menu or the settings dialog.
- 🈯 **English and Arabic** — Modern Standard Arabic with a full right-to-left interface, for the window and for the page other devices open.
- 🧭 **A Stable Address** — an optional `.local` name (`localshare-<id>.local`) that survives a change of network, with the IP address shown whenever the name is not available.
- 🖥️ **Runs in the Tray** — closing the window keeps sharing; the tray starts and stops the share and quits. Start minimised, start with the system, and stop the share automatically after an idle period.
- ♿ **Built for Screen Readers** — every control has a label tied to it, status changes are announced as text, and nothing depends on seeing where something is.
- 🛡️ **Security First** — a session cookie and CSRF token on every change, hidden dotfiles, documents forced to download instead of rendering, no server banner, and optional HTTPS.
- 🔄 **Automatic Updates** — the app checks for new versions and installs them silently.
- 💻 **Truly Cross-Platform** — one codebase for Windows, macOS, and Linux.

## 📥 Download

Grab the latest release from the [Releases page](https://github.com/ahmedthebest31/localShare/releases):

- 🪟 **Windows Installer** (`localShare_Setup.exe`) — Inno Setup installer, installs per user into `%LOCALAPPDATA%\localShare`.
- 📦 **Windows Portable** (`localShare-win-x64-Portable.zip`) — self-contained executable, no installation required.
- 🐧 **Linux** (`localShare-linux-x64.zip`) — self-contained portable executable.
- 🍎 **macOS** (`localShare-mac-x64.zip`) — self-contained portable executable.
- ✅ **checksums-*.txt** — SHA256 checksums for verifying every asset.

## 🐧 Linux Requirements

The Linux build is produced on Ubuntu 22.04, so it runs on any distribution with **glibc 2.35 or newer** (Ubuntu 22.04+, Debian 12+, Fedora 36+, and their derivatives).

Qt needs a few system libraries that are not installed on a minimal desktop or server image. On Debian/Ubuntu:

```bash
sudo apt-get install -y libegl1 libgl1 libxkbcommon0 libdbus-1-3 libxcb-cursor0
```

On Fedora/RHEL:

```bash
sudo dnf install -y mesa-libGL libxkbcommon dbus-libs xcb-util-cursor
```

Without `libxcb-cursor0` (Qt 6.5+) the window never appears and Qt prints `Could not load the Qt platform plugin "xcb"`.

## 🚀 How to Use

1. Run the application. The first run says plainly that the folder you pick will be visible to every device on the network, and offers a password right there.
2. Choose the folder to share.
3. Click **Start sharing**.
4. Scan the displayed QR code with your phone, or type the shown address into any browser on the local network.
5. Everything else lives in **Settings**: uploads and the size cap, delete and rename, hidden files, the password, HTTPS, the idle timeout, the `.local` name, the connected devices, the theme and the language, and whether closing the window keeps the share running.

### Command line

| Flag | What it does |
| --- | --- |
| `--minimized` | Start in the tray without opening the window. |
| `--smoke-test` | Open the window, print `smoke-test: window shown` and exit, so a build can be checked on a clean machine. |

### Where settings live

`config.json` in the application data folder: `%LOCALAPPDATA%\localShare` on Windows, and the program's own folder when run from source. The password is stored only as a scrypt hash. `activity.log` sits next to it and keeps what the window shows, rotated at half a megabyte.

## 🛠️ Technical Details

Built with:

- 🐍 **Python 3.14**
- 🧩 **PySide6** — modern desktop GUI
- 🏭 **Flask** — web server backend
- 🔐 **cryptography** — the self-signed certificate for HTTPS
- 🧭 **zeroconf** — optional, only for the `.local` name
- 📦 **uv** — fast, reliable dependency management
- 📦 **PyInstaller** — standalone executables
- 🪟 **Inno Setup** — Windows installer

## 🔄 Automatic Updates

localShare checks for updates on startup. On Windows, when a new version is available, the installer downloads, is checked against the SHA-256 published with the same release, and only then runs silently and restarts the app. If the download does not match, or the release publishes no checksum, the file is deleted and never run, and the window offers the release page so you can download it yourself. On macOS and Linux, in-app updates are not available; download the latest release from the Releases page.

The updater refuses any download link that is not https on a GitHub release host, ignores a version that is not newer than the one you run, and treats the published manifest as untrusted input. It cannot protect you from the repository itself being taken over, since the manifest and the checksum come from the same place.

## 🧪 Development

```bash
uv sync --group dev --extra mdns
uv run ruff check .
uv run pytest -q
```

The suite covers the server, the storage layer, the security helpers, the
templates, the settings, the window and the dialogs. The window and the dialogs
are tested headless with `QT_QPA_PLATFORM=offscreen`.

## 🚀 Releasing

1. Set the new version in `pyproject.toml`, `localShare_build.iss` and `version.json`. The release workflow refuses to build when the tag and those three disagree.
2. Write the release notes in the GitHub release; they become the "what's new" text users see.
3. Publish the release. The workflow builds Windows, Linux and macOS, smoke tests the Windows executable, packages the installer, uploads everything with checksums, and then writes `version.json` for the new tag and commits it back to main.
4. If the release is missing `localShare_Setup.exe` or `checksums-windows.txt`, the manifest job fails instead of publishing a URL that would not work. A prerelease is skipped, so it cannot take over the update for everyone else.

Nothing else has to be edited by hand, and the updater always reads a manifest that points at assets which really exist.

## 📄 License

This project is licensed under the [GNU General Public License v3.0](LICENSE). Feel free to contribute, fork, or report issues.
