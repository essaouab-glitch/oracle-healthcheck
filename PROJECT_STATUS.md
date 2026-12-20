# Project status

Last updated: 2026-12-20. Updated at the end of every step.
Plan: the six official steps of Project 10 (decision D-031). Requirement details
are in docs/traceability.md, indicator details and metrics in docs/indicators.md.

## Steps

| Step | Content | Status |
|---|---|---|
| 1 Define the metrics | indicators.md (with evaluation metrics), decisions-log.md, traceability.md, PROJECT_STATUS.md, evidence E01 to E04 | Done |
| 2 Oracle connection module | .env, accounts, configuration, logging, errors, database module | Not started |
| 3 Health checks | 8 core indicators in vertical slices, then optional IND-09 and IND-10 if the gate is passed | Not started |
| 4 Reports | JSON, HTML (Jinja2), run command | Not started |
| 5 Tests and alerts | alerts, scheduler, integration, regression, tag v1.0 | Not started |
| 6 Incidents and reliability | evidence B and C, measurements, clean-clone test | Not started |

## Deliverables (guidelines, section 6)

| Deliverable | Status |
|---|---|
| D1 Technical report PDF (25 to 40 pages, 16 sections) | In progress: Overleaf template compiles (student statement), no content written, cover page information missing |
| D2 Presentation (12 to 15 slides) | Not started |
| D3 Source code and scripts | In progress: SQL scripts only, no Python code |
| D4 GitHub or GitLab repository | In progress: local Git only (3 commits), no remote, no README |
| D5 Working technical demonstration | Not started |

## Implemented

- Project folder structure in ~/oracle-healthcheck.
- Python virtual environment with oracledb 26.2.0 (import checked, thin mode default).
- requirements.txt (5 pinned dependencies).
- Local Git on branch main, 3 commits: e4e0187, bb7d46, 312a2c7. No remote.
- .gitignore: the logs rule is now /logs/ (verified).
- 00_precheck.sql (executed, read-only, clean result on 2026-12-10).
- 01_create_users.sql, 02_verify_users.sql, 99_drop_users.sql: written, never executed, not tracked.
- docs/indicators.md, docs/decisions-log.md, docs/traceability.md and this file: in the version with the five corrections approved on 2026-12-11 (checked by counts after the edit).
- docs/project_notes.txt (private, ignored by Git).
- LaTeX report template on Overleaf (compiles, no content written).

## Tests executed and their real results

None. Only read-only environment checks were run. No unit or integration test exists yet.

## Not started

All application code, configuration files, tests, incidents, samples, README,
installation guide, diagrams, slides, GitHub remote.

## Environment snapshot

Oracle AI Database 26ai Free 23.26.4.0.0, container oracle-free (healthy on
2026-12-10 after a restart; it had stopped on 2026-12-09 at 23:54 UTC), PDB FREEPDB1,
port 1522, no volume, no backup, ARCHIVELOG, no FRA. No HC_ user or profile exists
in Oracle. No .env file.

## Information needed from the student

- Cover page: institution, Master's program, supervising professor, academic year, submission date.
- Slides format: PPTX or PDF.
- How the professor gets access to the repository (decision D-036).
- Written confirmation of the deadline and of individual work (the student keeps it).

## Blockers and approvals needed

- Creation of .env (local file): waiting for the student.
- Creation of the accounts in Oracle (S2.4): needs the approval phrase written in the section "Approval phrases". It approves only the block shown just before it.
- Each batch of READ grants and each incident: separate approval.
- Each Git commit and each Git push: separate explicit approval.
- 99_drop_users.sql is destructive and is never run without a separate approval.

## Approval phrases

- Creation of the Oracle accounts (S2.4): the student writes: نعم نفّذ S2.4
  The phrase approves only the S2.4 block shown just before it. It does not approve any other action.
- Every other Oracle or container action (READ grants, each incident, listener stop,
  tag v1.0) and every Git commit or push needs its own explicit approval, named in the message.

## Safety reminders

Never run docker rm, reset Docker Desktop or change the CDB. Stop the container with
docker stop -t 120 oracle-free before closing Docker Desktop or shutting down the PC.
Prevent Windows sleep during measurements.

## Dates

Official deadline: 20 Dec 2026 (student statement, to keep in writing; the official
documents give no calendar date). Calendar option A (decision D-034): development
frozen as v1.0 on Mon 14 Dec evening; report, slides and demo finished Fri 18 Dec;
19 and 20 Dec are margin only.

## Calendar (option A, about 8 to 9 hours per day, at least 1 hour of report per day)

| Day | Development | Report sections (official numbering) |
|---|---|---|
| Fri 11 Dec | finish step 1, then step 2 (accounts, configuration, logging, errors, connection) | 3, 8 |
| Sat 12 Dec | step 3: skeleton, then IND-04, IND-02, IND-06, IND-07 | 5, 6 |
| Sun 13 Dec | step 3: IND-05, IND-03, IND-01, IND-08, negative tests, baseline | 7 |
| Mon 14 Dec | steps 4 and 5: reports, CLI, alerts, scheduler, regression, freeze v1.0 | 9 |
| Tue 15 Dec | step 6: incidents (one approval per incident), measurements | 10 |
| Wed 16 Dec | end of incidents, clean-clone test, README, installation guide, demo script | 11, 12 |
| Thu 17 Dec | final writing of the report (16 sections, 25 to 40 pages) | 1, 2, 4, 13, 14, 15, 16 |
| Fri 18 Dec | slides (12 to 15), three rehearsals, PDF export, repository, backup | review |
| Sat 19 and Sun 20 Dec | margin, no planned work | |

Checkpoints (rules, not re-planning):
- Fri evening: accounts created and Python connection done (E08). Otherwise Saturday starts with the end of step 2.
- Sat evening: skeleton and IND-04, IND-02, IND-06, IND-07 done. Otherwise IND-09 and IND-10 are dropped (future work).
- Sun evening: the 8 core indicators done with evidence A. Otherwise step 4 has priority over advanced tests.
- Mon evening: v1.0 frozen, latest Tue noon.
- Wed evening: incidents done (at least 5 of 8). The others are marked "Not done" with the reason.
- The calendar changes only for a technical blocker or a student decision, with a line in docs/decisions-log.md.

## Documentation rhythm (decision D-039)

- Before the code: requirements, metrics, decisions, environment.
- During: at the end of each task, one record in the notes, the evidence saved with tee,
  the traceability line updated, one report paragraph, one commit, the next action.
- After v1.0: results, discussion, conclusion, abstract, cover page, appendices, slides.
- The report contains only verified facts. Anything else stays a placeholder.

## Status on 2026-12-20

- Application, 376 automated tests, three incidents (I1, I2, I3) and checks E44 to E46 are done and pushed.
- E47 (clean clone) is done. Its screenshots are not yet committed.
- Tag v1.0 is not created.
- Open: requirements.txt (D-050), professor access to the private repository (D-036).

## Exact next action

Commit the updated documentation, then the E47 screenshots, each with its own approval. Then decide on requirements.txt, tag v1.0 and give the professor access.
