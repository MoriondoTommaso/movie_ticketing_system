# Movie Ticketing System

**Databases & Big Data, LUISS: Project A, Group 1 (Cip e Ciop)**

| Student | ID |
|---|---|
| Bianca Marino | 321971 |
| Tommaso Moriondo | 316331 |
| Eleonora Raimondo | 321521 |
| Deniz Mehmet Taylan | 321551 |
| Alessandro Torre | 309281 |

We built a small cinema system with a MySQL database and a Python
command-line app. Clients log in, search screenings, buy tickets, see their
past purchases and manage their payment cards. Administrators add screenings,
check the schedule and remaining seats, and look at revenue and occupancy
reports. The central part of the project is the ticket purchase: it runs as a
single transaction that locks the screening row with `SELECT ... FOR UPDATE`.
Because of that lock, two people can never both buy the last seat.

---

## 1. What is in the submission

| File | What it is |
|---|---|
| `ER_diagram.pdf` | Three pages: conceptual ER model, logical design, integrity constraints C1–C9 |
| `schema.sql` | Creates all tables, keys, foreign keys, checks and indexes on an empty database |
| `data.sql` | Synthetic data: movies, genres, languages, theaters, screenings, clients, cards, purchases |
| `demo_shift.sql` | Optional: moves the sample screenings to today's date (see step 2.3) |
| `queries.sql` | The five required SQL queries, Q1–Q5 |
| `src/` | The Python application (one module per responsibility, listed below) |
| `pyproject.toml` | Python version and the two libraries we use |
| `.env.example` | Template for the database connection settings |
| `docs/assumptions.md` | The full list of our design assumptions |
| `docs/last_seat_two_windows.sql` | The last-seat race, step by step, in two SQL sessions |
| `docs/er-model-conceptual.drawio` | The draw.io source of the ER diagram |
| `docs/test-evidence.md` | The results of our last full test run |
| `tests/`, `compose.yaml` | Automated tests (optional, see section 6) |

Inside `src/`:

| Module | Job |
|---|---|
| `main.py` | Entry point: login, then the client or administrator menu |
| `database.py` | Reads the connection settings and opens the MySQL connection |
| `auth.py` | Checks email and password and reads the user's role from the database |
| `client.py` / `admin.py` | The two menus |
| `screenings.py` | Search, schedule view and adding a screening |
| `schedule_rules.py` | Opening hours and overlap rules for new screenings |
| `pricing.py` | Ticket price rules |
| `booking.py` | The purchase transaction and the purchase history |
| `payments.py` | Add, list and deactivate payment methods |
| `analytics.py` | The three administrator reports |
| `demo_concurrency.py` | Automated version of the last-seat race (needs the test database, section 6) |

---

## 2. How to set it up and run it

You need **MySQL 8** (we used TablePlus as in class) and **Python 3.13 or
newer**.

### 2.1 Install the Python part

From the project folder:

```sh
python3.13 -m venv .venv
. .venv/bin/activate              # on Windows: .venv\Scripts\activate
python -m pip install -e .
cp .env.example .env
```

This installs our app together with `mysql-connector-python` and
`python-dotenv`, and creates a `.env` file for the connection settings.

### 2.2 Create and fill the database

In TablePlus (or in the `mysql` client), connect to your MySQL server and run:

```sql
CREATE DATABASE cinema_dev;
```

Then, **inside `cinema_dev` and in this order**, run `schema.sql` (it creates
the tables) and `data.sql` (it fills them). With the `mysql` client this is:

```sh
mysql -u <user> -p cinema_dev < schema.sql
mysql -u <user> -p cinema_dev < data.sql
```

