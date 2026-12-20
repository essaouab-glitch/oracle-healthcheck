# Decisions log

Status values: Approved, Proposed (not confirmed), Superseded, Done.
Source of the rule: a decision marked "student" was stated by the student in the
working conversation. Nothing here comes from the official documents unless said.

| ID | Decision | Status | Date | Reason |
|---|---|---|---|---|
| D-001 | Modular command-line application | Approved | 2026-12-06 | Testable, easy to defend |
| D-002 | Reuse the existing oracle-free container | Approved | 2026-12-06 | A second instance costs several GB on drive C |
| D-003 | Pin image digest and release 23.26.4.0.0 in the report | Proposed | 2026-12-06 | Reproducibility |
| D-004 | Develop in WSL, repository in the Linux home | Approved | 2026-12-06 | Speed and permissions |
| D-005 | Connect to localhost:1522, service freepdb1, with a dedicated least-privilege account | Approved in principle | 2026-12-06 | Least privilege. Account creation needs a separate approval. |
| D-006 | HC_ prefix and verified cleanup for every injection | Approved | 2026-12-06 | Protect the shared container |
| D-007 | No CDB change, no deletion, reset or recreation of Docker objects | Approved | 2026-12-06 | The container has no volume and no backup |
| D-008 | UTC timestamps | Approved | 2026-12-06 | Database and container use UTC |
| D-009 | IND-03 reads the limits from V$PARAMETER | Proposed | 2026-12-06 | V$RESOURCE_LIMIT is empty in the PDB. Confirmed in the IND-03 slice. |
| D-010 | Archived redo accumulation replaces the FRA idea | Approved | 2026-12-06 | No FRA is configured. It is now optional IND-09. |
| D-011 | PGA indicator deferred to v1.1 | Approved | 2026-12-06 | Possible extensibility demonstration |
| D-012 | Connectivity incident uses the listener, never docker stop | Approved as a principle | 2026-12-06 | No volume, no backup. Execution needs approval. |
| D-013 | TOML configuration read with tomllib | Approved | 2026-12-10 | Standard library, no extra dependency, comments allowed |
| D-014 | pyproject.toml in the repository | Approved | 2026-12-10 | Carries metadata and the dev extra. Editable install to confirm at creation. |
| D-015 | Jinja2 for the HTML report, autoescape enabled explicitly and tested | Approved | 2026-12-10 | Separates code and template. Escaping is not on by default. |
| D-016 | .gitignore uses /logs/ | Approved | 2026-12-10 | evidence logs must not be ignored. Applied and verified on 2026-12-11. |
| D-017 | Adopt the student's repository structure | Approved | 2026-12-10 | Clearer names |
| D-018 | pytest declared in pyproject.toml (dev extra) | Approved | 2026-12-10 | One file less |
| D-019 | Indicators 9 and 10 out of scope | Superseded | 2026-12-10 | Replaced by D-025 and D-026 |
| D-020 | Keep a single read-only precheck, 00_precheck.sql | Done | 2026-12-10 | Commit 312a2c7. History kept. |
| D-021 | Vertical slices: query, READ grant, unit test, evidence A per indicator. Evidence B and C in step 6. | Approved | 2026-12-10 | Each indicator is finished and proved before the next |
| D-022 | GitHub repository private during development | Approved | 2026-12-10 | Backup without exposure. Public at the end only after a check. |
| D-023 | No open-source licence file (LICENSE) is added to the repository for now. This concerns only the licence of the project's own source code. It says nothing about the Oracle Database Free terms of use, the Oracle licensing of the views used, or the licences of the Python dependencies: those are tracked under G4. | Approved | 2026-12-10 | Student choice. The legal effect of publishing code without a licence is not analysed here and was not verified. To review before the repository is made public (D-036). |
| D-024 | docker update --restart unless-stopped | Proposed (optional) | 2026-12-10 | Changes the container setting. Needs explicit approval. |
| D-025 | Optional indicators are isolated: tier and enabled fields, disabled by default, an UNKNOWN never changes the exit code | Approved | 2026-12-10 | An optional failure must not break the core |
| D-026 | Target 10 indicators. Order: 8 core, then 2 optional, integration and regression, then incidents. Unit tests during development. | Approved | 2026-12-10 | Student decision |
| D-027 | Official deadline 2026-12-20 (student statement, no date in the official documents). Internal target for the report 2026-12-17. The first version of this decision (development finished before 2026-12-13) is superseded by D-034. | Approved | 2026-12-10 | Exams and technical-failure margin. The student keeps the written confirmation. |
| D-028 | Client company named as in Project 10: "An IT services company". No invented company name. | Approved | 2026-12-10 | Stay faithful to the assignment |
| D-029 | Folder sql/security_tests/ for the negative-permission scripts | Approved | 2026-12-10 | Avoids confusion with tests/ |
| D-030 | Thresholds of IND-09 and IND-10 are fixed only after the baseline and the grant check | Approved | 2026-12-10 | Avoid arbitrary values |
| D-031 | The six official steps of Project 10 are the single plan. No extra phase. | Approved | 2026-12-10 | Follow the assignment, avoid confusion |
| D-032 | Documentation set: indicators.md, decisions-log.md, traceability.md (with the evidence register), PROJECT_STATUS.md. Other files are written when there is real content. | Approved | 2026-12-10 | No duplication, no empty files |
| D-033 | An enabled indicator without thresholds is rejected by the configuration validation | Approved | 2026-12-10 | Prevents enabling an optional indicator by mistake |
| D-034 | Calendar option A: development frozen as v1.0 on the evening of 2026-12-14, incidents and measurements on 2026-12-15 and 2026-12-16, report, slides and demo finished on 2026-12-18. The days 2026-12-19 and 2026-12-20 are kept as margin. About 8 to 9 hours per day. | Approved | 2026-12-11 | Keeps a margin for a technical failure instead of 11 to 12 hours per day |
| D-035 | Diagrams F01, F02 and F03 are made with Graphviz (dot). The .dot source and a PNG export are committed in docs/figures/. diagrams.net was planned on 2026-12-11 and Mermaid was tried first, but Graphviz gives a stable and reproducible layout. | Approved | 2026-12-20 | The same sources feed the report, the slides and the repository |
| D-036 | How the professor gets access to the repository: public at the end, or private with an invitation | Proposed (open) | 2026-12-11 | To ask the professor |
| D-037 | Evaluation metrics are defined before the tests (section 6 of indicators.md). The baseline uses 10 healthy runs. | Approved | 2026-12-11 | The guidelines require measurable indicators defined before the tests |
| D-038 | Evidence register extended with E30 (manual check timing) and E31 (scheduler runs) | Approved | 2026-12-11 | Before and after comparison, and automation shown in the demo |
| D-039 | Documentation timing: before the code (requirements, metrics, decisions, environment), during (one verified fact per task, the same day), after v1.0 (results, discussion, conclusion, abstract) | Approved | 2026-12-11 | The report follows the real development and contains no unverified text |
| D-040 | IND-01 is renamed "Database availability (connectivity and open state)" and measures what a client sees: a connection test, then instance status and PDB open mode. The listener incident tests the connection-failure branch only; the other branches are tested with simulated values. E17 and E25 come from the same approved listener stop. | Approved | 2026-12-11 | A stopped listener does not mean a closed instance. Avoid over-claiming. |
| D-041 | Approval phrase for the creation of the Oracle accounts (S2.4): the student's phrase, written once in PROJECT_STATUS.md, valid only for the block shown just before it. Every other Oracle or container action, Git commit and Git push needs its own explicit approval. | Approved | 2026-12-11 | Harmonise with the security rule. No Oracle change without it. |
| D-042 | Incidents I2 and I3 are run only on the dedicated test account HC_TEST (created with NO AUTHENTICATION, no privilege). I1 uses the listener. | Done | 2026-12-19 | Isolate faults from real data and from HC_MONITOR |
| D-043 | Reproducible reports are defined as: the same JSON gives an identical HTML (checked in E44, equal to the committed sample), and two runs on an unchanged database give the same statuses. | Approved | 2026-12-19 | Measurable definition for the acceptance criterion |
| D-044 | Global secret scan E45 on 30 commits, including a search for the real HC_MONITOR password with grep -F -f and no display (0 matches). | Done | 2026-12-19 | Prove that no credential is in the repository history |
| D-045 | Indicators IND-01 to IND-05 are cross-checked against independent read-only SYSDBA queries (E46). SYSDBA is used only for verification, never by the application. | Done | 2026-12-19 | Independent confirmation of the collected values |
| D-046 | Clean-clone test E47 from GitHub at commit 87214f1: install, 376 tests passed, render identical. Done by the author, not by an external reviewer. | Done | 2026-12-19 | Check that the repository alone is enough to install and test |
| D-047 | Deviation: ALTER SYSTEM REGISTER was run once after the listener incident I1 (see E17). It was not needed and goes against the rule of no ALTER SYSTEM. It is disclosed in the report. | Done (deviation) | to confirm (E17) | Honest record of a deviation from the stated rule |
| D-048 | No AI section in the README. The AI-use declaration is written in the report, in the student's own words. | Approved | to confirm | Student's choice |
| D-049 | Working deadline stated by the student: 2026-12-19 at 23:59. The official deadline stays 2026-12-20. | Approved | 2026-12-19 | Margin before the official deadline |
| D-050 | requirements.txt is kept because the professor asked for it, and completed with the four direct dependencies at the tested versions. pyproject.toml gives the dependency ranges. | Done | 2026-12-20 | The old file had 5 packages and lacked python-dotenv and Jinja2 |

