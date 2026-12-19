from pathlib import Path

import pytest

from healthcheck.config import load_config, parse_config
from healthcheck.exceptions import ConfigError

TARGET = {
    "name": "t1", "host": "localhost", "port": 1522,
    "service_name": "freepdb1", "user": "HC_MONITOR", "password_env": "HC_MONITOR_PASSWORD",
}


def make(**changes):
    data = {"targets": [dict(TARGET)]}
    data.update(changes)
    return data


def make_target(**changes):
    data = make()
    data["targets"][0].update(changes)
    return data


def test_repository_config_file_is_valid():
    root = Path(__file__).resolve().parents[2]
    config = load_config(root / "config" / "healthcheck.toml")
    assert config.get_target().user == "HC_MONITOR"
    assert config.indicators["IND-04"].warning == 1
    assert config.indicators["IND-04"].critical == 5


def test_defaults_are_applied():
    config = parse_config(make())
    assert config.general.log_level == "INFO"
    assert config.general.connect_timeout_seconds == 10
    assert config.general.query_timeout_seconds == 30


@pytest.mark.parametrize("key", ["password", "passwd", "pwd", "secret", "token", "db_password"])
def test_literal_secret_keys_are_refused(key):
    with pytest.raises(ConfigError, match="never written"):
        parse_config(make_target(**{key: "x"}))


def test_missing_target_key():
    data = make()
    del data["targets"][0]["host"]
    with pytest.raises(ConfigError, match="missing key 'host'"):
        parse_config(data)


@pytest.mark.parametrize("port", [0, 70000, "1522", True, 1522.0, None])
def test_bad_port(port):
    with pytest.raises(ConfigError, match="'port'"):
        parse_config(make_target(port=port))


@pytest.mark.parametrize("field", ["name", "host", "service_name", "user", "password_env"])
@pytest.mark.parametrize("value", ["", "   ", 5, None, True, ["a"]])
def test_target_strings_must_be_non_empty_strings(field, value):
    with pytest.raises(ConfigError):
        parse_config(make_target(**{field: value}))


@pytest.mark.parametrize("name", ["1ABC", "A B", "A;B", "A=B", "a" * 65, "pa$$word"])
def test_password_env_must_be_a_variable_name(name):
    with pytest.raises(ConfigError, match="environment variable name") as info:
        parse_config(make_target(password_env=name))
    assert name not in str(info.value)


def test_unknown_target_key_is_refused():
    with pytest.raises(ConfigError, match="unknown key"):
        parse_config(make_target(hots="typo"))


def test_no_target():
    with pytest.raises(ConfigError, match="At least one"):
        parse_config({})


def test_duplicate_target_names():
    data = make()
    data["targets"].append(dict(TARGET))
    with pytest.raises(ConfigError, match="unique"):
        parse_config(data)


@pytest.mark.parametrize("data", [
    [], "text", 5, None,
    {"targets": "x"}, {"targets": {}}, {"targets": []}, {"targets": ["x"]}, {"targets": [5]},
    {"targets": [dict(TARGET)], "general": []}, {"targets": [dict(TARGET)], "general": "x"},
    {"targets": [dict(TARGET)], "indicators": []}, {"targets": [dict(TARGET)], "indicators": "x"},
    {"targets": [dict(TARGET)], "indicators": {"IND-04": 5}},
    {"targets": [dict(TARGET)], "indicators": {"IND-04": "x"}},
    {"targets": [dict(TARGET)], "indicators": {"IND-04": []}},
])
def test_wrong_structure_gives_config_error_not_attribute_error(data):
    with pytest.raises(ConfigError):
        parse_config(data)


def test_unknown_top_level_and_section_keys_are_refused():
    with pytest.raises(ConfigError, match="unknown key"):
        parse_config(make(extra={}))
    with pytest.raises(ConfigError, match="unknown key"):
        parse_config(make(general={"report_dirr": "x"}))
    with pytest.raises(ConfigError, match="unknown key"):
        parse_config(make(indicators={"IND-04": {"warnning": 1}}))


def test_warning_must_be_below_critical():
    with pytest.raises(ConfigError, match="lower than"):
        parse_config(make(indicators={"IND-04": {"warning": 5, "critical": 5}}))


