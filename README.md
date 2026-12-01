# Movie Ticketing System

Five-person database project: Python 3.13 CLI and MySQL 8, with atomic ticket
purchases, screening management, and SQL reports.

## Local setup and run

### 1. Install

This creates a Python 3.13 environment, installs the project and its
dependencies (including `mysql-connector-python`), and creates your `.env`
settings file. Run it from the repository root:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
test -f .env || cp .env.example .env
```

### 2. Create and populate the database

This creates the `cinema_dev` database, its tables (`schema.sql`) and the
sample data (`data.sql`), either on your own MySQL server or in Docker.

**Option A (as in class): MySQL installed on your laptop.** On your own MySQL 8
server, using TablePlus or the `mysql` command, run `CREATE DATABASE cinema_dev;`.
Then run `schema.sql` (creates the tables) and `data.sql` (fills them) in that
database, in this order. Optionally run `demo_shift.sql` right after `data.sql`
(see below). With the `mysql` command:

```sh
mysql -u <user> -p cinema_dev < schema.sql
mysql -u <user> -p cinema_dev < data.sql
mysql -u <user> -p cinema_dev < demo_shift.sql   # optional, see below
```

Then set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and `DB_PASSWORD` in `.env`
to that server (for example `127.0.0.1`, `3306`, `cinema_dev`, and your MySQL
user and password).

**Option B: Docker.** Choose a unique `COMPOSE_PROJECT_NAME` and distinct unused `DB_PORT` and
`TEST_DB_PORT` in `.env`. Run all commands from this checkout with the same
settings; exported variables override `.env`. Use a fresh project and volumes
for rehearsal, not a shared test database. Credential changes do not migrate
existing volumes.

```sh
docker compose --profile test up -d --wait --wait-timeout 180 db test-db
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < schema.sql
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < data.sql
```

With Docker, run `demo_shift.sql` (if needed) with the same `exec -T db`
command as above.

**Both options:** import once into an **empty development schema**. The
checked-in seed has fixed screening dates. If those screenings have passed, run
`demo_shift.sql` once, right after `data.sql` and before using the CLI. It moves
seed dates forward to today without changing prices. **Never run it on the test
schema.** To shift again, reload into a fresh schema. See the
[demo script](docs/demo-script.md).

### 3. Run the application

This starts the command-line menu, which connects to the database set by the
`DB_*` values in `.env`:

```sh
python -m src.main
```

Local fixture credentials only:

| Role | Email | Password |
|---|---|---|
| Client | `client11@example.test` | `DemoClient-2026!` |
| Admin | `admin@example.test` | `DemoAdmin-2026!` |

## Tests and checks

The automated tests use a separate, disposable test database (`TEST_DB_*` in
`.env`), which the Docker setup provides.

```sh
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m pip check
docker compose --profile test down
```

Normal shutdown preserves volumes. Tests reset only their guarded disposable
`TEST_DB_*` schema. For a destructive demonstration reset, use the separate
marked target in the [demo script](docs/demo-script.md); do not use
`docker compose down -v` on a project containing development data.
See [test evidence](docs/test-evidence.md).

## Design assumptions

Full list: [docs/assumptions.md](docs/assumptions.md).

- One cinema; screening times are local `Europe/Rome` time, opening 10:00–23:59.
- Screenings in a theater cannot overlap, but back-to-back screenings are allowed
  (no cleaning gap).
- Price: €15, +€5 for 3D, +€3 for enhanced sound; −20% only strictly after the
  second anniversary of the movie's release.
- The unit price and total are stored at purchase time, so history and revenue
  never change when rules change.
- Payment methods are deactivated, never deleted; old purchases keep their
  reference. No refunds or cancellations.
- Preloaded accounts only (no registration); each account is either a client or
  an administrator, and admins cannot buy tickets.

## Booking transaction

`book_tickets` in [src/booking.py](src/booking.py) runs one transaction
(`REPEATABLE READ`):

1. Lock the screening row with `SELECT ... FOR UPDATE`.
2. Check that the screening is in the future and enough seats are left.
3. Lock the client's active payment method (also `FOR UPDATE`).
4. Insert the purchase with the captured unit price and total.
5. Update `screenings.sold_tickets` by the same quantity.
6. Commit; on any error, roll back so neither write is kept.

Proof: `test_failed_write_rolls_back_and_releases_locks` in
`tests/integration/test_booking_failures.py` fails after each write and checks
nothing was kept; `test_last_seat_contention` in
`tests/concurrency/test_last_seat.py` races two buyers for the last seat and
checks exactly one wins. Deactivation takes the same payment lock, and
scheduling locks the theater before checking overlaps.

## The five queries

All five are in [queries.sql](queries.sql), with bound parameters
(see the [query guide](docs/queries.md); run them with MySQL Connector
bindings, not by importing the file into the shell).

| Query | What it does |
|---|---|
| Q1 | Search future screenings by title, genre, language, date and time, with price and free seats |
| Q2 | Purchase history of one client, with masked card number and captured prices |
| Q3 | Revenue and tickets sold per movie, with a minimum-tickets filter (`HAVING`) |
| Q4 | Revenue and tickets sold per theater |
| Q5 | Occupancy percentage per movie (tickets sold / seats offered) |

Q2 and Q3 are exactly the parameterized queries the app runs:
`list_purchases` in [src/booking.py](src/booking.py) and `revenue_by_movie` in
[src/analytics.py](src/analytics.py).

## Concurrency demo

- **Python:** `python -m src.demo_concurrency` runs two buyers at once for the
  last seat on a disposable test database and prints that one booking succeeds
  and one is rejected. It resets the test schema, so follow the isolated
  command in the [demo script](docs/demo-script.md).
- **Two SQL windows:** [docs/last_seat_two_windows.sql](docs/last_seat_two_windows.sql)
  shows the same race by hand. Load `schema.sql` and `data.sql` into a fresh
  `cinema_dev`, open two sessions (two TablePlus tabs or two `mysql` windows), and run the statements one at a time
  in the order marked SESSION A / SESSION B.

## ER diagram

[ER_diagram.pdf](ER_diagram.pdf), drawn from the draw.io source
[docs/er-model-conceptual.drawio](docs/er-model-conceptual.drawio). It has three
pages: the conceptual ER model, the logical design, and integrity constraints
C1–C9.

## Team contributions

The division of work follows the task plan in
[tasks/assignments.md](tasks/assignments.md).

| Member | Area | Contribution |
|---|---|---|
| Tommaso | Core | Shared design rules, the database connection, ER diagram and schema, screening search, adding screenings, admin schedule, ticket booking (the transaction), rollback, last-seat race, purchase history, the scheduling and payment race tests, the concurrency demo. Led the technical reviews and reviewed Alessandro's, Eleonora's and Deniz's work. Co-wrote the README and the presentation. |
| Eleonora | Integration | Environment setup, the opening-hours/overlap rules for screenings, the seed data (data.sql), the CLI menus that connect everything, end-to-end checks of all CLI journeys and the fresh-install check. Reviewed Tommaso's and Bianca's work and helped on the transaction tests. Co-wrote the README and the presentation. |
| Alessandro | Identity | Login (authentication), managing payment methods, and deactivating a payment method. |
| Deniz | Analytics | The three admin reports (revenue by movie, revenue by theater, occupancy by movie) and the five-query file (queries.sql). |
| Bianca | Rules and docs | The pricing rules (€15, +€5 3D, +€3 enhanced sound, −20% for older releases), handover documentation, submission administration, and rehearsal coordination. |

Reviews: Tommaso reviewed Eleonora, Alessandro and Deniz; Eleonora reviewed Tommaso and Bianca.

## Continuous integration

[GitHub Actions CI](.github/workflows/ci.yml) runs on every push and pull request,
and can also be started manually from the Actions tab. It checks:

- Ruff lint and formatting.
- Dependency consistency and wheel packaging.
- The complete pytest suite on Python 3.13 with the pinned MySQL 8.4 services,
  including real database transaction, rollback, and test-isolation checks.

CI uses disposable databases and synthetic credentials from `.env.example`;
no GitHub secrets are required. Each run uploads pytest XML and MySQL diagnostics
as the `test-results` artifact (retained for 14 days). To check packaging
locally, run `python -m pip wheel --no-deps --wheel-dir dist .`.

## Planning and collaboration

- [Specification](plan/SPEC.md)
- [Implementation plan](tasks/plan.md)
- [Team assignments and reviews](tasks/assignments.md)
- [Parallel work: start order and shared-file rules](tasks/parallel-work.md)
- [Git workflow and pull request guide](docs/git-workflow.md)
- [Task ledger](tasks/todo.md)
- [GitHub issues](tasks/github-issues.md)
- [Contribution record](docs/contributions.md)
