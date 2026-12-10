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


def test_every_top_level_module_is_declared_for_packaging():
    """A module missing from py-modules ships a broken wheel and sdist."""
    import glob
    import os
    import tomllib

    root = Path(__file__).resolve().parent.parent
    declared = set(
        tomllib.loads((root / "pyproject.toml").read_text())["tool"]["setuptools"][
            "py-modules"
        ]
    )
    present = {
        os.path.splitext(os.path.basename(path))[0]
        for path in glob.glob(str(root / "*.py"))
    }
    assert present - declared == set(), "undeclared modules: " + ", ".join(
        sorted(present - declared)
    )
    assert declared - present == set(), "declared but missing: " + ", ".join(
        sorted(declared - present)
    )
