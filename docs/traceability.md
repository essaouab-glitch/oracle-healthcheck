# Traceability matrix

Status: DRAFT 2026-12-11. Updated at the end of every step.
Requirement status: Not started, Designed, In progress, Implemented (untested), Tested.
Evidence status: To do, Captured, Verified, In report.
Evidence rules: every evidence comes from a command really executed. The text output
is saved with tee under evidence/ (source of truth). A screenshot, when useful, goes
to docs/evidence/ with the same base name. No password, no content of .env, no
personal e-mail. Final results come from the frozen version v1.0. An evidence that
cannot be produced safely is marked "Not done" with the reason.

## A. Requirements

The identifiers P, G, DR, AC and GC are our own labels: the official documents do not
number their requirements. P = Projects.pdf (Project 10), G = GeneralProjectGuidelines.pdf.

### A1. Literal requirements (taken from the official documents)

| ID | Requirement | Official location | Planned implementation | Validation | Evidence | Status |
|---|---|---|---|---|---|---|
| P1 | At least 8 health indicators | Projects.pdf, Project 10, Technical Specifications | sql/checks/, see docs/indicators.md | healthy-database run, values checked by hand | E12 | Designed |
| P2 | Configurable thresholds | Project 10, Technical Specifications | config/healthcheck.toml | unit tests, two configurations | E12 | Designed |
| P3 | Structured logging | Project 10, Technical Specifications | logging_config.py | unit test, log sample | E15 | Designed |
| P4 | Secure credentials | Project 10, Technical Specifications | .env (permissions 600), environment variables, log filter | unit test, Git scan | E07, E15 | Designed (.env does not exist yet) |
| P5 | Error handling | Project 10, Technical Specifications | exceptions.py, UNKNOWN status | unit and incident tests | E25 | Designed |
| P6 | Automated JSON and HTML reports | Project 10, Technical Specifications (automated reports) and Architecture (JSON/HTML reports) | reporting/ | same JSON gives the same HTML | E13, E14 | Designed |
| P7 | Read-only monitoring account where feasible | Project 10, Technical Specifications | HC_MONITOR with READ grants | negative tests | E06, E09, E10 | In progress (scripts written, not executed) |
| P8 | Chain scheduler, connection, views, rules, reports, alerts, including automatic runs by the scheduler | Project 10, Architecture | whole package, scheduler.py | end-to-end run, scheduler runs | E12, E31 | Designed |
| P9 | Tools: Python, python-oracledb, Oracle Free, SQL, pytest, Git, Linux | Project 10, Tools | requirements.txt, pyproject.toml | install check | E01 | Done (clean-clone install and 376 tests, E47) |
| P10 | Automated tests, alerts, incident simulation, reliability evaluation | Project 10, Implementation Steps 5 and 6 | tests/, incidents/ | pytest, scenarios, metrics | E16 to E26 | Not started |
| P11 | Test suite, sample reports, installation guide | Project 10, Deliverables | tests/, samples/, docs/installation.md | files present, clean-clone test | E16, E27 | Not started |
| P12 | Acceptance criteria | Project 10, Acceptance Criteria | see section C | see section C | see section C | Not started |
| P13 | Software architecture and workflow diagrams in the report | Project 10, Deliverables | docs/figures/ (see section E) | review | F01, F02 | Not started |
| G1 | Documented architecture: components, roles, flows, security, dependencies, reliability | Guidelines 4.1 | docs/architecture.md written when the code exists | review | F01, F02, F03 | Designed |
| G2 | Working solution that can be demonstrated | Guidelines 4.2 | src/healthcheck/ | demo and tests | E12 | Not started |
| G3 | Structured, documented, versioned, tested code without secrets | Guidelines 4.3 | whole repository | review, Git scan | E04, E27 | In progress (local Git, 3 commits) |
| G4 | Least privilege, account management, logging, licences, test data only | Guidelines 4.4 | security design, scripts. Licensing check (Oracle Database Free terms of use, Oracle feature licensing of the views, licences of the Python dependencies) against the official sources when architecture.md is written (step 5). Not done yet. | negative tests, review | E06, E10 | Designed |
| G5 | Indicators defined before the tests, real results | Guidelines 4.5 | docs/indicators.md sections 1 to 6, evidence/measurements.csv | measurement run | E26 | In progress (metrics defined, nothing measured) |
| G6 | Record of stages, decisions, problems and corrective actions | Guidelines 5 | project_notes.txt (private), decisions-log.md | files | files | In progress |
| G7 | Technical report PDF, 25 to 40 pages, 16 sections, English, commented screenshots | Guidelines, Deliverable 1 | Overleaf | page and section check | PDF | In progress (template compiles per the student, no content) |
| G8 | Presentation of 12 to 15 slides | Guidelines, Deliverable 2 | presentation/ | slide count | file | Not started |
| G9 | Source code and scripts with execution instructions, sample datasets if needed | Guidelines, Deliverable 3 | repository, README, docs/installation.md | clean-clone test | E27 | In progress (SQL scripts only). Sample dataset: to confirm, the incident scripts create their own HC_ test data. |
| G10 | Repository with README, prerequisites, installation, configuration, code, diagrams, tests, results, report, slides, no secret | Guidelines, Deliverable 4 | GitHub (private for now) | clean clone by an external reviewer | E27 | In progress (local only, no remote, no README) |
| G11 | Live demo: main functions, scripts and automation, a realistic business scenario, an incident, results | Guidelines, Deliverable 5 | docs/demo.md | rehearsal | E12, E17 to E25, E31 | Not started |
| G12 | Defense of 15 minutes: 3 context, 5 demo, 2 results, 5 questions | Guidelines 7 | rehearsals | timed rehearsals | none | Not started |
| G13 | AI use: understand, test, cite the main resources, own contribution | Guidelines 8 | note in the report appendix, resource list in the notes | review | none | Not started |
| G14 | Document the distribution of responsibilities. Individual work accepted by the professor (student statement). | Guidelines 3 | report section 3 (organization) | review | none | Not started |
| G15 | Before and after comparison where possible, reduction of manual operations | Guidelines 4.5 | manual timing compared with the automated run | MET-08 | E30, E26 | Not started |
| G16 | Identify the main security risks and the protections applied | Guidelines 4.4 | table in docs/architecture.md and report | review | E10 | Not started |
| G17 | Four-week plan of the guide versus the shorter real calendar, explained honestly (our reading) | Guidelines 5 | report sections 3 and 14 | review | none | Not started |
| G18 | Client company presentation: sector, IT environment, sponsor, requirements, constraints | Guidelines 2 and Deliverable 1 section 4 | report section 4, generic roles, assumptions labelled | review | none | Not started |
| G19 | Technology alternatives compared and justified | Guidelines 3 and Deliverable 1 section 6 | decisions-log.md (Alternatives considered) | review | none | In progress |

