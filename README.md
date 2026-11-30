# Movie Ticketing System

Five-person database project: Python 3.13 CLI and MySQL 8.4, with atomic ticket
purchases, screening management, and SQL reports.

## Planning and collaboration

- [Specification](plan/SPEC.md)
- [Implementation plan](tasks/plan.md)
- [Team assignments and reviews](tasks/assignments.md)
- [Parallel work: start order and shared-file rules](tasks/parallel-work.md)
- [Git workflow and pull request guide](docs/git-workflow.md)
- [Task ledger](tasks/todo.md)
- [GitHub issues](tasks/github-issues.md)

## Local setup and run

From the repository root, use Python 3.13 and Docker Compose:

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
test -f .env || cp .env.example .env
```

Choose a unique `COMPOSE_PROJECT_NAME` and distinct unused `DB_PORT` and
`TEST_DB_PORT` in `.env`. Run all commands from this checkout with the same
settings; exported variables override `.env`. Use a fresh project and volumes
for rehearsal, not a shared test database. Credential changes do not migrate
existing volumes.

```sh
docker compose --profile test up -d --wait --wait-timeout 180 db test-db
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < schema.sql
docker compose exec -T db sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -u"$MYSQL_USER" "$MYSQL_DATABASE"' < data.sql
python -m src.main
```

Import once into an **empty development schema**. The checked-in seed has
fixed screening dates. If those screenings have passed, run `demo_shift.sql`
once, right after `data.sql` and before using the CLI, with the same
`exec -T db` command as above. It moves seed dates forward to today without
changing prices. **Never run it on the test schema.** To shift again, reload
into a fresh schema. See the [demo script](docs/demo-script.md). Local fixture
credentials only:

| Role | Email | Password |
|---|---|---|
| Client | `client11@example.test` | `DemoClient-2026!` |
| Admin | `admin@example.test` | `DemoAdmin-2026!` |

## SQL, transactions, and verification

[Assumptions](docs/assumptions.md) and the [ER diagram](ER_diagram.pdf)
describe the model. Run individual Q1–Q5 statements with MySQL Connector
bindings as described in the [query guide](docs/queries.md), not by importing
`queries.sql` into the shell.

Under `REPEATABLE READ`, booking takes a current locking read of the
screening, then locks the owned payment method. It writes the purchase and
sold counter together and rolls back on failure. Deactivation takes the
same payment lock. Scheduling locks the theater before checking overlaps
with a current read, so an older snapshot cannot admit a conflicting insert.
Search availability is advisory.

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

See [test evidence](docs/test-evidence.md) and the
[contribution record](docs/contributions.md) for handover status.

## Continuous integration

[GitHub Actions CI](.github/workflows/ci.yml) runs on every push and pull request,
and can also be started manually from the Actions tab. It checks:

- Ruff lint and formatting.
- Dependency consistency and wheel packaging.
- The complete pytest suite on Python 3.13 with the pinned MySQL 8.4 services,
  including real database transaction, rollback, and test-isolation checks.

CI uses disposable databases and synthetic credentials from `.env.example`;
no GitHub secrets are required. Each run uploads pytest XML and MySQL diagnostics
as the `test-results` artifact (retained for 14 days).

To check packaging locally, run `python -m pip wheel --no-deps --wheel-dir dist .`.

To block merges on regressions, a repository administrator must enable a branch
ruleset for `main` requiring the **Python 3.13 / MySQL 8.4** status check after
the first CI run. The workflow alone does not enable branch protection.

Use short-lived branches and PRs linked to issues, with acceptance evidence and
the reviewer listed in the assignment plan. Keep issue and ledger status aligned.
Work in parallel lanes once each task's prerequisites are merged. Keep one active
task per person and reserve shared-file edits with the responsible integrator.
Use synthetic data; keep local credentials in ignored `.env` files. Intentional
`docs/` artifacts are tracked; the local assignment PDF is excluded.
