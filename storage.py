"""Filesystem work inside the shared folder: names, paths, listings, archives."""

from __future__ import annotations

import mimetypes
import os
import shutil
import tempfile
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

MAX_NAME_LENGTH = 180
INVALID_NAME_CHARS = frozenset('/\\:*?"<>|')
TEMP_DIR_NAME = ".localshare-tmp"
WINDOWS_RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{number}" for number in range(1, 10)}
    | {f"lpt{number}" for number in range(1, 10)}
)


class UnsafePath(ValueError):
    """Raised when a requested path would leave the shared folder."""


@dataclass(frozen=True)
class Entry:
    """One row in a folder listing."""

    name: str
    relative: str
    is_dir: bool
    size: int
    modified: float
    icon: str


def human_size(size: int) -> str:
    """Format a byte count the way a file manager does."""
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in ("KB", "MB", "GB", "TB"):
        value /= 1024
        if value < 1024:
            if value >= 100 or unit == "KB":
                return f"{value:.0f} {unit}"
            return f"{value:.1f} {unit}"
    return f"{value:.1f} PB"


def human_time(timestamp: float) -> str:
    """Local date and time for a file's modified stamp."""
    import datetime as dt

    return dt.datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")


def is_hidden_name(name: str) -> bool:
    return name.startswith(".")


def icon_for(name: str, is_dir: bool = False) -> str:
    if is_dir:
        return "icon-folder"
    mime_type, _ = mimetypes.guess_type(name)
    if not mime_type:
        return "icon-file"
    main_type = mime_type.split("/")[0]
    if main_type == "video":
        return "icon-video"
    if main_type == "audio":
        return "icon-audio"
    if main_type == "image":
        return "icon-image"
    if main_type == "text":
        return "icon-text"
    if "zip" in mime_type or "rar" in mime_type or "tar" in mime_type:
        return "icon-archive"
    return "icon-file"


def sanitize_filename(raw_name: str) -> str:
    """Turn a client-supplied name into a safe file name, keeping its script.

    werkzeug's secure_filename strips everything outside ASCII, which turned
    an Arabic upload into "-.pdf" and refused a purely non-Latin name
    outright. This keeps letters in any script, drops the characters that can
    escape the folder or break a Windows file system, and never returns a
    name that starts with a dot.
    """
    if not raw_name:
        return ""

    name = raw_name.replace("\\", "/").split("/")[-1]
    name = unicodedata.normalize("NFC", name)
    cleaned = []
    for character in name:
        if character in INVALID_NAME_CHARS:
            continue
        category = unicodedata.category(character)
        if category.startswith("C"):  # control and format characters
            continue
        cleaned.append(character)
    name = "".join(cleaned)
    name = " ".join(name.split())
    name = name.strip(" .")

    stem, extension = os.path.splitext(name)
    if len(name) > MAX_NAME_LENGTH:
        keep = MAX_NAME_LENGTH - len(extension)
        stem = stem[: max(keep, 1)]
        name = f"{stem}{extension}"

    if not stem:
        return ""
    if stem.lower() in WINDOWS_RESERVED:
        name = f"_{name}"
    return name


