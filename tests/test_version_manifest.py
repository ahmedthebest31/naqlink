"""The version shown to the user must match the version that ships."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_versions_agree():
    project = re.search(
        r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(), re.MULTILINE
    )
    assert project
    manifest = json.loads((ROOT / "version.json").read_text())
    installer = re.search(
        r'#define MyAppVersion\s+"([^"]+)"', (ROOT / "localShare_build.iss").read_text()
    )
    assert project.group(1) == manifest["version"]
    assert installer and installer.group(1) == manifest["version"]


def test_the_download_url_points_at_that_version():
    manifest = json.loads((ROOT / "version.json").read_text())
    assert f"/v{manifest['version']}/" in manifest["direct_download_url"]
    assert manifest["whats_new"].strip()
