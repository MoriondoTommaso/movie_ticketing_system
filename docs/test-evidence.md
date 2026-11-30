# Handover verification evidence

T27 rehearsal on application baseline `bc0d886`: Python 3.13.13,
MySQL 8.4.13 (pinned Compose image), Compose v5.5.1, Ruff 0.17.5.
The pytest run used its own Compose project and ports; the live contention
demo used a different project and test schema instance.

| Command or observation | Result |
|---|---|
| `python -m pytest tests/integration/test_queries.py tests/integration/test_demo.py -q` | 16 passed; executes the bound SQL artifact and verifies the demo |
| `python -m pytest -q` | 304 passed in 42.83 seconds |
| `python -m ruff check .` / `python -m ruff format --check .` | Passed; 56 Python files already formatted |
| `python -m pip check` / `python -m pip wheel --no-deps --wheel-dir <temporary directory> .` | No broken requirements; wheel built |
| `git diff --check` | Passed |
| Local Markdown file links in `README.md`, `docs/test-evidence.md`, `docs/contributions.md`, and `docs/demo-script.md` | Relative file targets exist; external links and heading fragments were not checked |
| README schema and seed imports, then `python -m src.main` | Empty development schema loaded; module showed the login prompt and exited on `0` |
| `python -m src.demo_concurrency` on a separately marked test schema | `10/9/9` initially; receipt 309 and one capacity rejection; sold/history `10/10` |

The test paths below were included in the full suite unless noted otherwise.

| Criterion | Evidence |
|---|---|
| SC1 — ER and assumptions | [ER PDF](../ER_diagram.pdf), [assumptions](assumptions.md), T04 artifact PRs #47 and #50. This is artifact evidence, not automated coverage of the diagram. |
| SC2 — Schema and fixtures | `tests/integration/test_schema.py` and `test_seed.py`; clean development imports observed above. |
| SC3 — Five SQL queries | `tests/integration/test_queries.py`: actual Q1–Q5 with connector bindings, ordered service parity and fixture totals. |
| SC4 — Login and role checks | `tests/integration/test_auth.py` and `test_cli_flows.py`: stored-role login, credential retry and administrator denial. |
| SC5 — Combined search | `tests/integration/test_search.py` and `tests/unit/test_pricing.py`: filters, screening details, availability and price rules. |
| SC6 — Client journeys | `tests/integration/test_cli_flows.py`, `test_payments.py`, and `test_history.py`: menu journeys, method ownership and retained history. |
| SC7 — Administrator journeys | `tests/integration/test_cli_flows.py`, `test_scheduling.py`, and `test_schedule_views.py`: schedule validation, overlap rejection, views and reports. |
| SC8 — Atomic booking | `tests/integration/test_booking.py` and `test_booking_failures.py`: committed multi-ticket booking, rollback, capacity, and post-failure lock release. |
| SC9 — Last-seat race | `tests/concurrency/test_last_seat.py` and the live demo above: one winner, one rejection, sold and history reconcile at 10. |
| SC10 — Accurate reports | `tests/integration/test_movie_revenue.py`, `test_theater_revenue.py`, and `test_occupancy.py`: captured totals and screening-grain weighted capacity. |
| SC11 — Failure evidence | `tests/integration/test_cli_flows.py` for login retry; `test_booking.py` for excess quantity and inactive, foreign, and missing methods; `test_scheduling.py` for invalid and overlapping schedules; `test_booking_failures.py` for rollback; `tests/concurrency/test_last_seat.py` for contention. |
| SC12 — Reproducible handover | [README](../README.md) and [contributions](contributions.md). Documented commands checked against Compose and package metadata; fresh installation is T28. Owner-supplied review references remain pending. |
| SC13 — Presentation | [Demo script](demo-script.md) covers the required sequence; live contention verified above. Full group rehearsal and individual explanations are not claimed as complete. |

## T28 — Fresh installation and artifact inventory

Verified from a clean `git archive` of `b2c30af`, not the T27 working
environment. Followed the README from a new `.venv` and `.env` on macOS
arm64: Python 3.13.13, Docker Compose v5.5.1, MySQL 8.4.13, Connector
26.10.0, pytest 9.2.0 and Ruff 0.17.5. Used a new Compose project and
volumes with development/test ports 26206/26207. The live demo used a
separate marked schema, project and port. Normal development settings and
data were untouched.

| Check | Observed result |
|---|---|
| `python -m pip install -e '.[dev]'` and `python -m pip check` | Pinned install succeeded; no broken requirements |
| README Compose startup and `schema.sql` then `data.sql` imports | Both services healthy; both imports succeeded on the empty development target |
| `python -m src.main` | Login prompt displayed; `0` exited cleanly. Role journeys covered by the suite below |
| `python -m pytest tests/integration/test_queries.py tests/integration/test_demo.py -q` | 16 passed in 2.60 s |
| `python -m pytest -q` | 304 passed in 43.27 s; no skips |
| Ruff lint and format checks on `.` and on `src tests` | All passed |
| `python -m pip wheel --no-deps --wheel-dir dist .` | Built `db_project-0.1.0-py3-none-any.whl` |
| Documented `python -m src.demo_concurrency` walkthrough | Capacity/sold/history 10/9/9; receipt 309, one capacity rejection; final sold/history 10/10 |
| `docker compose --profile test down` | Rehearsal services stopped with volumes preserved |
| `git diff --check` | Passed |

`git ls-files` confirmed that the repository archive includes the
[three-page ER PDF](../ER_diagram.pdf), [conceptual](er-model-conceptual.drawio)
and [logical diagram sources](er-model-source.drawio), `schema.sql`,
`data.sql`, `queries.sql`, `src/`, `tests/`, `pyproject.toml`, `compose.yaml`,
`.env.example`, the README, and the assumptions, fixture, query, demo and
evidence guides. The PDF opened and the conceptual page rendered legibly.
The repository archive is the delivery inventory; the wheel is only a
packaging check.

## T29 — Submission administration

Checked the documented submission target against SPEC §12: **23 November
2026**. The actual submission date is unverified. See the
[submission record](contributions.md#t29-submission-record) for the scope
exception. This documentation-only task changes no executable behavior.
