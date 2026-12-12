# Health indicators specification

Status: DRAFT 2026-12-11. Corrections 1 to 7 (2026-12-10) and the five corrections of
2026-12-11 are approved by the student.
Role: single source of truth. Code, tests, report and slides refer to this file.
Validation: NO indicator is validated yet (query, least-privilege grant, test, evidence).
Oracle column names come from the Oracle documentation and are confirmed by real
queries run with the monitoring account in each slice.

## 1. Conventions

- Statuses: OK, WARNING, CRITICAL, UNKNOWN (the value could not be obtained).
- Types: measurement = value read directly; derived = computed from several values.
- Tiers: core (8 indicators, mandatory) and optional (2 indicators, disabled by default, decision D-025).
- Thresholds of the core indicators are PROPOSALS, confirmed after the baseline
  measurement with HC_MONITOR. Thresholds of the optional indicators are NOT set
  yet (decision D-030).
- Configuration rule: an enabled indicator must have thresholds. The configuration
  validation rejects an enabled indicator without thresholds (to implement and to
  test). A disabled indicator may have none.
- Exit code of a run (proposal): 2 if any CRITICAL; otherwise 3 if a core indicator
  is UNKNOWN or an internal error occurs; otherwise 1 if any WARNING; otherwise 0.
  An optional indicator that is UNKNOWN never changes the exit code.
- Evidence per indicator: A = normal state (OK), B = anomaly detected,
  C = cleanup verified. A is produced in the slice of the indicator (step 3).
  B and C are produced in step 6, only with explicit approval.

## 2. Summary

| ID | Name | Tier | Type | Source | Unit |
|---|---|---|---|---|---|
| IND-01 | Database availability (connectivity and open state) | core | measurement | connection attempt, V$INSTANCE, V$PDBS | status |
| IND-02 | Tablespace usage | core | measurement | DBA_TABLESPACE_USAGE_METRICS | % |
| IND-03 | Session and process utilization | core | derived | V$SESSION, V$PROCESS, V$PARAMETER | % |
| IND-04 | Invalid objects | core | measurement | DBA_OBJECTS | count |
| IND-05 | Locked or expiring accounts | core | derived | DBA_USERS | risk score |
| IND-06 | Blocking sessions | core | measurement | V$SESSION | seconds |
| IND-07 | Long-running queries | core | measurement | V$SESSION, V$SQL | seconds |
| IND-08 | Connection latency | core | measurement (tool side) | none (CREATE SESSION only) | ms |
| IND-09 | Archived redo accumulation | optional | measurement | V$ARCHIVED_LOG | MB |
| IND-10 | Alert log ORA- errors | optional | measurement | V$DIAG_ALERT_EXT | count |

The sources are candidates. Each one is confirmed in its slice with the
monitoring account (READ grant only).

## 3. Details

### IND-01 Database availability (connectivity and open state)
- Purpose: detect a database that a client cannot reach, or that is reachable but not open or restricted.
- What is observed (client point of view):
  1. A new connection to host, port and service, within the configured timeout.
  2. If the connection succeeds: V$INSTANCE.STATUS and, for FREEPDB1, OPEN_MODE and
     RESTRICTED from V$PDBS (fallback: V$DATABASE.OPEN_MODE). Candidate sources,
     confirmed in the slice with the monitoring account.
- A failed connection does not tell by itself whether the instance is open. A stopped
  listener, an unregistered service, an instance that is down and a wrong password all
  end in a connection error. The tool records the error text and a category (listener
  unreachable, service unknown, instance not available, authentication failed, timeout,
  other). The categories and their matching rules are defined from the real error
  messages observed. python-oracledb thin mode reports client-side errors as DPY-xxxx
  and server errors as ORA-xxxxx (statement from the python-oracledb documentation, to be
  confirmed by the observed messages). No error code is assumed in advance.
- Thresholds (proposal): CRITICAL if the connection fails, if INSTANCE STATUS is not
  'OPEN', or if the PDB OPEN_MODE is not 'READ WRITE'. WARNING if RESTRICTED = 'YES'.
- When the connection fails: IND-01 is CRITICAL, IND-08 and the other indicators are
  UNKNOWN, the report is still produced, the exit code is 2.
- Expected output when healthy: OK, with instance status, open mode and restricted flag
  in the details.