@pytest.mark.parametrize("value", [-1, True, False, "5", None, [1], float("nan"), float("inf")])
def test_bad_threshold_values_are_refused(value):
    with pytest.raises(ConfigError, match="0 or more"):
        parse_config(make(indicators={"IND-04": {"warning": value}}))


@pytest.mark.parametrize("value", [1, 0, "yes", None])
def test_enabled_must_be_a_real_boolean(value):
    with pytest.raises(ConfigError, match="true or false"):
        parse_config(make(indicators={"IND-04": {"enabled": value}}))


def test_unknown_indicator_refused():
    with pytest.raises(ConfigError, match="Unknown indicator"):
        parse_config(make(indicators={"IND-99": {}}))


@pytest.mark.parametrize("level", ["LOUD", 5, None, True, ["INFO"]])
def test_bad_log_level(level):
    with pytest.raises(ConfigError, match="log_level"):
        parse_config(make(general={"log_level": level}))


@pytest.mark.parametrize("key", ["connect_timeout_seconds", "query_timeout_seconds"])
@pytest.mark.parametrize("value", [0, 601, -1, True, False, 1.5, "10", None])
def test_bad_timeouts_are_refused(key, value):
    with pytest.raises(ConfigError, match=key):
        parse_config(make(general={key: value}))


@pytest.mark.parametrize("value", ["", 5, None, True])
def test_report_dir_must_be_a_non_empty_string(value):
    with pytest.raises(ConfigError, match="report_dir"):
        parse_config(make(general={"report_dir": value}))


def test_missing_and_invalid_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "absent.toml")
    bad = tmp_path / "bad.toml"
    bad.write_text("[targets\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config(bad)
    binary = tmp_path / "binary.toml"
    binary.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ConfigError):
        load_config(binary)


def test_toml_nan_threshold_is_refused(tmp_path):
    path = tmp_path / "nan.toml"
    path.write_text(
        '[[targets]]\nname="a"\nhost="h"\nport=1\nservice_name="s"\nuser="u"\n'
        'password_env="P"\n[indicators."IND-04"]\nwarning = nan\n',
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="0 or more"):
        load_config(path)


def test_get_target_by_name():
    data = make()
    data["targets"].append(dict(TARGET, name="t2"))
    config = parse_config(data)
    assert config.get_target("t2").name == "t2"
    with pytest.raises(ConfigError, match="Unknown target"):
        config.get_target("zzz")
    with pytest.raises(ConfigError, match="Several targets"):
        config.get_target()


def test_expiry_days_defaults_to_7_for_every_indicator():
    config = parse_config(make(indicators={"IND-04": {}, "IND-05": {}}))
    assert config.indicators["IND-04"].expiry_days == 7
    assert config.indicators["IND-05"].expiry_days == 7


def test_expiry_days_is_accepted_for_ind05():
    config = parse_config(make(indicators={"IND-05": {"expiry_days": 30}}))
    assert config.indicators["IND-05"].expiry_days == 30


@pytest.mark.parametrize("value", [1, 365])
def test_expiry_days_boundaries_are_accepted(value):
    config = parse_config(make(indicators={"IND-05": {"expiry_days": value}}))
    assert config.indicators["IND-05"].expiry_days == value


@pytest.mark.parametrize("indicator", ["IND-01", "IND-02", "IND-03", "IND-04", "IND-06", "IND-07", "IND-08"])
def test_expiry_days_is_refused_for_the_other_indicators(indicator):
    with pytest.raises(ConfigError, match="unknown key"):
        parse_config(make(indicators={indicator: {"expiry_days": 30}}))


@pytest.mark.parametrize("value", [0, 366, -1, True, False, 1.5, "7", None])
def test_expiry_days_out_of_range_or_wrong_type_is_refused(value):
    with pytest.raises(ConfigError, match="expiry_days"):
        parse_config(make(indicators={"IND-05": {"expiry_days": value}}))


def test_repository_config_sets_expiry_days_for_ind05():
    root = Path(__file__).resolve().parents[2]
    config = load_config(root / "config" / "healthcheck.toml")
    assert config.indicators["IND-05"].expiry_days == 7