Finally, open `.env` and set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` and
`DB_PASSWORD` to your server, for example `127.0.0.1`, `3306`, `cinema_dev`
and your own MySQL user and password.

### 2.3 Optional: move the sample dates to today

The screenings in `data.sql` have fixed dates, and the app only lets you buy
tickets for screenings in the future. If those dates have already passed, run
`demo_shift.sql` **once, right after `data.sql`**. It moves every sample date
forward to today and leaves prices unchanged. To run it again, reload
`schema.sql` and `data.sql` first.

### 2.4 Start the app

```sh
python -m src.main
```

Demo accounts (synthetic, local only):

| Role | Email | Password |
|---|---|---|
| Client | `client11@example.test` | `DemoClient-2026!` |
| Administrator | `admin@example.test` | `DemoAdmin-2026!` |

---

## 3. Using the app

You type the number of a menu option and press Enter. Screening and purchase
IDs depend on whether you ran `demo_shift.sql`, so always take them from what
the app prints.

### Login

You only enter email and password; **you never choose a role**. After checking
the password, the app reads the role stored in MySQL and opens the matching
menu, so a client cannot reach the administrator functions. Type `0` at the
email prompt to quit. The password is hidden while you type, so use a real
terminal.

### Client menu

```text
1. Manage payment methods
2. Search screenings
3. Buy tickets
4. View purchase history
0. Exit
```

- **Manage payment methods:** list your cards (`201: credit ****0201 (active)`,
  where the first number is the method ID), add one (type, a synthetic card
  number of 13–19 digits, billing address) or deactivate one. We never delete
  a card: if it was used for a purchase, the history still needs it.
- **Search screenings:** every filter is optional and can be combined: part
  of the title, genre, language, date, and a start-time window. Each result
  shows the movie, theater, date and time, language, ticket price, free seats,
  and whether the theater has 3D and enhanced sound. The seat count is only
  indicative; the real check happens when you buy.
- **Buy tickets:** screening ID, quantity, payment method ID (for
  `client11@example.test` the card is `201`). On success you get
  `Purchase <ID>: <n> tickets at EUR <price> each; total EUR <total>.`
- **Purchase history:** your purchases, newest first, with the price you
  actually paid and the masked card.

### Administrator menu

```text
1. Add screening
2. View schedule
3. View remaining capacity
4. View analytics (revenue by movie)
5. View revenue by theater
6. View occupancy by movie
0. Exit
```

- **Add screening:** pick a movie, a theater, one of that movie's languages and
  a start time. Before saving, the app checks that the start is in the future,
  that the whole movie fits between 10:00 and 23:59 on the same day, that it
  doesn't overlap another screening in the same theater (back-to-back is fine),
  and that the language is available for the movie.
- **View schedule / remaining capacity:** every screening, optionally filtered
  by date, with the seats still free.
- **Reports:** revenue and tickets per movie with a minimum-tickets filter (Q3),
  revenue per theater (Q4), and occupancy per movie (Q5; `N/A` means the movie
  has no screenings).

### Error messages you may see

| Message | Meaning |
|---|---|
| `Invalid email or password. Try again.` | Wrong email or password |
| `Database unavailable. Try again or enter 0 to exit.` | MySQL is not running, or the `DB_*` values in `.env` are wrong |
| `Not enough seats available.` | More tickets requested than seats left |
| `Invalid payment method` | The method doesn't exist, belongs to another client, or is deactivated |
| `Screening not found.` / `Screening has already started.` | Wrong ID, or the screening is in the past |
| `Booking is busy. Try again.` | Another purchase was holding the same screening |
| `Screening overlaps an existing screening.` | That theater is already busy at that time |
| `Screenings cannot start before 10:00` / `Screenings must end by 23:59 on the same date` | Outside opening hours |
| `Language is not available for this movie.` | Pick a language from the list shown |
| `Screening must start in the future.` | New screenings can't be in the past |

---

## 4. Design

### ER diagram

`ER_diagram.pdf` has three pages: the conceptual model, the logical
(relational) design derived from it, and the integrity constraints C1–C9 that
the diagram alone can't express. We drew it in draw.io; the source is
`docs/er-model-conceptual.drawio`.

### Our assumptions

The full list is in `docs/assumptions.md`. The ones that matter most:

- There is one cinema. Times are local (Europe/Rome), and opening hours are
  10:00–23:59.
- Screenings in the same theater can't overlap, but they can be back-to-back
  (we don't model cleaning time).
- Price: €15 base, +€5 in a 3D theater, +€3 with enhanced sound. The 20%
  discount applies only if the movie was released **strictly more than** two
  years before the screening date; on the exact second anniversary there is no
  discount.
- We store the unit price and the total in the purchase when it is made, so
  the history and the revenue reports don't change if the price rules change
  later.
- Payment methods are deactivated, never deleted, so old purchases keep their
  reference. There are no refunds or cancellations.
- Accounts are preloaded (no sign-up). Each account is either a client or an
  administrator, and administrators can't buy tickets.

---

## 5. The five queries

All five are in `queries.sql`. They use named parameters like `%(client_id)s`,
which Python fills in through MySQL Connector. Because of that, they are meant
to be run from Python with the values bound, not pasted directly into the
`mysql` client.

| Query | What it answers | Main SQL concepts |
|---|---|---|
| Q1 | Search future screenings by title, genre, language, date and time, with price and free seats | Multi-table joins, filters, `EXISTS` subquery (so a movie with two genres isn't listed twice), ordering |
| Q2 | Purchase history of one client | Joins, parameter for the logged-in client, masked card, ordering |
| Q3 | Revenue and tickets per movie, only movies above a minimum number of tickets | `LEFT JOIN`, `SUM`, `GROUP BY`, `HAVING` |
| Q4 | Revenue and tickets per theater | `LEFT JOIN`, `SUM`, `GROUP BY` |
| Q5 | Occupancy per movie (tickets sold / seats offered) | Subquery per screening, `GROUP BY`, `NULLIF` |

Q2 and Q3 are exactly the parameterized queries the app runs: `list_purchases`
in `src/booking.py` and `revenue_by_movie` in `src/analytics.py`.

To avoid double counting, Q3 and Q4 add up the totals stored in each purchase
instead of recalculating prices. Q5 counts the capacity of each screening only
once, even when that screening has several purchases.

Requirement coverage: multi-table joins (Q1, Q2), filtering and ordering (Q1,
Q2), GROUP BY aggregation (Q3, Q4, Q5), HAVING (Q3), subqueries (Q1 `EXISTS`,
Q5), non-trivial query combining several concepts (Q1, Q5), parameterized query
used in Python (Q2 and Q3, call sites above). Q3, Q4 and Q5 are also the
administrator analytics.

---

## 6. The booking transaction

`book_tickets` in `src/booking.py` uses one connection and one transaction
(InnoDB, `REPEATABLE READ`):

1. `SELECT ... FOR UPDATE` on the screening row, which locks it.
2. Check that the screening is still in the future and that enough seats are
   left.
3. Lock the client's payment method (also `FOR UPDATE`) and check that it is
   theirs and active.
4. `INSERT` the purchase, with the unit price and total.
5. `UPDATE screenings.sold_tickets` by the same quantity.
6. `COMMIT`. If anything goes wrong, `ROLLBACK`, so we never keep a purchase
   without the counter update or the counter update without the purchase.

**Why the lock matters.** Without it, two buyers could both read "9 sold out of
10", both decide there is one seat left, and both write, which would mean 11
tickets in a 10-seat theater. With `FOR UPDATE`, the second buyer waits until
the first one commits. It then reads the updated row (10 sold) and is
rejected.

### Seeing the last-seat race

**In two SQL windows (as in the transactions lectures).** Open
`docs/last_seat_two_windows.sql`. Start from a freshly loaded `cinema_dev`, then
open two sessions (two TablePlus tabs or two `mysql` windows). Screening 101 is
in theater 1, with capacity 10 and 9 tickets sold. Run the statements one at a
time in the order marked SESSION A / SESSION B. You will see session B wait on
the lock and then find no seats left.

### Automated tests (optional)

We also wrote automated tests (`tests/`). They cover the rollback after a
failed write, the last-seat race with two real connections, invalid login,
invalid payment methods, too many seats, and invalid or overlapping
screenings. Our last run is recorded in `docs/test-evidence.md`.

The tests and `python -m src.demo_concurrency` delete and reload their
database every time, so they refuse to run on `cinema_dev`. They need a
second, disposable MySQL server on another port. We ran it in a container
defined in `compose.yaml`. **The application itself only needs the setup in
section 2.**

```sh
python -m pip install -e '.[dev]'
docker compose --profile test up -d --wait test-db
python -m pytest -q
```

---

## 7. Who did what

| Member | Area | Contribution |
|---|---|---|
| Bianca Marino | Rules and docs | The pricing rules, handover documentation, submission administration, and rehearsal coordination. |
| Tommaso Moriondo | Core | Shared design rules, the database connection, ER diagram and schema, screening search, adding screenings, admin schedule, ticket booking (the transaction), rollback, last-seat race, purchase history, the scheduling and payment race tests, the concurrency demo. Led the technical reviews. Co-wrote the README and the presentation. |
| Eleonora Raimondo | Integration | Environment setup, the opening-hours and overlap rules for screenings, the seed data (`data.sql`), the CLI menus that connect everything, end-to-end checks of all CLI journeys and the fresh-install check. Helped on the transaction tests. Co-wrote the README and the presentation. |
| Deniz Mehmet Taylan | Analytics | The three admin reports (revenue by movie, revenue by theater, occupancy by movie) and the five-query file (`queries.sql`). |
| Alessandro Torre | Identity | Login (authentication), managing payment methods, and deactivating a payment method. |

Reviews: Tommaso reviewed Eleonora's, Alessandro's and Deniz's work; Eleonora
reviewed Tommaso's and Bianca's.
