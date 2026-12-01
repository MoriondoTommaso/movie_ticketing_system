# Presentation walkthrough

1. **ER:** Show the movie, theater, screening, client, payment method and
   purchase relationships. Explain the screening's sold counter and why
   purchases retain the original method and captured amounts.
2. **Setup and data:** Start isolated MySQL services. Load `schema.sql` then
   `data.sql` into an empty development schema for the ordinary CLI walkthrough.
   Use only the synthetic accounts documented in [fixtures.md](fixtures.md).
3. **SQL:** Run Q1–Q5 with the bindings in [queries.md](queries.md). Explain
   the search filters, scoped history, captured revenue and screening-grain
   occupancy denominator.
4. **Roles:** Run `python -m src.main`. As client, search and manage synthetic
   payment methods. As admin, create a screening and view schedule and capacity.
5. **Booking:** Buy multiple tickets, verify the receipt and history, and
   check that advisory capacity decreases by the purchased quantity.
6. **Contention:** Run the isolated command below and explain its observed
   ordering and committed result.
7. **Analytics:** Show movie revenue, theater revenue and weighted occupancy.
   Reconcile the CLI purchase against the reports in the development database.

## Run the last-seat demo

### Prepare dates for a live CLI rehearsal

The checked-in seed is anchored to `2026-11-23`; automated checks and the
last-seat command deliberately keep that date.

**Quick option:** if the seeded screenings have passed, load `schema.sql` and
`data.sql` into an empty development schema, then run `demo_shift.sql` once
before any CLI activity:

```sh
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < demo_shift.sql
```

In one transaction, it moves release dates, screening starts and purchase
times forward by the number of days between `2026-11-23` and today. Prices
are unchanged. Use only the `db` service. **Never run it against `test-db`
or any `TEST_DB_*` schema**, because the tests and last-seat demo depend on
the fixed dates. Running it twice shifts the data again, so reload into a
fresh schema instead.

**Separate-seed option:** for `python -m src.main`,
choose an anchor `D` on or after today's date in Europe/Rome, and prepare a
separate seed file for an empty rehearsal development schema. Apply the
one-pass mapping in [fixtures.md](fixtures.md#loading-and-repeating-the-demo):
shift recent releases and purchase dates to `D`, old releases to three
calendar years before `D`, and screenings to `D+1` through `D+5`. Preserve
IDs, times, quantities and amounts; record `D` in the copy. In the README
load command, use the rehearsal copy instead of `data.sql`. Don't change
the checked-in seed or reuse an existing schema.

### Proposed explanation assignments

Each member should rehearse one topic outside their primary responsibility
and confirm their assignment before the presentation:

| Member | Cross-lane explanation |
|---|---|
| Tommaso | Weighted occupancy and the screening-grain denominator |
| Eleonora | Captured prices and the anniversary discount boundary |
| Alessandro | Screening overlap and the theater-lock/current-read sequence |
| Deniz | Payment ownership and deactivation versus booking |
| Bianca | Last-seat transaction ordering and reconciliation |

### Isolated contention command

**This command drops all base tables except the demo marker in the configured
test schema and reloads the synthetic fixtures.** Use a disposable Compose
project and unused ports.
Do not point it at valuable data, tunnel to a shared server, or run it alongside
tests using the same database. No development connection is opened.

From the repository root with dependencies installed, confirm both ports are
unused (or replace them with two distinct unused ports). The subshell keeps
these settings from overriding your regular `.env` after the demo:

```sh
(
set -e
set -a
. ./.env.example
set +a
export DB_PORT=26006 TEST_DB_PORT=26007
# Choose unused ports and a new project name for each independent rehearsal.
export DEMO_PROJECT=cinema-demo-$(date -u +%Y%m%d%H%M%S)-$$
docker compose -p "$DEMO_PROJECT" --env-file .env.example --profile test up -d --wait test-db
docker compose -p "$DEMO_PROJECT" --env-file .env.example exec -T test-db \
  sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' <<'SQL'
CREATE TABLE IF NOT EXISTS last_seat_demo_marker (id INT PRIMARY KEY);
SQL
python -m src.demo_concurrency
docker compose -p "$DEMO_PROJECT" --env-file .env.example --profile test down
)
```

Reusing a project name intentionally reuses its saved storage, even if you
change ports. While the service is up, the command can be repeated; each run
resets the fixture but preserves the marker table. Create that marker only in a dedicated,
disposable demo schema. The command refuses unmarked databases, nonlocal or
development-equivalent settings, and unexpected schema, account or grant scope.
A nonzero exit means
the invariant or demo setup failed.

Expected output:

```text
Capacity 10, sold 9, history 9
One purchase, one capacity rejection (receipt 309)
Final sold 10, history 10
```

The first client pauses after its locking read of the screening. An observer
sees the second session execute the locking query, then releases the first
client; this observes overlapping statements, not a measured InnoDB wait edge.
Booking locks the screening before the payment method, writes the purchase and
counter together, and commits. The second client's current read then sees 10
sold, rejects capacity, and rolls back without inserting a purchase. The
observer verifies the two original purchases and exactly one new purchase.