def safe_relative(root, requested: str) -> str:
    """Normalise a client path and refuse anything that escapes root."""
    raw = (requested or "").replace("\\", "/")
    parts = [part for part in raw.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise UnsafePath(requested)
    return "/".join(parts)


def resolve_within(root, requested: str) -> Path:
    """Absolute path for a relative request, guaranteed to stay inside root."""
    relative = safe_relative(root, requested)
    root_path = Path(root).resolve()
    target = (root_path / relative).resolve() if relative else root_path
    if target != root_path and root_path not in target.parents:
        raise UnsafePath(requested)
    return target


def is_within(root, candidate: Path) -> bool:
    root_path = Path(root).resolve()
    candidate = Path(candidate).resolve()
    return candidate == root_path or root_path in candidate.parents


def path_is_hidden(relative: str) -> bool:
    """True when any segment starts with a dot, or the path is unsafe at all."""
    try:
        normalised = safe_relative("", relative)
    except UnsafePath:
        return True
    return any(is_hidden_name(part) for part in normalised.split("/") if part)


def list_directory(root, relative: str = "", show_hidden: bool = False) -> list[Entry]:
    """Folders first, then files, each alphabetically."""
    target = resolve_within(root, relative)
    if not target.is_dir():
        raise UnsafePath(relative)

    entries: list[Entry] = []
    try:
        children = sorted(os.listdir(target), key=str.casefold)
    except OSError:
        return entries

    for name in children:
        if is_hidden_name(name) and not show_hidden:
            continue
        child = target / name
        try:
            is_dir = child.is_dir()
            stats = child.stat()
        except OSError:
            continue
        if not is_dir and not child.is_file():
            continue  # sockets, devices, dangling symlinks
        entries.append(
            Entry(
                name=name,
                relative="/".join(part for part in (relative, name) if part),
                is_dir=is_dir,
                size=0 if is_dir else stats.st_size,
                modified=stats.st_mtime,
                icon=icon_for(name, is_dir),
            )
        )
    entries.sort(key=lambda entry: (not entry.is_dir, entry.name.casefold()))
    return entries


def reserve_path(directory, filename: str) -> Path:
    """Claim a non-colliding path atomically, so two uploads cannot collide."""
    directory = Path(directory)
    base, extension = os.path.splitext(filename)
    for counter in range(10000):
        candidate = filename if counter == 0 else f"{base} ({counter}){extension}"
        path = directory / candidate
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            continue
        os.close(handle)
        return path
    raise RuntimeError("no free file name could be found")


def unique_filename(directory, filename: str) -> str:
    """Name of the path reserve_path would claim, without creating it."""
    directory = Path(directory)
    base, extension = os.path.splitext(filename)
    candidate = filename
    counter = 1
    while os.path.exists(directory / candidate):
        candidate = f"{base} ({counter}){extension}"
        counter += 1
    return candidate


def free_space(directory) -> int:
    """Bytes available on the volume that holds directory."""
    try:
        return shutil.disk_usage(str(directory)).free
    except OSError:
        return 0


def temp_dir(root) -> Path:
    """Scratch folder inside the share, so a rename stays on one file system."""
    path = Path(root) / TEMP_DIR_NAME
    path.mkdir(exist_ok=True)
    return path


def remove_entry(root, relative: str) -> None:
    """Delete a file or a whole folder, never the share root itself."""
    target = resolve_within(root, relative)
    if target == Path(root).resolve():
        raise UnsafePath(relative)
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(target)
    else:
        target.unlink()


def rename_entry(root, relative: str, new_name: str) -> Path:
    """Rename one entry inside the same folder."""
    source = resolve_within(root, relative)
    if source == Path(root).resolve():
        raise UnsafePath(relative)
    cleaned = sanitize_filename(new_name)
    if not cleaned:
        raise UnsafePath(new_name)
    destination = source.parent / cleaned
    if destination.exists() and destination != source:
        raise FileExistsError(cleaned)
    os.replace(source, destination)
    return destination


def build_zip(root, relative: str = "", show_hidden: bool = False) -> Path:
    """Write a zip of one folder to a temporary file and return its path."""
    target = resolve_within(root, relative)
    if not target.is_dir():
        raise UnsafePath(relative)

    archive_name = (Path(relative).name or Path(root).name or "share") + ".zip"
    with tempfile.NamedTemporaryFile(
        prefix="localshare-", suffix=".zip", delete=False, dir=str(temp_dir(root))
    ) as handle:
        archive_path = Path(handle.name)
    try:
        with zipfile.ZipFile(
            archive_path, "w", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            for folder, subfolders, files in os.walk(target):
                if not show_hidden:
                    subfolders[:] = [
                        name for name in subfolders if not is_hidden_name(name)
                    ]
                for name in files:
                    if is_hidden_name(name) and not show_hidden:
                        continue
                    full = Path(folder) / name
                    if not full.is_file():
                        continue
                    arcname = (
                        Path(archive_name).stem
                        + "/"
                        + str(full.relative_to(target).as_posix())
                    )
                    archive.write(full, arcname)
    except Exception:
        archive_path.unlink(missing_ok=True)
        raise
    return archive_path