### A2. Derived requirements (our interpretation, not a literal requirement)

| ID | Requirement | Basis and interpretation | Planned implementation | Validation | Evidence | Status |
|---|---|---|---|---|---|---|
| DR-1 | Reports are actionable: each indicator carries a recommendation text, shown in the reports on WARNING and CRITICAL | Basis: the Mission of Project 10 ("generates actionable administration reports"). Interpretation: a "recommendation" field per indicator is our design choice, not a literal requirement. | field "recommendation" in the configuration, rule in indicators.md section 7 | shown in the JSON and HTML reports | E13, E14 | Designed |

## B. Indicators

Thresholds, formulas and limits are in docs/indicators.md only.

| ID | SQL file | Evaluator | Unit test | Evidence A (step 3) | Evidence B and C (step 6) | Status |
|---|---|---|---|---|---|---|
| IND-01 | checks/instance_status.sql | status_match | planned, with simulated values for every branch | E17-A | E17-B, E17-C | Not started |
| IND-02 | checks/tablespace_usage.sql | max_threshold | planned | E18-A | E18-B, E18-C | Not started |
| IND-03 | checks/session_process_usage.sql | max_threshold | planned | E19-A | E19-B, E19-C | Not started |
| IND-04 | checks/invalid_objects.sql | count_threshold | planned | E20-A | E20-B, E20-C | Not started |
| IND-05 | checks/account_status.sql | max_threshold | planned | E21-A | E21-B, E21-C | Not started |
| IND-06 | checks/blocking_sessions.sql | max_threshold | planned | E22-A | E22-B, E22-C | Not started |
| IND-07 | checks/long_running_queries.sql | max_threshold | planned | E23-A | E23-B, E23-C | Not started |
| IND-08 | none (checks/connection_latency.py) | custom | planned | E24-A | E24-B, E24-C | Not started |
| IND-09 | optional/tier_b/archived_redo_accumulation.sql | max_threshold | planned | E28-A | E28-B | Not started (optional) |
| IND-10 | optional/tier_b/alert_log_errors.sql | count_threshold | planned | E29-A | E29-B, E29-C | Not started (optional) |