- Tests:
  - Unit tests with simulated values for every branch, including the branches that
    cannot be injected: one connection failure per error category, STATUS not OPEN,
    OPEN_MODE not READ WRITE, RESTRICTED = 'YES'.
  - Incident (step 6, explicit approval): stop and start the listener. It reproduces
    the connection-failure branch only. The instance is expected to stay open (to be
    shown, not assumed): the evidence also contains a local connection made inside the
    container with OS authentication, which does not use the listener.
- Limits: shutting down the instance or closing the PDB would exercise the other
  branches, but these are CDB-level or data-risk actions excluded by D-007. Those
  branches are covered by unit tests and by the healthy-state evidence only. A
  connection to localhost through the Docker port mapping does not represent a real network.

### IND-02 Tablespace usage
- Purpose: detect tablespaces that are nearly full.
- Source: DBA_TABLESPACE_USAGE_METRICS (used percent per tablespace).
- Measure: the highest percentage over all tablespaces; the tablespaces above the
  warning level are listed in the details.
- Thresholds (proposal): WARNING 80, CRITICAL 90.
- Baseline observed as SYSDBA on 2026-12-06: 0 % everywhere. The existing datafiles
  autoextend, so their percentage is relative to the maximum size.
- Incident (step 6): a small fixed-size HC_ tablespace filled with test data.

### IND-03 Session and process utilization (derived)
- Purpose: detect saturation of the session or process limits.
- Source: V$SESSION, V$PROCESS, V$PARAMETER ('sessions', 'processes').
- Formulas (all values are counts):
      sessions_pct  = 100 * session_count / sessions_limit
      processes_pct = 100 * process_count / processes_limit
      value         = MAX(sessions_pct, processes_pct)
  session_count = number of rows of V$SESSION visible to the monitoring account
  (user and background sessions, because the sessions limit applies to all of them;
  to confirm in the slice). user_session_count (TYPE = 'USER') is given in the details.
  process_count = number of rows of V$PROCESS.
  The limits come from V$PARAMETER (TO_NUMBER of VALUE).
- Missing or zero limit: the result is UNKNOWN (no division by zero).
- The details give both percentages and the limit that is closest.
- Thresholds (proposal): WARNING 70, CRITICAL 85.
- Baseline observed as SYSDBA on 2026-12-06: 87 sessions (84 background, 3 user)
  for a limit of 322 (about 27 %), and 91 processes for a limit of 200 (about 45 %).
  These values are re-measured with HC_MONITOR.
- Incident (step 6): N held connections with a lowered test threshold.

### IND-04 Invalid objects
- Purpose: detect broken application objects.
- Source: DBA_OBJECTS with STATUS = 'INVALID' and ORACLE_MAINTAINED = 'N'.
- Measure: number of invalid objects.
- Thresholds (proposal): WARNING 1, CRITICAL 5.
- Baseline observed as SYSDBA: 0.
- Incident (step 6): drop the base table of a view owned by an HC_ account.

### IND-05 Locked or expiring accounts (derived)
- Purpose: detect accounts that cannot log in or will soon expire.
- Source: DBA_USERS (ACCOUNT_STATUS, EXPIRY_DATE) with ORACLE_MAINTAINED = 'N'.
- Measure: a risk_score per account (integer):
      0 = nothing to report
      1 = ACCOUNT_STATUS = 'OPEN' and EXPIRY_DATE within N days
          (N configurable, proposal 7)
      2 = ACCOUNT_STATUS is anything other than 'OPEN' (locked or expired)
  The value of the indicator is the highest risk_score. The score is ordinal:
  2 is more serious than 1, but two accounts at 1 do not add up to 2.
  The accounts concerned are listed in the details.
- Thresholds: WARNING at risk_score >= 1, CRITICAL at risk_score >= 2.
- Configuration: a list of accounts that are allowed to be locked is ignored.
- Design note: the monitoring profile has an unlimited password life so that the
  monitoring account never raises its own alert.
- Baseline observed as SYSDBA: 0 non-open accounts.
- Incident (step 6): lock the HC_TEST account.

### IND-06 Blocking sessions
- Purpose: detect lock contention.
- Source: V$SESSION (TYPE, BLOCKING_SESSION, SECONDS_IN_WAIT).
- Calculation:
      rows kept : TYPE = 'USER' and BLOCKING_SESSION IS NOT NULL
      per row   : SECONDS_IN_WAIT
      value     : MAX(SECONDS_IN_WAIT) over the kept rows; 0 if there is no row
  The details give the blocked session, the blocking session and the account.
