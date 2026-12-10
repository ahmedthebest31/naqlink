"""The script that writes version.json when a release is published."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import update_version_manifest as manifest_tool

INSTALLER_URL = "https://github.com/ahmedthebest31/naqlink/releases/download/v1.0.0/naqlink-windows-x64-setup.exe"


def assets(**overrides):
    base = [
        {"name": "naqlink-windows-x64-setup.exe", "browser_download_url": INSTALLER_URL},
        {
            "name": "checksums-windows-x64.txt",
            "browser_download_url": INSTALLER_URL.replace(
                "naqlink-windows-x64-setup.exe", "checksums-windows-x64.txt"
            ),
        },
    ]
    for name, url in overrides.items():
        for item in base:
            if item["name"] == name:
                item["browser_download_url"] = url
    return base


def run(tmp_path, tag="v1.0.0", asset_list=None, notes="Faster uploads."):
    assets_file = tmp_path / "assets.json"
    assets_file.write_text(
        json.dumps({"assets": asset_list if asset_list is not None else assets()})
    )
    notes_file = tmp_path / "notes.txt"
    notes_file.write_text(notes, encoding="utf-8")
    output = tmp_path / "version.json"
    code = manifest_tool.main(
        [
            "--tag",
            tag,
            "--assets-json",
            str(assets_file),
            "--notes-file",
            str(notes_file),
            "--output",
            str(output),
        ]
    )
    return code, output


def test_a_published_release_gets_a_manifest(tmp_path):
    code, output = run(tmp_path)
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written == {
        "version": "1.0.0",
        "direct_download_url": INSTALLER_URL,
        "whats_new": "Faster uploads.",
    }


def test_the_tag_may_or_may_not_carry_a_v(tmp_path):
    code, output = run(tmp_path, tag="1.0.0")
    assert code == 0
    assert json.loads(output.read_text(encoding="utf-8"))["version"] == "1.0.0"


def test_a_tag_that_is_not_a_version_is_refused(tmp_path):
    code, output = run(tmp_path, tag="nightly")
    assert code == 2
    assert not output.exists()


def test_a_missing_installer_asset_fails_loudly(tmp_path):
    code, output = run(tmp_path, asset_list=[assets()[1]])
    assert code == 2
    assert not output.exists()


def test_a_missing_checksums_asset_fails_loudly(tmp_path):
    # Without the checksum file every installed copy would refuse the update.
    code, output = run(tmp_path, asset_list=[assets()[0]])
    assert code == 2
    assert not output.exists()


def test_an_installer_url_off_github_is_refused(tmp_path):
    code, output = run(
        tmp_path,
        asset_list=assets(
            **{"naqlink-windows-x64-setup.exe": "https://evil.example.com/naqlink-windows-x64-setup.exe"}
        ),
    )
    assert code == 2
    assert not output.exists()


def test_an_installer_url_on_plain_http_is_refused(tmp_path):
    code, output = run(
        tmp_path,
        asset_list=assets(
            **{"naqlink-windows-x64-setup.exe": INSTALLER_URL.replace("https://", "http://")}
        ),
    )
    assert code == 2
    assert not output.exists()


def test_empty_notes_get_a_readable_fallback(tmp_path):
    code, output = run(tmp_path, notes="   ")
    assert code == 0
    assert (
        json.loads(output.read_text(encoding="utf-8"))["whats_new"]
        == "naqlink 1.0.0."
    )


def test_the_manifest_satisfies_the_updater_and_the_version_test(tmp_path):
    """The written file must pass the checks the app and the suite apply."""
    code, output = run(tmp_path)
    assert code == 0
    written = json.loads(output.read_text(encoding="utf-8"))
    from update_manager import parse_release

    release = parse_release(written, "0.9.0")
    assert release.version == "1.0.0"
    assert release.url == INSTALLER_URL
    assert release.whats_new == "Faster uploads."


def test_the_script_runs_from_the_command_line(tmp_path):
    assets_file = tmp_path / "assets.json"
    assets_file.write_text(json.dumps({"assets": assets()}))
    output = tmp_path / "version.json"
    result = subprocess.run(
        [
            sys.executable,
            str(Path(manifest_tool.__file__)),
            "--tag",
            "v1.0.0",
            "--assets-json",
            str(assets_file),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "version=1.0.0" in result.stdout
    assert output.exists()


def test_a_broken_asset_file_is_refused(tmp_path):
    assets_file = tmp_path / "assets.json"
    assets_file.write_text("{not json")
    code = manifest_tool.main(
        [
            "--tag",
            "v1.0.0",
            "--assets-json",
            str(assets_file),
            "--output",
            str(tmp_path / "v.json"),
        ]
    )
    assert code == 2


def test_markdown_headings_become_plain_lines():
    manifest = manifest_tool.build_manifest(
        "1.0.0", INSTALLER_URL, "## 1.0.0\n\n- Faster uploads\n- Arabic"
    )
    assert manifest["whats_new"] == "1.0.0\n\n- Faster uploads\n- Arabic"
