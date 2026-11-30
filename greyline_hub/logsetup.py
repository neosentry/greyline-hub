"""Server log files.

macOS writes ~/Library/Logs/GreylineHub.log through a rotating handler.
Windows writes %LOCALAPPDATA%\\GreylineHub\\Logs\\GreylineHub.log the same way
(about 1 MB, three backups). Linux stays on stderr, which systemd user units
send to journald, unless logging.file names a path. The LaunchAgent's
stdout/stderr file is only for crashes; it is trimmed on startup because
launchd appends without a limit.
"""

from __future__ import annotations

import logging
import os
import stat
from logging.handlers import RotatingFileHandler
from pathlib import Path

from greyline_hub.paths import default_log_file

DEFAULT_MAX_BYTES = 1_048_576
DEFAULT_BACKUPS = 3
STDERR_LIMIT = 1_048_576


def resolved_log_path(cfg: dict) -> Path | None:
    spec = cfg.get("logging") or {}
    raw = spec.get("file", "")
    if raw is False or (isinstance(raw, str) and raw.strip().lower() in {"none", "-"}):
        return None
    text = str(raw or "").strip()
    if text:
        return Path(text).expanduser()
    return default_log_file()


def trim_stdio_logs(limit: int = STDERR_LIMIT) -> None:
    """Keep the last ``limit`` bytes of a regular stdout/stderr file.

    launchd already has the descriptor open, so the trim uses that descriptor
    and moves both standard streams to the new end when they share the file.
    """
    infos = []
    for fd in (1, 2):
        try:
            st = os.fstat(fd)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode):
            infos.append((fd, st))
    seen = set()
    for fd, st in infos:
        key = (st.st_dev, st.st_ino)
        if key in seen or st.st_size <= limit:
            seen.add(key)
            continue
        seen.add(key)
        _rewrite_descriptor(fd, st.st_size, limit)
        end = os.lseek(fd, 0, os.SEEK_END)
        for other, other_st in infos:
            if other != fd and (other_st.st_dev, other_st.st_ino) == key:
                os.lseek(other, end, os.SEEK_SET)


def _rewrite_descriptor(fd: int, size: int, limit: int) -> None:
    probe = os.dup(fd)
    try:
        os.lseek(probe, max(0, size - limit), os.SEEK_SET)
        tail = b""
        while len(tail) < limit:
            chunk = os.read(probe, limit - len(tail))
            if not chunk:
                break
            tail += chunk
    finally:
        os.close(probe)
    os.ftruncate(fd, 0)
    os.lseek(fd, 0, os.SEEK_SET)
    view = tail
    while view:
        wrote = os.write(fd, view)
        if wrote <= 0:
            break
        view = view[wrote:]


def configure_logging(cfg: dict) -> Path | None:
    """Add a rotating file handler when this platform should keep a log file."""
    path = resolved_log_path(cfg)
    trim_stdio_logs()
    if path is None:
        return None
    spec = cfg.get("logging") or {}
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        path,
        maxBytes=int(spec.get("max_bytes", DEFAULT_MAX_BYTES)),
        backupCount=int(spec.get("backups", DEFAULT_BACKUPS)),
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
    root = logging.getLogger()
    root.addHandler(handler)
    for existing in root.handlers:
        if existing is handler:
            continue
        if isinstance(existing, logging.StreamHandler) and not isinstance(existing, logging.FileHandler):
            existing.setLevel(logging.ERROR)
    return path