## C. Acceptance criteria and success criteria

Acceptance criteria of Project 10 (Projects.pdf):

| ID | Criterion | How it will be shown | Status |
|---|---|---|---|
| AC-1 | All required indicators collected correctly | healthy-database run, no false positive, values checked by hand | Not started |
| AC-2 | Injected faults detected | one detection per incident, cleanup verified | Not started |
| AC-3 | Exceptions handled safely | database unreachable, missing grant, invalid configuration | Not started |
| AC-4 | Reports reproducible | the same JSON gives the same HTML (test), same statuses on an unchanged database | Not started |
| AC-5 | Credentials not exposed | Git scan, log filter test | Not started |

Success criteria of the guidelines (section 9):

| ID | Criterion | How it will be shown | Status |
|---|---|---|---|
| GC-01 | The business problem is understood and clearly explained | report sections 3 to 5 | Not started |
| GC-02 | A coherent, technically justified architecture is proposed | report section 7, decisions-log.md | Not started |
| GC-03 | A working solution meets the main requirements | healthy run and tests | Not started |
| GC-04 | The required functionalities are demonstrated | live demo | Not started |
| GC-05 | Reproducible and documented tests | pytest, clean-clone test | Not started |
| GC-06 | Concrete and measurable results | measurements, MET-01 to MET-10 | Not started |
| GC-07 | Incidents, technical challenges and limitations analysed | report sections 11, 13, 14 | Not started |
| GC-08 | All required deliverables submitted | PROJECT_STATUS.md deliverables table | Not started |
| GC-09 | Repository organized, installation and usage documented | README, docs/installation.md | Not started |
| GC-10 | The work can be defended confidently (individual work: the student defends alone) | rehearsals | Not started |

## D. Evidence register

Text folders are created when the first evidence enters them. Report sections use
the official numbering of the professor (1 cover page to 16 references and appendices).

| Code | File base name | Description | Text folder | Requirement or indicator | Report section | Status |
|---|---|---|---|---|---|---|
| E01 | E01_versions | Versions of Ubuntu, Python, Git, Docker, oracledb | evidence/env/ | P9 | 8 | Verified |
| E02 | E02_container_healthy | Healthy container and image digest | evidence/env/ | P9 | 8 | Verified |
| E03 | E03_oracle_instance | Oracle version, PDB read write, ARCHIVELOG | evidence/env/ | P9 | 8 | Verified |
| E04 | E04_structure_git | Project tree and Git history | evidence/env/ | G3 | 9 | Verified |
| E05 | E05_accounts_created | Creation of the accounts (passwords masked) | evidence/setup/ | P7, G4 | 9 | To do |
| E06 | E06_accounts_verified | Accounts and privileges verified | evidence/setup/ | P7, G4 | 9 | To do |
| E07 | E07_env_permissions | Permissions of .env (no content) | evidence/setup/ | P4 | 9 | To do |
| E08 | E08_python_connection | First successful Python connection | evidence/setup/ | P8 | 9 | To do |
| E09 | E09_read_grants_matrix | READ grants tested view by view | evidence/setup/ | P7, IND-01 to IND-10 | 9 | To do |
| E10 | E10_negative_tests | The monitoring account cannot modify anything | evidence/setup/ | P7, G4, G16 | 9, 11 | To do |
| E11 | E11_cli_help | Command-line help | evidence/runs/ | P8 | 10 | To do |
| E12 | E12_normal_run_ok | Normal run, indicators OK | evidence/runs/ | P1, P2, P8 | 10, 11 | To do |
| E13 | E13_json_report_excerpt | Excerpt of the JSON report | evidence/runs/ | P6, DR-1 | 9, 10 | To do |
| E14 | E14_html_report | HTML report in the browser | evidence/runs/ | P6, DR-1 | 10 | To do |
| E15 | E15_structured_logs | Structured logs without any password | evidence/runs/ | P3, P4 | 9, 11 | To do |
| E16 | E16_pytest_pass | Full pytest run passes | evidence/tests/ | P10, G3 | 11 | To do |
| E17 | E17_IND-01_listener_down | Listener stopped: new connections fail, IND-01 CRITICAL, instance shown still OPEN by a local connection | evidence/incidents/IND-01/ | IND-01 | 11 | To do |
| E18 | E18_IND-02_tablespace_full | Full tablespace, detection | evidence/incidents/IND-02/ | IND-02 | 11 | To do |
| E19 | E19_IND-03_sessions_load | Session load, detection | evidence/incidents/IND-03/ | IND-03 | 11 | To do |
| E20 | E20_IND-04_invalid_object | Invalid objects, detection | evidence/incidents/IND-04/ | IND-04 | 11 | To do |
| E21 | E21_IND-05_account_locked | Locked account, detection | evidence/incidents/IND-05/ | IND-05 | 11 | To do |
| E22 | E22_IND-06_blocking_session | Blocking session, detection | evidence/incidents/IND-06/ | IND-06 | 11 | To do |
| E23 | E23_IND-07_long_query | Long call, detection | evidence/incidents/IND-07/ | IND-07 | 11 | To do |
| E24 | E24_IND-08_slow_connection | Slow connection, detection | evidence/incidents/IND-08/ | IND-08 | 11 | To do |
| E25 | E25_db_unreachable_handling | Same approved listener stop as E17, whole-run behavior: no crash, report produced, other indicators UNKNOWN, alert, exit code 2 | evidence/incidents/ | P5, IND-01 | 11 | To do |
| E26 | E26_measurements | Measurements table (detection delay, duration, rates) | evidence/measurements.csv | G5, P10, MET-01 to MET-10 | 12 | To do |
| E27 | E27_github_repo_tag | GitHub page, tag v1.0 and pre-publication secret scan | evidence/release/ | G3, G9, G10 | 16 | To do |
| E28 | E28_IND-09_redo_boundary | Threshold-boundary test on archived redo (optional) | evidence/incidents/IND-09/ | IND-09 | 11 | To do |
| E29 | E29_IND-10_alert_log | ORA- errors detection (optional) | evidence/incidents/IND-10/ | IND-10 | 11 | To do |
| E30 | E30_manual_check_timing | Timed manual execution of the same checks (SQL*Plus, stopwatch) | evidence/manual/ | G15, MET-08 | 12 | To do |
| E31 | E31_scheduler_runs | Several automatic runs of the scheduler | evidence/runs/ | P8, G11 | 9, 10 | To do |

