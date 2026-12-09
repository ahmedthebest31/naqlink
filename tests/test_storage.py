import os
import zipfile

import pytest

from storage import (
    Entry,
    UnsafePath,
    build_zip,
    free_space,
    icon_for,
    list_directory,
    path_is_hidden,
    remove_entry,
    rename_entry,
    reserve_path,
    resolve_within,
    sanitize_filename,
    unique_filename,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        (
            "\u062a\u0642\u0631\u064a\u0631-\u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639.pdf",
            "\u062a\u0642\u0631\u064a\u0631-\u0627\u0644\u0627\u062c\u062a\u0645\u0627\u0639.pdf",
        ),
        ("\u0444\u0430\u0439\u043b.txt", "\u0444\u0430\u0439\u043b.txt"),
        ("\u5831\u544a\u66f8.docx", "\u5831\u544a\u66f8.docx"),
        ("\U0001f389 party.mp4", "\U0001f389 party.mp4"),
        ("caf\u00e9 (1).jpg", "caf\u00e9 (1).jpg"),
    ],
)
def test_sanitizer_keeps_any_script(raw, expected):
    assert sanitize_filename(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("../../etc/passwd", "passwd"),
        ("..\\..\\windows\\system32\\x.dll", "x.dll"),
        ("/absolute/path/name.txt", "name.txt"),
        (".env", "env"),
        ("..hidden..", "hidden"),
        ("bad\x00name.txt", "badname.txt"),
        ("what?.txt", "what.txt"),
        ("CON.txt", "_CON.txt"),
        ("  spaced  out  .txt", "spaced out .txt"),
    ],
)
def test_sanitizer_neutralises_dangerous_names(raw, expected):
    assert sanitize_filename(raw) == expected


def test_sanitizer_rejects_empty_names():
    assert sanitize_filename("") == ""
    assert sanitize_filename("../") == ""
    assert sanitize_filename("...") == ""


def test_sanitizer_limits_length_but_keeps_the_extension():
    long_name = "\u0645" * 400 + ".pdf"
    cleaned = sanitize_filename(long_name)
    assert len(cleaned) <= 180
    assert cleaned.endswith(".pdf")


def test_resolve_within_blocks_traversal(tmp_path):
    (tmp_path / "sub").mkdir()
    assert resolve_within(tmp_path, "sub") == tmp_path.resolve() / "sub"
    with pytest.raises(UnsafePath):
        resolve_within(tmp_path, "../outside")


def test_resolve_within_blocks_symlink_escape(tmp_path):
    outside = tmp_path.parent / "outside-target"
    outside.mkdir(exist_ok=True)
    link = tmp_path / "link"
    if not link.exists():
        link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(UnsafePath):
        resolve_within(tmp_path, "link")


def test_path_is_hidden():
    assert path_is_hidden(".git/config")
    assert path_is_hidden("sub/.env")
    assert not path_is_hidden("docs/readme.txt")


def test_list_directory_sorts_folders_first(tmp_path):
    (tmp_path / "zebra").mkdir()
    (tmp_path / "apple.txt").write_text("a", encoding="utf-8")
    (tmp_path / "Banana.txt").write_text("b", encoding="utf-8")
    names = [entry.name for entry in list_directory(tmp_path)]
    assert names == ["zebra", "apple.txt", "Banana.txt"]


def test_list_directory_reports_size_and_date(tmp_path):
    (tmp_path / "file.txt").write_text("hello", encoding="utf-8")
    entry = list_directory(tmp_path)[0]
    assert isinstance(entry, Entry)
    assert entry.size == 5
    assert entry.modified > 0
    assert entry.is_dir is False
    assert entry.relative == "file.txt"


def test_list_directory_hides_dotfiles(tmp_path):
    (tmp_path / ".env").write_text("x", encoding="utf-8")
    assert list_directory(tmp_path) == []
    assert [entry.name for entry in list_directory(tmp_path, show_hidden=True)] == [
        ".env"
    ]


def test_list_directory_skips_symlinks_that_point_nowhere(tmp_path):
    (tmp_path / "dangling").symlink_to(tmp_path / "missing")
    assert list_directory(tmp_path) == []


def test_reserve_path_never_reuses_a_name(tmp_path):
    first = reserve_path(tmp_path, "report.pdf")
    second = reserve_path(tmp_path, "report.pdf")
    assert first.name == "report.pdf"
    assert second.name == "report (1).pdf"
    assert first.exists() and second.exists()


def test_unique_filename_matches_reserve_path(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    assert unique_filename(tmp_path, "a.txt") == "a (1).txt"


def test_remove_entry_deletes_files_and_folders(tmp_path):
    (tmp_path / "file.txt").write_text("x", encoding="utf-8")
    (tmp_path / "folder").mkdir()
    (tmp_path / "folder" / "inner.txt").write_text("y", encoding="utf-8")
    remove_entry(tmp_path, "file.txt")
    remove_entry(tmp_path, "folder")
    assert os.listdir(tmp_path) == []


def test_remove_entry_refuses_the_share_root(tmp_path):
    with pytest.raises(UnsafePath):
        remove_entry(tmp_path, "")


def test_rename_entry_keeps_the_script(tmp_path):
    (tmp_path / "old.txt").write_text("x", encoding="utf-8")
    rename_entry(tmp_path, "old.txt", "\u0645\u0644\u0641 \u062c\u062f\u064a\u062f.txt")
    assert (tmp_path / "\u0645\u0644\u0641 \u062c\u062f\u064a\u062f.txt").exists()


def test_rename_entry_refuses_an_existing_name(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "b.txt").write_text("y", encoding="utf-8")
    with pytest.raises(FileExistsError):
        rename_entry(tmp_path, "a.txt", "b.txt")


def test_rename_entry_neutralises_traversal(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    renamed = rename_entry(tmp_path, "a.txt", "../escape.txt")
    assert renamed == tmp_path.resolve() / "escape.txt"
    assert renamed.exists()


def test_build_zip_contains_the_folder_contents(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.txt").write_text("alpha", encoding="utf-8")
    (tmp_path / "docs" / "nested").mkdir()
    (tmp_path / "docs" / "nested" / "b.txt").write_text("beta", encoding="utf-8")
    (tmp_path / "docs" / ".secret").write_text("no", encoding="utf-8")

    archive_path = build_zip(tmp_path, "docs")
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        assert "docs/a.txt" in names
        assert "docs/nested/b.txt" in names
        assert all(".secret" not in name for name in names)
    archive_path.unlink()


def test_free_space_is_positive(tmp_path):
    assert free_space(tmp_path) > 0


def test_icons_by_type():
    assert icon_for("movie.mp4") == "icon-video"
    assert icon_for("song.mp3") == "icon-audio"
    assert icon_for("photo.png") == "icon-image"
    assert icon_for("notes.txt") == "icon-text"
    assert icon_for("bundle.zip") == "icon-archive"
    assert icon_for("thing.bin") == "icon-file"
    assert icon_for("folder", is_dir=True) == "icon-folder"


def test_human_size():
    from storage import human_size

    assert human_size(0) == "0 B"
    assert human_size(512) == "512 B"
    assert human_size(2048) == "2 KB"
    assert human_size(1536 * 1024) == "1.5 MB"
    assert human_size(5 * 1024**3) == "5.0 GB"


def test_human_time_is_readable():
    from storage import human_time

    assert len(human_time(0)) == 16
    assert "-" in human_time(0)
