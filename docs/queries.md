# Running the five submission queries

Load `schema.sql` and then `data.sql` into an empty, isolated MySQL 8.4
database. Run each section of `queries.sql` separately using MySQL Connector
for Python. The `%(name)s` placeholders are connector parameters, not MySQL
shell variables. Do not import the whole artifact with the `mysql` CLI.

Use `cursor.execute(statement, params)` and `cursor.fetchall()`. Pass a
dictionary keyed by the names below, or omit `params` for Q4 and Q5.
Dictionary key order does not matter; the table lists first occurrence in
the statement. Supply all named keys, including optional keys set to `None`.

| Query | Parameters and Python types | SQL concepts | Result order |
|---|---|---|---|
| Q1 Screening search | `now_local`: naive `datetime` in Europe/Rome; `title_pattern`: `str` or `None`; `genre_id`, `language_id`: positive `int` or `None`; `screening_date`: `date` or `None`; `time_from`, `time_to`: naive `time` or `None` | Multiple joins, bound filters, `EXISTS` to avoid duplicate genre matches, computed price | Start time, then screening ID ascending |
| Q2 Purchase history | `client_id`: positive `int` from the verified client principal | Multiple joins, bound client filter, masked payment suffix, captured amounts | Purchase time, then purchase ID descending |
| Q3 Movie revenue | `minimum_tickets`: nonnegative `int`; bind `0` for the default | Left joins, `SUM`, `GROUP BY`, inclusive `HAVING` | Revenue descending, then movie ID ascending |
| Q4 Theater revenue | None | Left joins, `SUM`, `GROUP BY` | Revenue descending, then theater ID ascending |
| Q5 Movie occupancy | None | Left joins, screening-grain purchase subquery, `GROUP BY`, weighted ratio with `NULLIF` | Movie ID ascending |

For Q1, escape `!`, `%`, and `_` as `!!`, `!%`, and `!_` before surrounding
a literal title substring with `%`. Time bounds are inclusive; starts must
be strictly after `now_local`. Availability is advisory, not a seat hold.
The raw SQL does not authenticate callers: the application verifies the
principal before using Q1/Q2 and restricts analytics to administrators.

Q3/Q4 sum captured purchase totals rather than recalculating prices. Q5
counts each screening's capacity once and returns `NULL` (displayed as N/A)
when no seats were offered; scheduled movies with no sales return `0.00`.

With the repository's isolated test MySQL settings configured, run:

```sh
python -m pytest tests/integration/test_queries.py -q
```

The suite executes the actual five sections with bound values and compares
them to service results and the independent arithmetic in `docs/fixtures.md`.