- SECONDS_IN_WAIT is the time spent in the current wait (to confirm against the
  Oracle documentation and by the incident). It is not always the total duration of
  the blocking, if the session goes through several waits. Fallback if the column
  is unavailable or misleading: WAIT_TIME_MICRO / 1000000.
- What the slice proves: the query runs with the monitoring account and returns 0
  on the healthy database (evidence A). Whether the counter grows during a real
  blocking is proved only by the incident (evidence B, step 6).
- Thresholds (proposal): WARNING 30, CRITICAL 120.
- Baseline observed as SYSDBA: 0 blocked sessions.
- Incident (step 6): two HC_TEST sessions updating the same row.

### IND-07 Long-running queries
- Purpose: detect slow active statements.
- Source: V$SESSION (STATUS = 'ACTIVE', TYPE = 'USER', LAST_CALL_ET), and V$SQL for
  the SQL text (joined by SQL_ID).
- Measure: MAX(LAST_CALL_ET), in seconds, over the active user sessions. The
  monitoring session is excluded. The SQL text is truncated in the reports (length
  configurable) because it can contain data.
- Limits of LAST_CALL_ET (to state in the report):
  - For an ACTIVE session it is the time since the session became active, that is
    since the start of the current call, not of the current SQL statement.
  - A PL/SQL block that runs several statements is one call. The indicator detects
    long calls. The name "long-running queries" is kept for readability.
  - A session that waits for a lock is also active, so IND-06 and IND-07 can both
    fire for the same situation (accepted overlap).
  - The check is a sample taken at the time of the run. A statement that starts and
    ends between two runs is never seen. The detection delay depends on the run interval.
  - An INACTIVE session is ignored, whatever the time since its last call.
- Thresholds (proposal): WARNING 60, CRITICAL 300.
- Incident (step 6): DBMS_SESSION.SLEEP in an HC_TEST session.

### IND-08 Connection latency
- Purpose: detect slow logins.
- Source: measured by the tool, not by a view. The only privilege needed is CREATE SESSION.
- Definition: latency_ms = connect_ms + query_ms
      connect_ms : duration of oracledb.connect(), from just before the call until it returns
      query_ms   : time to execute SELECT 1 FROM DUAL and fetch the result
  Both parts are given in the details. The clock is time.perf_counter() (monotonic).
- The connection that is measured is the one used by the whole run (no extra connection).
- A connection timeout (configurable, proposal 10 s) prevents a silent database from
  blocking the run.
- If the connection fails the indicator is UNKNOWN: the failure is already reported by
  IND-01, so there is no double alert.
- One sample per run, no averaging. The first connection of a process may include
  one-time costs (to look at in the baseline).
- Thresholds (proposal): WARNING 1000 ms, CRITICAL 3000 ms.
- Limit: a connection to localhost does not represent a real network.
- Incident (step 6): an AFTER LOGON trigger that sleeps for the monitoring user only,
  removed and verified afterwards.

### IND-09 Archived redo accumulation (optional)
- Purpose: detect unbounded growth of archived logs (no FRA is configured and no
  cleanup is set up).
- Source: V$ARCHIVED_LOG with DELETED = 'NO'.
- Measure: total size in MB; the number of files and the age of the oldest file in the details.
- Thresholds: NOT SET (D-030). They are fixed after the baseline measurement and
  the verification of the grant.
- Observed as SYSDBA on 2026-12-06: 4 files, 615 MB. The value only grows, so a
  fixed threshold must be justified by the disk space.
- Test: a threshold-boundary test with a test configuration. A real fault injection
  would force log switches (CDB level) and is not planned.

### IND-10 Alert log ORA- errors (optional)
- Purpose: detect recent ORA- errors.
- Source: V$DIAG_ALERT_EXT (MESSAGE_TEXT containing ORA-, within a time window).
- Measure: number of messages in the window.
- Thresholds and window: NOT SET (D-030). The window must be at least as long as
  the interval between two runs; the same error is counted at every run while it
  stays in the window (no deduplication).
- Observed as SYSDBA: 0 ORA- messages in 7 days; the visible history was short.
- Test: to be defined after the feasibility check. A tablespace-full error may be
  logged (hypothesis, not tested).

