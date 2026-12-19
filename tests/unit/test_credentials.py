import errno
import os
import stat

import pytest
from dotenv import dotenv_values

import healthcheck.credentials as credentials
from healthcheck.credentials import configure_password, get_password, validate_env_name
from healthcheck.exceptions import CredentialsError

NAME = "HC_TEST_PASSWORD_VAR"
SECRET = "Zx9-not-a-real-password"


def feed(*answers):
    iterator = iter(answers)
    return lambda _prompt: next(iterator)


def private_env_file(tmp_path, text=None, mode=0o600):
    path = tmp_path / ".env"
    path.write_text(text if text is not None else f"{NAME}='{SECRET}'\n", encoding="utf-8")
    os.chmod(path, mode)
    return path


def test_environment_has_priority_and_skips_the_file(tmp_path, monkeypatch):
    path = private_env_file(tmp_path, f"{NAME}='from-file'\n", mode=0o644)
    monkeypatch.setenv(NAME, "from-env")
    assert get_password(NAME, path) == "from-env"


def test_falls_back_to_private_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    assert get_password(NAME, private_env_file(tmp_path)) == SECRET


@pytest.mark.parametrize("mode", [0o644, 0o640, 0o604, 0o660, 0o666, 0o777])
def test_open_permissions_are_refused_and_not_read(tmp_path, monkeypatch, mode):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path, mode=mode)
    with pytest.raises(CredentialsError, match="accessible to other users") as info:
        get_password(NAME, path)
    assert SECRET not in str(info.value)


def test_symbolic_link_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    real = private_env_file(tmp_path)
    link = tmp_path / "link.env"
    link.symlink_to(real)
    with pytest.raises(CredentialsError, match="symbolic link"):
        get_password(NAME, link)


def test_dangling_symbolic_link_is_refused_as_a_link(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    link = tmp_path / "dangling.env"
    link.symlink_to(tmp_path / "nowhere")
    with pytest.raises(CredentialsError, match="symbolic link"):
        get_password(NAME, link)


def test_directory_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    with pytest.raises(CredentialsError, match="not a regular file"):
        get_password(NAME, tmp_path)


def test_file_of_another_user_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path)
    other_uid = os.getuid() + 1
    monkeypatch.setattr(credentials.os, "getuid", lambda: other_uid)
    with pytest.raises(CredentialsError, match="another user"):
        get_password(NAME, path)


