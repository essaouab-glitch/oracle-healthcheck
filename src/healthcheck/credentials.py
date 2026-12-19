"""Find and store the monitoring password without ever writing it in code or config.

Lookup order (decision N10): 1. the process environment, 2. a private .env file.
The password is never logged and never put in an exception message.

Reading the .env file: the file is opened first, without following a symbolic link, and
its type, owner and permissions are checked on the OPEN file (fstat), then the content
is read from that same open file. Nothing is checked by name and then reopened by name,
so the file cannot be swapped between the check and the read. Limit: only the last part
of the path is protected against links; a link in a parent directory is still followed.
"""

from __future__ import annotations

import errno
import getpass
import os
import re
import stat
import tempfile
from pathlib import Path

from dotenv import dotenv_values

from .exceptions import CredentialsError

DEFAULT_ENV_FILE = Path(".env")
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
_POSIX = os.name == "posix"

# Read only; never follow a link on the last path part; never wait on a pipe (NONBLOCK).
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_NONBLOCK", 0)
)


def validate_env_name(name) -> str:
    """Accept only a plain variable name. The name is not echoed in the error."""
    if not isinstance(name, str) or _ENV_NAME.fullmatch(name) is None:
        raise CredentialsError(
            "Invalid environment variable name: use letters, digits and underscores "
            "(64 at most), and do not start with a digit."
        )
    return name


def _problem(info: os.stat_result) -> str | None:
    """Return why an open file must not be read, or None when it is safe to read."""
    if not stat.S_ISREG(info.st_mode):
        return "is not a regular file"
    if _POSIX:
        if info.st_uid != os.getuid():
            return "belongs to another user"
        if info.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            return "is accessible to other users (run chmod 600)"
    return None


def _open_env_file(path: Path):
    """Open the file, check the OPEN file, and return a text stream positioned at its start.

    Raises FileNotFoundError when the file does not exist, CredentialsError otherwise.
    """
    try:
        descriptor = os.open(path, _OPEN_FLAGS)
    except FileNotFoundError:
        raise
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", -1)):
            raise CredentialsError(
                f"The credentials file {path} is a symbolic link: it is not read."
            ) from None
        reason = errno.errorcode.get(exc.errno, "unknown error")
        raise CredentialsError(f"The credentials file {path} cannot be opened ({reason}).") from None
    try:
        problem = _problem(os.fstat(descriptor))
        if problem:
            raise CredentialsError(f"The credentials file {path} {problem}: it is not read.")
        return os.fdopen(descriptor, "r", encoding="utf-8")
    except CredentialsError:
        os.close(descriptor)
        raise
    except Exception:
        os.close(descriptor)
        raise CredentialsError(f"The credentials file {path} cannot be inspected.") from None


def get_password(env_name: str, env_file: Path | str = DEFAULT_ENV_FILE) -> str:
    """Return the password stored under env_name, or raise CredentialsError."""
    validate_env_name(env_name)
    value = os.environ.get(env_name)
    if value:
        return value
    not_found = CredentialsError(
        f"No password found for variable {env_name}. "
        "Set it in the environment or run 'healthcheck configure'."
    )
    path = Path(env_file)
    try:
        stream = _open_env_file(path)
    except FileNotFoundError:
        raise not_found from None
    try:
        with stream:
            value = dotenv_values(stream=stream, interpolate=False).get(env_name)
    except (OSError, UnicodeDecodeError):
        raise CredentialsError(f"The credentials file {path} cannot be read.") from None
    if not value:
        raise not_found
    return value


def _quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _write_private_file(path: Path, content: str) -> None:
    """Write content to a new file with mode 600, completely or not at all.

    The text goes to a temporary private file first. A hard link then gives it its
    final name: the link fails if the name already exists, so nothing is overwritten,
    and the final file can never be half written.
    """
    temp_name = None
    try:
        descriptor, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".env-", suffix=".tmp")
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            if _POSIX:
                os.fchmod(handle.fileno(), 0o600)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temp_name, path)
    except FileExistsError:
        raise CredentialsError(f"{path} already exists: it is never overwritten.") from None
    except OSError as exc:
        reason = errno.errorcode.get(exc.errno, "unknown error")
        raise CredentialsError(f"Could not write {path} ({reason}).") from None
    finally:
        if temp_name is not None:
            try:
                os.unlink(temp_name)
            except OSError:
                pass


def configure_password(
    env_name: str,
    env_file: Path | str = DEFAULT_ENV_FILE,
    prompt=getpass.getpass,
) -> Path:
    """Ask for the password twice at a hidden prompt and store it in a new 0600 file.

    An existing file is never overwritten or modified.
    """
    validate_env_name(env_name)
    path = Path(env_file)
    if path.exists() or path.is_symlink():
        raise CredentialsError(f"{path} already exists: it is never overwritten.")
    try:
        first = prompt(f"Password for {env_name}: ")
        second = prompt("Type it again: ")
    except EOFError:
        raise CredentialsError("No input received: nothing was written.") from None
    if first != second:
        raise CredentialsError("The two entries differ: nothing was written.")
    if not first:
        raise CredentialsError("An empty password is refused: nothing was written.")
    if any(character in first for character in "\n\r\x00"):
        raise CredentialsError("A password with a line break or a null character is refused.")
    _write_private_file(path, f"{env_name}={_quote(first)}\n")
    return path
