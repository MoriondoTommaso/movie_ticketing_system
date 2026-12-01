# Movie Ticketing System

Five-person database project: Python 3.13 CLI and MySQL 8, with atomic ticket
purchases, screening management, and SQL reports.

## Project structure

```text
movie_ticketing_system/
├── ER_diagram.pdf                 ER diagram: conceptual model, logical design, constraints
├── schema.sql                     creates all tables and constraints
├── data.sql                       sample data: movies, theaters, screenings, accounts
├── queries.sql                    the five required SQL queries (Q1–Q5)
├── demo_shift.sql                 optional: moves sample screening dates to today
├── src/                           Python application
│   ├── main.py                    entry point: login, then client or admin menu
│   ├── database.py                MySQL connection settings and errors
│   ├── client.py                  client menu
│   ├── admin.py                   administrator menu
│   ├── auth.py                    login and password checks
│   ├── payments.py                add, list and deactivate payment methods
│   ├── screenings.py              search, schedule and adding screenings
│   ├── schedule_rules.py          opening hours and overlap rules
│   ├── booking.py                 ticket purchase transaction and purchase history
│   ├── pricing.py                 ticket price rules
│   ├── analytics.py               the three admin reports
│   └── demo_concurrency.py        last-seat race demonstration
├── tests/                         automated tests (unit, integration, concurrency)
├── docs/
│   └── last_seat_two_windows.sql  last-seat race by hand, in two SQL sessions
└── README.md                      this file
```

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
schema.** To shift again, reload into a fresh schema.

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

## How to use the app

Everything happens in the terminal: type the number of a menu option and press
Enter. IDs and dates in the sample data depend on whether you ran
`demo_shift.sql`, so always take them from the app's own output.

### Log in

```text
Email (0 to exit): client11@example.test
Password:
```

- Use one of the demo accounts above. The password is not shown while you type,
  so run the app in a real terminal.
- You do not choose a role: the app reads it from the database and opens the
  client menu or the administrator menu.
- Type `0` at the email prompt to exit. Choosing `0. Exit` in a menu also ends
  the program (it prints `Goodbye.`); run `python -m src.main` again to log in
  as someone else.

### Client menu

```text
Client menu
1. Manage payment methods
2. Search screenings
3. Buy tickets
4. View purchase history
0. Exit
Choice:
```

**1. Manage payment methods** opens a submenu:

```text
1. List methods
2. Add method
3. Deactivate method
0. Back
Choice:
```

- **1. List methods** shows each card as `201: credit ****0201 (active)`. The
  first number is the payment method ID.
- **2. Add method** asks `Payment type (credit/debit):`, then
  `Synthetic card number (never enter a real card):` (13–19 digits; spaces and
  hyphens are ignored), then `Billing address:`. It prints the new method and
  its ID.
- **3. Deactivate method** asks `Method ID to permanently deactivate:`. The
  method stays in your purchase history but can no longer be used, and it
  cannot be reactivated.
- **0. Back** returns to the client menu.

**2. Search screenings** asks for filters. Press Enter to skip any of them:

- `Title substring (optional):` part of the movie title.
- The app lists the genres with their IDs, then asks `Genre ID (optional):`.
- The app lists the languages with their IDs, then asks `Language ID (optional):`.
- `Date YYYY-MM-DD (optional):` the screening date.
- `From HH:MM (optional):` and `To HH:MM (optional):` a start-time window.

Only future screenings are shown, one per line:

```text
<screening ID>: <title> | Theater <n> | <YYYY-MM-DD HH:MM> | <language> | EUR <price> | <n> seats (advisory) | 3D: yes/no | Enhanced sound: yes/no
```

The first number is the screening ID you need to buy tickets. "Advisory" means
the seat count can change before you buy; the purchase checks it again.

**3. Buy tickets** asks `Screening ID:`, `Ticket quantity:` and
`Payment method ID:`. Use a screening ID from the search and one of your own
active payment methods (for `client11@example.test` that is `201`). On success
it prints `Purchase <ID>: <n> tickets at EUR <price> each; total EUR <total>.`

**4. View purchase history** lists your purchases, newest first, with the
screening, the price paid at the time of purchase and the masked card number.

**0. Exit** ends the program.

### Administrator menu

```text
Administrator menu
1. Add screening
2. View schedule
3. View remaining capacity
4. View analytics (revenue by movie)
5. View revenue by theater
6. View occupancy by movie
0. Exit
Choice:
```

**1. Add screening** lists the movies and asks `Movie ID:`, lists the theaters
with their seats and asks `Theater ID:`, lists the languages available for that
movie and asks `Language ID:`, then asks `Start YYYY-MM-DD HH:MM:`. The app
checks that:

- the start is in the future;
- the screening starts at 10:00 or later and ends (start + movie runtime) by
  23:59 on the same day;
- it does not overlap another screening in the same theater (back-to-back is
  allowed);
- the language is available for that movie.

On success it prints `Screening <ID> added.`

**2. View schedule** and **3. View remaining capacity** both ask
`Date YYYY-MM-DD (optional):` (Enter shows every date) and list all screenings,
past ones included, with the seats still free. They show the same list under a
different heading.

**4. View analytics (revenue by movie)** asks `Minimum tickets (blank for 0):`
and shows tickets sold and revenue per movie, highest revenue first (Q3).

