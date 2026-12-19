"""Load and validate the TOML configuration.

The file holds no secret. A target names the environment variable that holds its
password (password_env); a literal password key is refused on purpose. Every type
is checked, so a wrong file gives a ConfigError and never an AttributeError.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .credentials import validate_env_name
from .exceptions import ConfigError, CredentialsError

KNOWN_INDICATORS = tuple(f"IND-{n:02d}" for n in range(1, 11))
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
SECRET_WORDS = ("password", "passwd", "pwd", "secret", "token")


@dataclass(frozen=True)
class Target:
    name: str
    host: str
    port: int
    service_name: str
    user: str
    password_env: str


@dataclass(frozen=True)
class IndicatorConfig:
    indicator_id: str
    enabled: bool
    warning: float | None
    critical: float | None
    expiry_days: int = 7


@dataclass(frozen=True)
class GeneralConfig:
    report_dir: Path
    log_level: str
    connect_timeout_seconds: int
    query_timeout_seconds: int


@dataclass(frozen=True)
class AppConfig:
    general: GeneralConfig
    targets: tuple[Target, ...]
    indicators: dict[str, IndicatorConfig]

    def get_target(self, name: str | None = None) -> Target:
        """Return the named target, or the only one when no name is given."""
        if name is None:
            if len(self.targets) == 1:
                return self.targets[0]
            raise ConfigError("Several targets are configured: choose one by name.")
        for target in self.targets:
            if target.name == name:
                return target
        raise ConfigError(f"Unknown target: {name}")


def _table(value, where: str) -> dict:
    if not isinstance(value, dict):
        raise ConfigError(f"{where} must be a table.")
    return value


def _only_keys(table: dict, allowed: set, where: str) -> None:
    for key in table:
        if isinstance(key, str) and any(word in key.lower() for word in SECRET_WORDS) \
                and key != "password_env":
            raise ConfigError(
                f"{where}: '{key}' is refused. Passwords are never written in the "
                "configuration file; name an environment variable in 'password_env'."
            )
    unknown = sorted(str(key) for key in table if key not in allowed)
    if unknown:
        raise ConfigError(f"{where}: unknown key(s): {', '.join(unknown)}.")


def _string(table: dict, key: str, where: str, default: str | None = None) -> str:
    if key not in table:
        if default is None:
            raise ConfigError(f"{where}: missing key '{key}'.")
        return default
    value = table[key]
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}: '{key}' must be a non-empty string.")
    return value


def _integer(table: dict, key: str, where: str, low: int, high: int, default: int | None = None) -> int:
    if key not in table:
        if default is None:
            raise ConfigError(f"{where}: missing key '{key}'.")
        return default
    value = table[key]
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ConfigError(f"{where}: '{key}' must be an integer from {low} to {high}.")
    return value


def _threshold(table: dict, key: str, where: str):
    if key not in table:
        return None
    value = table[key]
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ConfigError(f"{where}: '{key}' must be a number that is 0 or more.")
    return float(value)


def _parse_target(raw, index: int) -> Target:
    where = f"targets[{index}]"
    raw = _table(raw, where)
    fields = {"name", "host", "port", "service_name", "user", "password_env"}
    _only_keys(raw, fields, where)
    password_env = _string(raw, "password_env", where)
    try:
        validate_env_name(password_env)
    except CredentialsError:
        raise ConfigError(
            f"{where}: 'password_env' must be an environment variable name."
        ) from None
    return Target(
        name=_string(raw, "name", where),
        host=_string(raw, "host", where),
        port=_integer(raw, "port", where, 1, 65535),
        service_name=_string(raw, "service_name", where),
        user=_string(raw, "user", where),
        password_env=password_env,
    )


def _parse_indicator(indicator_id, raw) -> IndicatorConfig:
    where = f"indicators.{indicator_id}"
    if indicator_id not in KNOWN_INDICATORS:
        raise ConfigError(f"Unknown indicator: {indicator_id}")
    raw = _table(raw, where)
    allowed = {"enabled", "warning", "critical"}
    if indicator_id == "IND-05":
        allowed = allowed | {"expiry_days"}
    _only_keys(raw, allowed, where)
    enabled = raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ConfigError(f"{where}: 'enabled' must be true or false.")
    warning = _threshold(raw, "warning", where)
    critical = _threshold(raw, "critical", where)
    if warning is not None and critical is not None and warning >= critical:
        raise ConfigError(f"{where}: 'warning' must be lower than 'critical'.")
    expiry_days = _integer(raw, "expiry_days", where, 1, 365, 7)
    return IndicatorConfig(indicator_id, enabled, warning, critical, expiry_days)


def _parse_general(raw) -> GeneralConfig:
    raw = _table(raw, "general")
    _only_keys(
        raw,
        {"report_dir", "log_level", "connect_timeout_seconds", "query_timeout_seconds"},
        "general",
    )
    level = raw.get("log_level", "INFO")
    if not isinstance(level, str) or level.upper() not in VALID_LOG_LEVELS:
        raise ConfigError(f"general: 'log_level' must be one of {VALID_LOG_LEVELS}.")
    return GeneralConfig(
        report_dir=Path(_string(raw, "report_dir", "general", default="reports")),
        log_level=level.upper(),
        connect_timeout_seconds=_integer(raw, "connect_timeout_seconds", "general", 1, 600, 10),
        query_timeout_seconds=_integer(raw, "query_timeout_seconds", "general", 1, 600, 30),
    )


def parse_config(data) -> AppConfig:
    data = _table(data, "The configuration")
    _only_keys(data, {"general", "targets", "indicators"}, "configuration")
    general = _parse_general(data.get("general", {}))

    raw_targets = data.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        raise ConfigError("At least one [[targets]] entry is required.")
    targets = tuple(_parse_target(raw, index) for index, raw in enumerate(raw_targets))
    names = [target.name for target in targets]
    if len(set(names)) != len(names):
        raise ConfigError("Target names must be unique.")

    raw_indicators = _table(data.get("indicators", {}), "indicators")
    indicators = {
        indicator_id: _parse_indicator(indicator_id, raw)
        for indicator_id, raw in raw_indicators.items()
    }
    return AppConfig(general=general, targets=targets, indicators=indicators)


def load_config(path: str | Path) -> AppConfig:
    path = Path(path)
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except FileNotFoundError:
        raise ConfigError(f"Configuration file not found: {path}") from None
    except tomllib.TOMLDecodeError:
        raise ConfigError("Configuration file is not valid TOML.") from None
    except (OSError, UnicodeDecodeError):
        raise ConfigError(f"Configuration file cannot be read: {path}") from None
    return parse_config(data)
