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

`config.json` in the application data folder: `%LOCALAPPDATA%\localShare` on Windows, and the program's own folder when run from source. The program creates it the first time it runs; it is not part of the repository, because it holds your folder, your settings and the hash of your password. `activity.log` sits next to it and keeps what the window shows, rotated at half a megabyte. Both are ignored by git.

Delete `config.json` to go back to the defaults; the folder and the password are forgotten with it.

## ⚙️ Settings

Everything the program remembers lives in **Settings**, in five tabs. The port and the address to listen on sit next to the folder, because they decide the address other devices type in.

| Tab | Setting | Default | What it does |
| --- | --- | --- | --- |
| Sharing | Folder | none | The one folder the share shows, with everything inside it. Nothing outside it can be opened, whatever a visitor asks for. |
| Sharing | Port | 8000 | The number in the address, `http://192.168.1.20:8000`. If another program already holds it, the window offers the next free port and remembers the answer. |
| Sharing | Listen on | All network interfaces | All of them, or this device only, which is useful for trying the share on the same machine. |
| Sharing | Allow uploads | off | Lets visitors send files to you. They land in the shared folder. |
| Sharing | Rename uploads with device name | off | Adds the sending device's name to each upload, so two phones sending `photo.jpg` do not replace each other's file. |
| Sharing | Limit upload file size | on, 2048 MB | Refuses anything bigger, between 1 MB and 100 GB. The size is checked while the file is written, not only from what the browser claims. |
| Sharing | Let visitors delete and rename files | on | Shows the delete and rename buttons in the browser. |
| Sharing | Show hidden files | off | Files and folders whose name starts with a dot stay out of the listing. |
| Security | Use a password | off | While it is off, any device on the network can open the share. The password is stored only as a scrypt hash. |
| Security | Use HTTPS | off | Serves the share over HTTPS with a self-signed certificate. Browsers warn once about the certificate. |
| Security | Stop the share after | 30 minutes | Stops the server when nobody has asked it for anything for that long. It can be set to never. |
| Network | Publish a .local name | on | Gives the share a name like `localshare-a1b2c3.local` that survives a change of network. When the name is not available the window shows the IP address instead. |
| Network | Connected devices | | The devices that have opened the share, with a Disconnect button for each, and Allow again to let one back in. |
| Appearance | Language | English | English or Arabic. Arabic switches the whole interface to right to left. |
| Appearance | Theme | Dark | Dark or light, for the window and for the page other devices open. |
| Behaviour | Start minimised in the tray | off | Opens without showing the window. |
| Behaviour | Start when I sign in to this computer | off | A Windows run-key entry or a Linux autostart file. macOS is not supported and the switch says so. |
| Behaviour | Start sharing as soon as the window opens | off | Starts the server at launch instead of waiting for the button. |
| Behaviour | Keep sharing in the tray when the window is closed | on | Closing the window leaves the share running. The tray icon stops it, reopens the window or quits. |

### Guest links

A guest link hands one file or one folder to somebody without giving them the password. Open the row's menu in the browser, choose the guest link, and say how many minutes it should work; the share page shows an address you can send. Anyone who opens that address gets that one entry until it expires, and the longest expiry is 24 hours. The links are held in memory, so stopping the share or quitting the program cancels all of them.

### Idle timeout

The share stops itself when nothing has asked it for anything for the time set in Settings, 30 minutes by default, so it is not left open on the network after everybody has gone. Any request counts: browsing a folder, downloading a file, a video being streamed, or somebody opening a guest link. Set it to never to keep the share running until you stop it yourself. The window stays open and the share can be started again from it.

## 🔒 What protects the share

- Nothing leaves your network. The server listens on your own machine and the only way in is an address on the local network. There is no relay, no cloud service and no account to sign in to.
- With no password set, every device on the network can open the share. That is the default, and the first run says it plainly before anything is shared.
- Every path a visitor asks for is resolved and checked against the shared folder, so `..` and a link pointing outside it are refused rather than followed.
- Once a password is set, every change (uploads, deletes, renames, guest links) has to come from a signed-in session and carry its CSRF token, so a page on another site cannot make your browser do something here. Wrong passwords are counted per device and locked out for a while, longer each time. With no password set there is no session to protect and the token is not asked for.
- An upload is written to a temporary file inside the share and only renamed into place once it is complete, so a half-sent file never appears as a finished one.
- The password is kept as a scrypt hash, and the salt and cost travel with it, so the file cannot be read to recover the password.
- HTTPS is off by default, which means the traffic on a home network is plain HTTP. Turning it on encrypts it, with a self-signed certificate that makes the browser warn once; the certificate proves nothing to somebody who was not told to expect it.
- There are no accounts and no per-file permissions: one password for everyone who is let in, and nothing stops a visitor from downloading everything they can see.
- The `.local` name is a convenience for typing the address, not a protection.

The honest limit: localShare is built to share a folder with people on a network you already trust, usually your own home. It is not a way to publish files to the internet, and the password is there to keep out a neighbour, not an attacker who already has your network.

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

localShare checks for updates on startup, and can skip a version or be reminded later. On Windows, when a new version is available, the installer downloads, is checked against the SHA-256 published with the same release, and only then runs silently and restarts the app. If the download does not match, or the release publishes no checksum, the file is deleted and never run, and the window offers the release page so you can download it yourself. On macOS and Linux, in-app updates are not available; download the latest release from the Releases page.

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

The version lives in four places: the git tag (`v1.0.0`), `pyproject.toml`, `localShare_build.iss` and `version.json`. They must agree, and the workflow refuses to build when they do not.

1. Set the version in `pyproject.toml`, `localShare_build.iss` and `version.json`, commit it, and push the tag, for example `git tag v1.0.0 && git push origin v1.0.0`.
2. Write the release notes in the GitHub release. They become the "what's new" text in the update prompt, so plain sentences are better than a list of commit subjects.
3. Publish the release. The workflow checks the tag against the three files, builds Windows, Linux and macOS, smoke tests the Windows executable, packages the installer, uploads everything with checksums, and then writes `version.json` for that tag, with the download address of the installer it just uploaded and the notes as the "what's new" text, and commits it back to main.
4. The manifest job fails, loudly and without committing, when the release has no `localShare_Setup.exe` or no `checksums-windows.txt`, because a manifest without either would point every installed copy at a file that is not there. A prerelease is skipped, so it cannot take over the update for everyone else.

Nothing else is edited by hand, and the updater only ever reads a manifest that points at assets which really exist. A change to the updater itself, like any other change, reaches installed copies when the next release is published, since that is when the manifest is written.

## 📄 License

This project is licensed under the [GNU General Public License v3.0](LICENSE). Feel free to contribute, fork, or report issues.