For the incident evidence the suffixes are: -A normal state before (produced in the
step 3 slice), -B anomaly detected, -C cleanup verified (both in step 6). Example
file: E18-B_detection.txt. E17 and E25 come from the same approved listener stop.

## E. Figures

Made with diagrams.net (D-035). Source .drawio and exported PDF or PNG in docs/figures/.
The architecture figure is drawn as a draft before the code and finalised after the code.

| ID | Figure | Purpose | Report section | Status |
|---|---|---|---|---|
| F01 | Software architecture | modules, flows, security | 7 | Done (docs/figures/F01_architecture.png) |
| F02 | Workflow of one run | sequence from the scheduler to the alerts | 7 | Done (docs/figures/F02_run_workflow.png) |
| F03 | Deployment of the environment (optional) | WSL, Docker container, Oracle, ports | 7, 8 | Done (docs/figures/F03_deployment.png) |
## Evidence update 2026-12-20

| ID | Evidence | Result | Status |
|---|---|---|---|
| E26 | Baseline of 10 healthy runs | 80 results OK, 0 false positives, run duration median 218.2 ms | Done |
| E43 | Scheduler, 3 runs | 186.0, 97.6 and 119.4 ms, stops as designed | Done |
| E44 | Reproducibility | Same JSON gives identical HTML, equal to the committed sample | Done |
| E45 | Secret scan on 30 commits | No credential found, real password search gave 0 matches | Done |
| E46 | Cross-check of IND-01 to IND-05 with SYSDBA queries | Values match | Done |
| E47 | Clean clone at commit 87214f1 | Install, 376 tests passed, render identical. Screenshots not yet committed. | Done by the author |
| I1 | Listener stopped | IND-01 CRITICAL, 7 UNKNOWN, exit code 2 | Done |
| I2 | Invalid object | IND-04 WARNING, exit code 1 | Done |
| I3 | Locked account | IND-05 CRITICAL, exit code 2 | Done |

IND-02, IND-03, IND-06, IND-07 and IND-08 have no live fault injection. See decisions-log.md D-047 for the ALTER SYSTEM REGISTER deviation.
