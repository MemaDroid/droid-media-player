from __future__ import annotations

from pathlib import Path

VIDEO_EXTS = {
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
    ".mpg", ".mpeg", ".ts", ".m2ts", ".mts", ".3gp", ".ogv", ".vob",
}
AUDIO_EXTS = {
    ".mp3", ".flac", ".wav", ".ogg", ".oga", ".m4a", ".aac", ".wma",
    ".opus", ".aiff", ".aif", ".ape", ".ac3", ".dts", ".amr",
}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS


def is_media_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in MEDIA_EXTS


def scan_folder(folder: Path) -> list[Path]:
    return sorted(
        (p for p in folder.rglob("*") if is_media_file(p)),
        key=lambda p: str(p).lower(),
    )


def format_time(ms: int) -> str:
    if ms is None or ms < 0:
        ms = 0
    total = int(ms // 1000)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def is_url(text: str) -> bool:
    return text.startswith(("http://", "https://", "rtsp://", "rtmp://", "mms://", "udp://"))
