"""Structured JSON logging with a strict policy.

Only fields named in ALLOWED_FIELDS are written. Any other field is dropped, whatever
its name. Messages are written by the developer and carry no secret. A message or a
value that looks like a credential is withheld whole: nothing about the secret is
kept, not even a placeholder for it. An exception is logged by its type name only.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_FIELDS = ("event", "target", "indicator", "status", "code", "duration_ms", "count", "path")
WITHHELD = "[withheld: unsafe content]"
_DROP = object()
_UNSAFE = re.compile(
    r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key)\b\s*[=:]"  # name=value
    r"|://[^/\s:@]+:[^/\s@]+@"                                          # user:secret@host in a URL
    r"|[\w$#]+/[^@\s]+@[\w.\-]+"                                        # user/secret@host
)


def is_safe_text(text: str) -> bool:
    return _UNSAFE.search(text) is None


def _clean(value):
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str) and is_safe_text(value):
        return value
    return _DROP


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        try:
            message = record.getMessage()
        except Exception:
            message = WITHHELD
        if not is_safe_text(message):
            message = WITHHELD
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": message,
        }
        for key in ALLOWED_FIELDS:
            if hasattr(record, key):
                value = _clean(getattr(record, key))
                if value is not _DROP:
                    payload[key] = value
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=False, allow_nan=False)


class PrivateFileHandler(logging.FileHandler):
    """File handler that creates the log file with mode 600 and refuses symbolic links."""

    def _open(self):
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(self.baseFilename, flags, 0o600)
        if os.name == "posix":
            os.fchmod(descriptor, 0o600)
        return os.fdopen(descriptor, self.mode, encoding=self.encoding, errors=self.errors)


def setup_logging(level: str = "INFO", log_file: Path | str | None = None) -> logging.Logger:
    logger = logging.getLogger("healthcheck")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(level.upper())
    logger.propagate = False
    formatter = JsonFormatter()
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    logger.addHandler(stream)
    if log_file is not None:
        path = Path(log_file)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        handler = PrivateFileHandler(path, encoding="utf-8")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger
