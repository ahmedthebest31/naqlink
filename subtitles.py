"""Sidecar subtitle handling: find a track next to a video and speak WebVTT."""

from __future__ import annotations

import os
import re
from pathlib import Path

SUBTITLE_EXTENSIONS = (".vtt", ".srt")
TIMESTAMP = re.compile(
    r"^(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[,.](?P<ms>\d{1,3})\s*-->\s*"
    r"(?P<h2>\d{1,2}):(?P<m2>\d{2}):(?P<s2>\d{2})[,.](?P<ms2>\d{1,3})"
)


def find_sidecar(video_path) -> Path | None:
    """Return the subtitle file that sits next to a video, if there is one."""
    video = Path(video_path)
    for extension in SUBTITLE_EXTENSIONS:
        candidate = video.with_suffix(extension)
        if candidate.is_file():
            return candidate
    return None


def srt_to_vtt(text: str) -> str:
    """Convert SubRip to WebVTT, the only subtitle format browsers accept."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    output = ["WEBVTT", ""]
    for line in lines:
        if line.strip().isdigit() and not TIMESTAMP.match(line):
            continue  # cue numbers mean nothing in WebVTT
        match = TIMESTAMP.match(line)
        if match:
            start = f"{int(match.group('h')):02d}:{match.group('m')}:{match.group('s')}.{match.group('ms').ljust(3, '0')}"
            end = f"{int(match.group('h2')):02d}:{match.group('m2')}:{match.group('s2')}.{match.group('ms2').ljust(3, '0')}"
            output.append(f"{start} --> {end}")
        else:
            output.append(line)
    return "\n".join(output).rstrip() + "\n"


def load_track(path) -> str:
    """Read a subtitle file and return it as WebVTT text."""
    path = Path(path)
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".vtt":
        return raw if raw.lstrip().startswith("WEBVTT") else "WEBVTT\n\n" + raw
    return srt_to_vtt(raw)


def subtitle_name(path) -> str:
    return os.path.splitext(os.path.basename(str(path)))[0]
