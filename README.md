# Oracle Health Check

A Python command-line tool that checks the health of an Oracle database through a
read-only monitoring account. It runs 8 indicators, compares each value with configurable
thresholds, writes a JSON and an HTML report, prints alerts and can repeat on a schedule.

Project 10 of the Master SIIA course "Oracle Database Administration" (individual work,
December 2026). Client: an IT services company.

## Indicators

| ID | Indicator | Unit | Warning | Critical |
| --- | --- | --- | --- | --- |
| IND-01 | Database availability (connection, instance status, PDB open mode) | state | by state | by state |
| IND-02 | Tablespace usage | % | 80 | 90 |
| IND-03 | Session and process utilization | % | 70 | 85 |
| IND-04 | Invalid objects | count | 1 | 5 |
| IND-05 | Locked or expiring accounts | risk score | 1 | 2 |
| IND-06 | Blocking sessions | seconds | 30 | 120 |
| IND-07 | Long-running queries | seconds | 60 | 300 |
| IND-08 | Connection latency | ms | 1000 | 3000 |

The thresholds are examples set in `config/healthcheck.toml`. They are not universal: measure
your own baseline and adjust them. A check that fails gives the status UNKNOWN and never
stops the others. If the database cannot be reached, IND-01 is CRITICAL and the report is
still written.

## Requirements

- Python 3.11 or newer (tested with 3.12).
- Oracle AI Database 26ai (the account scripts use 23ai/26ai features such as `READ ONLY` users),
  reached with python-oracledb in thin mode: no Oracle client is needed. Tested only on
  Oracle AI Database 26ai Free 23.26 in Docker, on WSL Ubuntu 24.04.
- A DBA who can run the scripts of `sql/setup/` once (see "Create the monitoring account").

## Installation

```bash
git clone git@github.com:essaouab-glitch/oracle-healthcheck.git
cd oracle-healthcheck
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

## Create the monitoring account

Run these scripts as a DBA, one at a time, connected inside the pluggable database
(`ALTER SESSION SET CONTAINER = <your_pdb>;`). The scripts that change the database check
where they run, ask you to type the PDB name, and delete nothing.

| Script | Role |
| --- | --- |
| `00_precheck.sql` | read-only checks of the environment |
| `01_create_monitor_profile.sql` | profile `HC_MONITOR_PROFILE` (password lifetime, limits) |
| `02_create_monitor_user.sql` | account `HC_MONITOR`, created `READ ONLY`, then its password is set with the SQL*Plus `PASSWORD` command (hidden prompt) |
| `03_grant_monitor.sql` | `CREATE SESSION` only |
| `04_verify_monitor_user.sql` | read-only PASS or FAIL check of the account |
| `05_create_monitor_role.sql` | role `HC_MONITOR_ROLE` with `READ` on 8 views, granted to `HC_MONITOR` |

Run them in this order and do not run 03 again after 05. The password is never written in a
script. The account holds no DBA role and no `SELECT ANY DICTIONARY`.

## Configure

1. Edit `config/healthcheck.toml`: the `[[targets]]` block (host, port, service name, user),
   the thresholds and the report folder. The file holds no password.
2. Store the password once, at a hidden prompt:

```bash
.venv/bin/python -m healthcheck configure
```

This creates a private `.env` file (mode 0600, never overwritten, ignored by Git).
Alternatively, export the variable named by `password_env` in the shell: the environment is
read first, then `.env`. `.env.example` shows the format.

## Use

```bash
.venv/bin/python -m healthcheck run                       # one run
.venv/bin/python -m healthcheck run --interval 300        # repeat every 300 s, Ctrl+C to stop
.venv/bin/python -m healthcheck run --interval 60 --max-runs 10
.venv/bin/python -m healthcheck render reports/<file>.json  # rebuild the HTML from a JSON report
```

Each run prints one line per indicator, prints alerts for the problem results, and writes `reports/healthcheck_<target>_<time>.json` and `.html`.
The folder `reports/` is ignored by Git; examples are in `docs/sample_reports/`.

Exit code of `run`: 2 if any indicator is CRITICAL, 3 if any is UNKNOWN (or the configuration
or password is unusable), 1 if any is WARNING, otherwise 0. With `--interval`, the schedule
stops by itself after an authentication failure, because every wrong attempt counts against
the account limit and could lock it.

## Security

- Least privilege: `HC_MONITOR` has `CREATE SESSION` and a role with `READ` on 8 views. Oracle
  refuses every write (tested, see `evidence/tests/E10_monitor_access_tests.txt`).
- Every SQL statement is a fixed `SELECT` stored in `sql/checks/`. No text typed by a user
  can reach the database. The Python filter that accepts only SELECT is a second safeguard,
  not the main protection: the Oracle account is.
- No password in code, configuration, logs or exceptions. Only the Oracle error code is
  logged, never the driver message. The `.env` file must be owned by you and have no
  group or other permission, or it is refused.
- HTML reports are produced with Jinja2 autoescape.

## Known limits

- Tested on one environment only (see Requirements). The connection is not encrypted (no TLS).
- The password is stored in clear text in `.env` (mode 0600). An OS keyring, Oracle Wallet or
  a secrets manager would be the next step, as would password rotation.
- Alerts are printed on the console. There is no e-mail or chat notification.
- The thresholds come from a short baseline (10 healthy runs on a small test database).

## Repository

| Folder | Content |
| --- | --- |
| `src/healthcheck/` | the tool (configuration, credentials, database, checks, runner, reports, alerts, scheduler) |
| `sql/setup/` | scripts that create the monitoring account |
| `sql/checks/` | the SELECT statements of the indicators |
| `config/` | `healthcheck.toml` |
| `tests/unit/` | unit tests (no database needed) |
| `evidence/tests/`, `docs/evidence/` | real outputs and screenshots used in the report |
| `docs/` | decisions log, traceability, indicator definitions |