## Alternatives considered

Only alternatives that were really compared during the planning are listed.

| ID | Subject | Options compared | Choice | Reason |
|---|---|---|---|---|
| ALT-1 | Architecture | one large script; modular command-line application; web service with a user interface; Prometheus exporter | modular command-line application (D-001) | Testable and simple to explain. The web service and the exporter correspond to other projects of the list (21 and 3) and add cost. |
| ALT-2 | Configuration format | TOML; YAML; JSON | TOML (D-013) | tomllib is in the standard library, comments are allowed, no extra dependency |
| ALT-3 | HTML generation | Python f-strings; Jinja2 | Jinja2 (D-015) | Template separated from the code. Autoescape is not on by default, so it is enabled and tested. |
| ALT-4 | Monitoring privileges | SELECT_CATALOG_ROLE; READ on named views | READ on named views, to be verified in each slice | Narrower privileges, better evidence of least privilege |
| ALT-5 | Scheduling | internal interval loop; cron; APScheduler | internal loop and documented cron | APScheduler adds a dependency without being required |
| ALT-6 | python-oracledb mode | thin; thick | thin (default mode) | No Oracle Client installation is needed |

## Problems and corrective actions

Published summary of the private working notes. Section 13 of the report is compiled from it.

| ID | Problem | Detected by | Corrective action | Lesson |
|---|---|---|---|---|
| E-001 | A pasted command block lost its closing quote and the shell reported a syntax error | shell message | Nothing had changed. Paste one block at a time. | Check the prompt before pasting |
| E-002 | A PowerShell table cut the size column (",37") | truncated output | Re-run with a plain format string: 32.37 GB | Prefer plain-text output |
| E-003 | The terminal echo of long pasted blocks was garbled | visual check | The outputs were complete. Verify the outputs, not the echo. | Verify with counts |
| E-004 | The command wsl typed inside Ubuntu was not found | shell message | No effect. wsl exists only on Windows. | Know which shell is in use |
| E-005 | An expected folder count announced in the instructions was wrong (17 instead of 15) | the real output | Corrected in the notes | Announce only computed values |
| E-006 | Garbled echo again | visual check | Outputs were complete | Same as E-003 |
| E-007 | The instructions announced that a file did not exist, but it existed | ls output | The overwrite protection prevented any damage | Check the real state first |
| E-008 | Docker integration disappeared after a Docker Desktop restart and the oracle-free container exited (code 255) | docker error message, container status | docker start oracle-free. No data loss seen (size 5.44 GB, no volume, instance OPEN). | Stop the container cleanly before closing Docker Desktop |
| E-009 | The date was guessed wrongly instead of asked | the date command | Ask for the system date | Never guess dates |
| E-010 | A line of this log was pasted over another decision (D-033) | row counts: 33 instead of 34, D-027 twice | D-033 restored, D-034 added | Replace one line at a time and check counts |
| E-011 | The number of local commits was announced wrongly (4 instead of 3) | git log | Corrected | State only what the output shows |

## Ambiguities in the official documents

1. Team of two: the guide assumes two people. Individual work was accepted by the professor (student statement). The student keeps the written proof. For the success criterion about both team members, the student alone defends the work.
2. Read-only account "where feasible": interpreted as READ on named views and no DBA role. Incident injection uses a separate path.
3. Reproducible reports: no definition is given. Interpreted as two checks: (a) the same JSON gives an identical HTML; (b) two runs on an unchanged database give the same statuses, time-dependent values may differ.
4. Scheduler and alert channel are not specified: interval loop with documented cron, alerts in a log file and on the console.
5. Separate environments: only one shared container is available. Objects are isolated by the HC_ prefix. This is a limitation to state in the report.
6. Dates: the official documents give no calendar date, only a four-week plan. The dates come from the student.
7. Multiple environments: the project text says the company manages several environments but does not say how many the tool must handle. The tool accepts a list of targets in the configuration. Only one database is demonstrated.
8. Schedule: the guide describes four weeks. The real calendar is shorter (D-034). The difference is stated in the report.
9. Identifiers P, G, AC, GC and DR are our own labels: the official documents do not number requirements. DR-1 is our interpretation of the word "actionable" in the mission.