## 4. Activation gate for optional indicators

IND-09 and IND-10 are enabled only when all of these are true:
1. The query works with HC_MONITOR using READ grants only.
2. A unit test passes.
3. There is no false positive on the healthy database.
4. A detection test exists and passes.

Otherwise they stay disabled and are documented as future work. They must never
change the results or the exit code of the core indicators.

## 5. Licensing

No AWR or ASH view (DBA_HIST_*, V$ACTIVE_SESSION_HISTORY) is used. Each view is
checked against the Oracle licensing information before it is retained.

## 6. Evaluation metrics (defined before the tests)

Status: DEFINITION ONLY. Every metric below is "Not measured" until its evidence exists.
Results are never written in this file. They go to evidence/measurements.csv (raw data)
and to the report (section 12), from the frozen version v1.0.
- Kind "Target": a pass or fail objective fixed before the tests.
- Kind "Descriptive": measured and reported, with no pass or fail target before the baseline.
Raw data columns: run_id, timestamp_utc, scenario, indicator_id, status, value,
duration_ms, note. All timestamps are in UTC.

A fault is "detected" when a run made after the fault is established reports WARNING or
CRITICAL for the expected indicator and the alert is produced. The fault is "established"
when the injection command has finished and an independent observation confirms it.

| ID | Metric | Method | Kind | Target before the tests | Evidence |
|---|---|---|---|---|---|
| MET-01 | Detection rate of injected faults | detected scenarios / executed scenarios. A scenario that is not executed is not counted and is listed as "Not done". | Target | 100 % of the executed scenarios detected | E17 to E24 (B), E26 |
| MET-02 | False positive rate on healthy runs | healthy runs with any WARNING or CRITICAL / N healthy runs, N = 10 | Target | 0 of 10 healthy runs with WARNING or CRITICAL. Any alert on a healthy run is analysed first (threshold or defect). | E12, E26 |
| MET-03 | Detection delay (MTTD) | time between the moment the fault is established and the report timestamp of the first run that shows the expected status, per scenario. It includes the run interval and any waiting needed to reach the threshold of the indicator; both are reported. | Descriptive | none; compared with the run interval | E26 |
| MET-04 | Run duration | wall-clock time of a complete run over the N healthy runs: minimum, median, maximum | Descriptive | none before the baseline | E26 |
| MET-05 | Overhead on the database | duration of each indicator query in ms, and number of sessions opened by a run | Descriptive | none before the baseline | E26 |
| MET-06 | Safe handling of exceptions | failure scenarios (database unreachable, missing grant, invalid configuration, SQL error) that end without a crash, with the expected status and exit code / executed failure scenarios | Target | 100 % of the executed failure scenarios | E25, E16 |
| MET-07 | Test pass rate and coverage | pytest passed / total. Coverage with pytest-cov (dev extra, not installed yet). | Target (pass rate), Descriptive (coverage) | all tests pass; coverage reported without a target | E16 |
| MET-08 | Manual versus automated time | one manual execution of the same checks with SQL*Plus timed by stopwatch, compared with the duration of an automated run | Descriptive | none; both times reported | E30, E26 |
| MET-09 | Report reproducibility | (a) the same JSON gives an identical HTML (byte comparison); (b) two runs on an unchanged database give the same statuses (time-dependent values may differ) | Target | (a) identical HTML; (b) identical statuses | tests, E13, E14 |
| MET-10 | Credentials not exposed | occurrences of the real secret values in tracked files, logs and reports, counted by a scan that never prints the secret | Target | 0 occurrences | E15, E27 |

Measurement protocol:
- Baseline: 10 complete runs on the healthy database, with a pause between runs (value
  chosen with the baseline). Used for MET-02, MET-04, MET-05 and to confirm the thresholds.
- Incident runs: one scenario at a time, each with explicit approval, followed by a
  verified cleanup and a new healthy run.
- Final figures come from the frozen version v1.0.

## 7. Recommendation text (actionable reports)

Source of the requirement: the mission of Project 10 asks for actionable administration
reports (derived requirement DR-1 in docs/traceability.md).
- Every indicator has a recommendation text in the configuration (field "recommendation").
- It is shown in the JSON and HTML reports when the status is WARNING or CRITICAL.
- It is written in the slice of the indicator and describes what an administrator
  should check. It never executes an action.