def test_missing_file_and_missing_variable_have_a_safe_message(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    with pytest.raises(CredentialsError, match="No password found"):
        get_password(NAME, tmp_path / ".env")
    path = private_env_file(tmp_path, "OTHER='x'\n")
    with pytest.raises(CredentialsError, match="No password found"):
        get_password(NAME, path)


def test_unreadable_content_gives_a_credentials_error(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = tmp_path / ".env"
    path.write_bytes(b"\xff\xfe\x00\x01")
    os.chmod(path, 0o600)
    with pytest.raises(CredentialsError):
        get_password(NAME, path)


@pytest.mark.parametrize("name", ["", "1A", "A B", "A;B", "A=B", "A-B", "a" * 65, None, 5, "A\nB"])
def test_invalid_variable_names_are_refused(tmp_path, name):
    with pytest.raises(CredentialsError, match="Invalid environment variable name"):
        validate_env_name(name)
    with pytest.raises(CredentialsError):
        get_password(name, tmp_path / ".env")
    with pytest.raises(CredentialsError):
        configure_password(name, tmp_path / ".env", prompt=feed("a", "a"))
    assert not (tmp_path / ".env").exists()


def test_valid_variable_names_are_accepted():
    for name in ("A", "_a", "HC_MONITOR_PASSWORD", "a1_B2", "A" * 64):
        assert validate_env_name(name) == name


def test_configure_writes_private_file_and_round_trips(tmp_path):
    secret = "A'b\\c\"d#e f$g"
    path = configure_password(NAME, tmp_path / ".env", prompt=feed(secret, secret))
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert dotenv_values(path)[NAME] == secret
    assert list(tmp_path.glob(".env-*.tmp")) == []


def test_configure_refuses_overwrite_and_symlink(tmp_path):
    path = tmp_path / ".env"
    path.write_text("KEEP=1\n", encoding="utf-8")
    with pytest.raises(CredentialsError, match="never overwritten"):
        configure_password(NAME, path, prompt=feed("a", "a"))
    assert path.read_text(encoding="utf-8") == "KEEP=1\n"
    link = tmp_path / "link.env"
    link.symlink_to(tmp_path / "nowhere")
    with pytest.raises(CredentialsError, match="never overwritten"):
        configure_password(NAME, link, prompt=feed("a", "a"))


@pytest.mark.parametrize("answers,text", [
    (("a", "b"), "differ"),
    (("", ""), "empty"),
    (("a\nb", "a\nb"), "line break"),
    (("a\rb", "a\rb"), "line break"),
    (("a\x00b", "a\x00b"), "line break"),
])
def test_configure_refuses_bad_entries_and_writes_nothing(tmp_path, answers, text):
    path = tmp_path / "x.env"
    with pytest.raises(CredentialsError, match=text):
        configure_password(NAME, path, prompt=feed(*answers))
    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_configure_stops_cleanly_without_input(tmp_path):
    def no_input(_prompt):
        raise EOFError

    with pytest.raises(CredentialsError, match="nothing was written"):
        configure_password(NAME, tmp_path / ".env", prompt=no_input)
    assert list(tmp_path.iterdir()) == []


def test_write_error_in_a_missing_directory_is_reported_without_secret(tmp_path):
    with pytest.raises(CredentialsError, match="Could not write") as info:
        configure_password(NAME, tmp_path / "absent" / ".env", prompt=feed(SECRET, SECRET))
    assert SECRET not in str(info.value)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("failing", ["fsync", "link"])
def test_failed_write_leaves_no_final_and_no_temporary_file(tmp_path, monkeypatch, failing):
    def boom(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(credentials.os, failing, boom)
    with pytest.raises(CredentialsError, match="Could not write") as info:
        configure_password(NAME, tmp_path / ".env", prompt=feed(SECRET, SECRET))
    assert SECRET not in str(info.value)
    assert list(tmp_path.iterdir()) == []


def test_error_text_of_the_os_error_is_not_copied(tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise OSError(5, f"leak {SECRET}")

    monkeypatch.setattr(credentials.os, "link", boom)
    with pytest.raises(CredentialsError, match="EIO") as info:
        configure_password(NAME, tmp_path / ".env", prompt=feed(SECRET, SECRET))
    assert SECRET not in str(info.value)


# ---- the file is checked and read through the same open descriptor (no check/read gap)


def spy_on_open(monkeypatch, after_open=None):
    """Record the flags and descriptors of os.open; run after_open(fd) once it returned."""
    real_open = os.open
    seen = {"flags": [], "fds": []}

    def spy(path, flags, *args, **kwargs):
        descriptor = real_open(path, flags, *args, **kwargs)
        seen["flags"].append(flags)
        seen["fds"].append(descriptor)
        if after_open is not None:
            after_open(descriptor)
        return descriptor

    monkeypatch.setattr(credentials.os, "open", spy)
    return seen


def test_the_file_is_opened_read_only_without_following_links(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    seen = spy_on_open(monkeypatch)
    assert get_password(NAME, private_env_file(tmp_path)) == SECRET
    assert len(seen["flags"]) == 1
    flags = seen["flags"][0]
    assert flags & os.O_ACCMODE == os.O_RDONLY
    assert flags & os.O_NOFOLLOW
    assert flags & os.O_NONBLOCK


def test_the_content_comes_from_the_opened_file_not_from_the_name(tmp_path, monkeypatch):
    # The file is swapped for another one (open to everybody, other content) right after
    # it was opened. The opened file is the one that was checked, so it is the one read.
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path)

    def swap(_descriptor):
        path.unlink()
        path.write_text(f"{NAME}='attacker-value'\n", encoding="utf-8")
        os.chmod(path, 0o666)

    spy_on_open(monkeypatch, after_open=swap)
    assert get_password(NAME, path) == SECRET


def test_a_file_swapped_for_a_link_after_the_open_is_not_followed(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path)
    target = tmp_path / "other.env"
    target.write_text(f"{NAME}='attacker-value'\n", encoding="utf-8")

    def swap(_descriptor):
        path.unlink()
        path.symlink_to(target)

    spy_on_open(monkeypatch, after_open=swap)
    assert get_password(NAME, path) == SECRET


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs named pipes")
def test_a_named_pipe_is_refused_without_waiting_for_a_writer(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    pipe = tmp_path / "pipe.env"
    os.mkfifo(pipe)
    with pytest.raises(CredentialsError, match="not a regular file"):
        get_password(NAME, pipe)


def test_the_descriptor_is_closed_when_the_file_is_refused(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path, mode=0o644)
    closed = []
    real_close = os.close

    def spy_close(descriptor):
        closed.append(descriptor)
        real_close(descriptor)

    seen = spy_on_open(monkeypatch)
    monkeypatch.setattr(credentials.os, "close", spy_close)
    with pytest.raises(CredentialsError, match="accessible to other users"):
        get_password(NAME, path)
    assert closed == seen["fds"]


def test_an_open_error_is_reported_by_name_without_its_text(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)

    def boom(*args, **kwargs):
        raise OSError(errno.EACCES, f"leak {SECRET}")

    monkeypatch.setattr(credentials.os, "open", boom)
    with pytest.raises(CredentialsError, match="cannot be opened .EACCES.") as info:
        get_password(NAME, tmp_path / ".env")
    assert SECRET not in str(info.value)


def test_an_inspection_error_closes_the_descriptor_and_hides_its_text(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path)
    closed = []
    real_close = os.close

    def spy_close(descriptor):
        closed.append(descriptor)
        real_close(descriptor)

    def boom(_descriptor):
        raise OSError(errno.EIO, f"leak {SECRET}")

    seen = spy_on_open(monkeypatch)
    monkeypatch.setattr(credentials.os, "close", spy_close)
    monkeypatch.setattr(credentials, "_problem", boom)  # stands for a failing fstat
    with pytest.raises(CredentialsError, match="cannot be inspected") as info:
        get_password(NAME, path)
    assert SECRET not in str(info.value)
    assert closed == seen["fds"]


def test_the_error_message_never_holds_the_password(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    path = private_env_file(tmp_path, mode=0o666)
    with pytest.raises(CredentialsError) as info:
        get_password(NAME, path)
    assert SECRET not in str(info.value)


def test_a_password_that_looks_like_a_variable_is_not_expanded(tmp_path, monkeypatch):
    monkeypatch.delenv(NAME, raising=False)
    value = "pre${HOME}post"
    path = configure_password(NAME, tmp_path / ".env", prompt=feed(value, value))
    assert get_password(NAME, path) == value