**5. View revenue by theater** shows tickets sold and revenue per theater (Q4).

**6. View occupancy by movie** shows tickets sold out of seats offered and the
occupancy percentage per movie (Q5); `N/A` means the movie has no screenings.

**0. Exit** ends the program.

### Example sessions

Values in `<angle brackets>` come from your own output.

Client: search, buy 2 tickets, then check the history.

```text
Email (0 to exit): client11@example.test
Password:
Client menu
...
Choice: 2
Title substring (optional):            (Enter on every filter shows all future screenings)
...
<S>: <title> | Theater <n> | <date time> | <language> | EUR <price> | <n> seats (advisory) | ...
...
Choice: 3
Screening ID: <S>
Ticket quantity: 2
Payment method ID: 201
Purchase <P>: 2 tickets at EUR <price> each; total EUR <total>.
...
Choice: 4
Purchase <P> (<now>) | Screening <S>: <title> | ... | 2 tickets at EUR <price> each; total EUR <total> | Payment ****0201
...
Choice: 0
Goodbye.
```

Administrator: add a screening, then find it in the schedule.

```text
Email (0 to exit): admin@example.test
Password:
Administrator menu
...
Choice: 1
<movie list>
Movie ID: <M>
<theater list>
Theater ID: <T>
<languages of movie M>
Language ID: <L>
Start YYYY-MM-DD HH:MM: <a future date> 15:00
Screening <N> added.
...
Choice: 2
Date YYYY-MM-DD (optional): <same date>
Schedule
<N>: <title> | Theater <T> | <date> 15:00 | <language> | <capacity> seats (advisory)
...
Choice: 0
Goodbye.
```

### Common error messages

| Message | Meaning |
|---|---|
| `Invalid email or password. Try again.` | The email or password is wrong. |
| `Database unavailable. Try again or enter 0 to exit.` | MySQL is not running, or the `DB_*` settings in `.env` are wrong. |
| `Not enough seats available.` | You asked for more tickets than the seats left. |
| `Invalid payment method` | The payment method ID does not exist, belongs to another client, or is deactivated. |
| `Screening not found.` | No screening has that ID. |
| `Screening has already started.` | You can only buy tickets for future screenings. |
| `Booking is busy. Try again.` | Another purchase was holding the same screening; try again. |
| `Screening overlaps an existing screening.` | The theater already has a screening at that time. |
| `Screenings cannot start before 10:00` / `Screenings must end by 23:59 on the same date` | The screening is outside opening hours. |
| `Language is not available for this movie.` | Choose a language from the list shown for that movie. |
| `Screening must start in the future.` | New screenings cannot be in the past. |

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
`TEST_DB_*` schema. Do not use `docker compose down -v` on a project containing
development data: it deletes the volumes.

## Design assumptions

Full list: `docs/assumptions.md`.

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

All five are in [queries.sql](queries.sql). They use named parameters such as
`%(client_id)s`, which Python fills in through MySQL Connector, so run them from
Python with those values bound, not by importing the file into the shell.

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
  last seat and prints that one booking succeeds and one is rejected. It uses
  only the separate test database (`TEST_DB_*` in `.env`), which it wipes and
  reloads, so it never touches `cinema_dev`. With the Docker test database
  running, mark it as disposable once, then run the demo:

  ```sh
  docker compose exec -T test-db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE" -e "CREATE TABLE IF NOT EXISTS last_seat_demo_marker (id INT PRIMARY KEY)"'
  python -m src.demo_concurrency
  ```

- **Two SQL windows:** `docs/last_seat_two_windows.sql` shows the same race by hand. Load `schema.sql` and `data.sql` into a fresh
  `cinema_dev`, open two sessions (two TablePlus tabs or two `mysql` windows), and run the statements one at a time
  in the order marked SESSION A / SESSION B.

## ER diagram

[ER_diagram.pdf](ER_diagram.pdf), drawn from the draw.io source
`docs/er-model-conceptual.drawio`. It has three
pages: the conceptual ER model, the logical design, and integrity constraints
C1–C9.

## Team contributions

The division of work follows the team's original task plan.

| Member | Area | Contribution |
|---|---|---|
| Tommaso | Core | Shared design rules, the database connection, ER diagram and schema, screening search, adding screenings, admin schedule, ticket booking (the transaction), rollback, last-seat race, purchase history, the scheduling and payment race tests, the concurrency demo. Led the technical reviews and reviewed Alessandro's, Eleonora's and Deniz's work. Co-wrote the README and the presentation. |
| Eleonora | Integration | Environment setup, the opening-hours/overlap rules for screenings, the seed data (data.sql), the CLI menus that connect everything, end-to-end checks of all CLI journeys and the fresh-install check. Reviewed Tommaso's and Bianca's work and helped on the transaction tests. Co-wrote the README and the presentation. |
| Alessandro | Identity | Login (authentication), managing payment methods, and deactivating a payment method. |
| Deniz | Analytics | The three admin reports (revenue by movie, revenue by theater, occupancy by movie) and the five-query file (queries.sql). |
| Bianca | Rules and docs | The pricing rules (€15, +€5 3D, +€3 enhanced sound, −20% for older releases), handover documentation, submission administration, and rehearsal coordination. |

Reviews: Tommaso reviewed Eleonora, Alessandro and Deniz; Eleonora reviewed Tommaso and Bianca.
