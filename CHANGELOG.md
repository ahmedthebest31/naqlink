# Changelog

All notable changes to localShare are documented here.

## [Unreleased]

### Added
- Settings dialog covering every option, with the folder, port, bind address, uploads and size cap, delete and rename, hidden files, password, HTTPS, idle timeout, `.local` name, connected devices, theme, language and start-up behaviour.
- Tray icon: closing the window keeps sharing, with start, stop, open and quit from the tray, start minimised and start with the system.
- First run that states in plain words that the chosen folder is visible to every device on the network, and offers a password before anything is shared.
- Device names, a list of connected devices in the settings, and disconnecting one device.
- Guest links: a short link for a single file with an expiry.
- Video and audio player page with per-device resume, a Continue watching list, subtitle conversion and a download fallback.
- Folder browsing, delete and rename from the browser, and downloading a folder as a zip.
- Resumable chunked uploads with progress, speed and time left, a size cap and a free-space check.
- Television mode and a web app manifest.
- Modern Standard Arabic interface with right-to-left layout, for the window and the share page.
- Optional `.local` name for the share, with a visible fallback to the IP address.
- Automatic stop after an idle period.
- The activity log is also written to `activity.log`, rotated at half a megabyte.
- A busy port offers the next free one instead of only reporting the problem.

### Changed
- Publishing a release now writes `version.json` from the uploaded assets and commits it to main, so the updater never points at a release that no longer exists. A missing installer or checksum asset fails the job, and a prerelease is skipped.
- The password is stored as a scrypt hash and survives a restart; the login is a page with a session cookie instead of HTTP Basic.
- Uploads keep their original names, are written atomically and are checked against the available space.
- The default network address is the one the default route uses, not the lowest IP as a string.

### Fixed
- The wheel and sdist now declare every module; they previously shipped four of them and would have failed on import.
- A busy port is reported in the Activity Log and the socket is closed when the share stops.
- Dotfiles are hidden by default and documents are forced to download instead of rendering.
- File names keep their Unicode characters and paths are checked for containment.
- File type icons are drawn as SVG instead of relying on emoji fonts.

### Security
- CSRF token on every state-changing request, a login throttle with an escalating lockout, no server banner, and optional HTTPS with a self-signed certificate.
- The updater now validates the published manifest, refuses anything but https on a GitHub release host (including every redirect hop), refuses a version that is not strictly newer, checks that the file is a Windows program, and compares its SHA-256 with the checksum published in the same release before running it. A mismatch, a missing checksum or a truncated download means the file is deleted and never run, and the window offers the release page instead.

### Notes
- The release build installs the optional zeroconf responder so the `.local` name works out of the box.

## [1.0.0] - 2026-11-03

### Added
- Cross-platform desktop file sharing over the local network.
- Two-way transfers (download and upload) via any browser.
- Optional password protection and upload size limits.
- QR code access, dark/light themes, list/grid view.
- Automatic updates on Windows.
- Hardened path handling and upload validation.

### Notes
- First stable release.
