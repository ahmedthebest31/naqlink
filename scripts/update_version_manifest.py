"""Write version.json for a release that has just been published.

The updater in every installed copy reads this file from main, so it has to
carry the new version, the URL of the installer that was really uploaded, and
something to show in the update dialog. Doing that by hand is the step people
forget, which leaves the updater pointing at a release that no longer exists.

The script refuses to write anything unless the assets it needs are actually on
the release, and it names the asset it found rather than assuming a file name,
so a renamed artifact fails loudly here instead of silently on a user's machine.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

INSTALLER_NAME = "naqlink-windows-x64-setup.exe"
CHECKSUMS_NAME = "checksums-windows-x64.txt"
REQUIRED_ASSETS = (INSTALLER_NAME, CHECKSUMS_NAME)
ALLOWED_HOSTS = frozenset({"github.com", "www.github.com"})
VERSION_PATTERN = re.compile(r"^\d+(\.\d+)*$")


class ManifestError(Exception):
    """Something about the release makes a correct manifest impossible."""


def version_from_tag(tag: str) -> str:
    """v1.2.3 and 1.2.3 both mean 1.2.3."""
    version = str(tag or "").strip()
    if version.startswith(("v", "V")):
        version = version[1:]
    if not VERSION_PATTERN.match(version):
        raise ManifestError(f"tag {tag!r} is not a version number")
    return version


def _assets_from(payload) -> list[dict]:
    if isinstance(payload, dict):
        payload = payload.get("assets", [])
    if not isinstance(payload, list):
        raise ManifestError("the asset list could not be read")
    return [item for item in payload if isinstance(item, dict)]


def installer_url(assets: list[dict]) -> str:
    """The download URL of the installer, checked before it is published."""
    names = {item.get("name"): item for item in assets}
    missing = [name for name in REQUIRED_ASSETS if name not in names]
    if missing:
        raise ManifestError(
            "the release is missing "
            + ", ".join(missing)
            + "; refusing to publish a manifest"
        )
    url = str(names[INSTALLER_NAME].get("browser_download_url") or "").strip()
    if not url:
        raise ManifestError("the installer asset has no download URL")
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise ManifestError("the installer URL is not https")
    if (parts.hostname or "").lower() not in ALLOWED_HOSTS:
        raise ManifestError("the installer URL is not on GitHub")
    if not parts.path.endswith("/" + INSTALLER_NAME):
        raise ManifestError("the installer URL does not point at the installer")
    return url


def plain_notes(notes: str) -> str:
    """Release notes are markdown; the update box shows plain text."""
    lines = []
    for line in str(notes or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            stripped = stripped.lstrip("#").strip()
        lines.append(stripped)
    text = "\n".join(lines)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.strip()


def build_manifest(version: str, download_url: str, notes: str) -> dict:
    notes = plain_notes(notes)
    if not notes:
        notes = f"naqlink {version}."
    return {
        "version": version,
        "direct_download_url": download_url,
        "whats_new": notes,
    }


def write_manifest(path: Path, manifest: dict) -> None:
    path.write_text(
        json.dumps(manifest, indent=4, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="release tag, for example v1.2.3")
    parser.add_argument(
        "--assets-json", required=True, help="file holding the release asset list"
    )
    parser.add_argument("--notes-file", help="file holding the release notes")
    parser.add_argument("--output", default="version.json")
    args = parser.parse_args(argv)

    try:
        version = version_from_tag(args.tag)
        assets = _assets_from(
            json.loads(Path(args.assets_json).read_text(encoding="utf-8"))
        )
        url = installer_url(assets)
    except (ManifestError, OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    notes = ""
    if args.notes_file:
        try:
            notes = Path(args.notes_file).read_text(encoding="utf-8")
        except OSError as error:
            print(
                f"warning: could not read the release notes: {error}", file=sys.stderr
            )

    manifest = build_manifest(version, url, notes)
    write_manifest(Path(args.output), manifest)
    print(
        f"version.json: version={manifest['version']} url={manifest['direct_download_url']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
