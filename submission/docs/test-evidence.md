# Submission verification — 5 December 2026

These checks ran from a standalone copy of the submission with Python 3.13,
the dependencies in `pyproject.toml`, and fresh MySQL 8.4 Compose databases.

| Check | Observed result |
|---|---|
| Import `schema.sql`, then `data.sql`, into the empty development database | Screening 101 starts on 19 December 2026 at 10:00, with 9 tickets sold. |
| Set `@demo_date = CURDATE()` before importing the seed on 5 December | All 12 screenings were in the future, from 6 to 10 December at 10:00. |
| Start the CLI with system time-zone data disabled (`PYTHONTZPATH=''`) | Python loaded Europe/Rome from the installed `tzdata` package and displayed the login prompt on macOS. |
| `python -m pytest -q` on the separate test database | 305 passed, including the default December seed, fixed-date integration tests, rollback and concurrency checks. |
| `python -m src.demo_concurrency` on the marked disposable test database | Two buyers attempted to buy the last seat. One purchase succeeded (receipt 309), one was rejected, and both the sold counter and purchase history ended at 10 tickets. |

See the [setup instructions](../README.md#2-how-to-set-it-up-and-run-it) and
[last-seat demo](../README.md#seeing-the-last-seat-race) for the commands.
