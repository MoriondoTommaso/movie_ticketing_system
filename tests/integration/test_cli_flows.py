from datetime import UTC, datetime
from functools import partial

import pytest
from mysql.connector import Error

from src import admin, client, main
from src.auth import Principal


def clock():
    return datetime(2026, 11, 23, 8, tzinfo=UTC)


@pytest.fixture
def cli(seeded_database, db_factory, monkeypatch, capsys):
    for module, names in (
        (main, "authenticate"),
        (
            client,
            "list_methods add_method deactivate_method list_genres list_languages "
            "search_screenings book_tickets list_purchases",
        ),
        (
            admin,
            "list_movies list_theaters list_languages create_screening list_schedule "
            "list_capacity revenue_by_movie revenue_by_theater occupancy_by_movie",
        ),
    ):
        for name in names.split():
            kwargs = {"connect": db_factory}
            if name in {"search_screenings", "book_tickets", "create_screening"}:
                kwargs["clock"] = clock
            monkeypatch.setattr(module, name, partial(getattr(module, name), **kwargs))

    def run(role, *answers, passwords=None):
        responses = iter(answers)
        secrets = iter(
            passwords or ["DemoAdmin-2026!" if role == "admin" else "DemoClient-2026!"]
        )
        email = "admin@example.test" if role == "admin" else "client11@example.test"
        inputs = iter((email, *responses))

        def read(_):
            try:
                return next(inputs)
            except StopIteration:
                raise EOFError from None

        monkeypatch.setattr("builtins.input", read)
        monkeypatch.setattr(main, "getpass", lambda _: next(secrets))
        main.main()
        assert list(inputs) == []
        assert list(secrets) == []
        captured = capsys.readouterr()
        assert captured.err == ""
        return captured.out

    return run


def test_client_books_and_views_captured_history(cli):
    output = cli("client", "3", "107", "2", "201", "4", "0")
    assert "Purchase 309: 2 tickets at EUR 14.40 each; total EUR 28.80." in output
    assert "Screening 107: Fixture Movie 4" in output
    assert "total EUR 28.80 | Payment ****0201" in output
    assert output.endswith("Goodbye.\n")


def test_purchase_reconciles_all_cli_views(cli, db_factory):
    def views():
        search = cli("client", "2", "Movie 4", "", "", "", "", "", "0")
        capacity = cli("admin", "3", "2026-11-25", "0")
        reports = cli("admin", "4", "", "5", "6", "0")
        history = cli("client", "4", "0")
        return search, capacity, reports, history

    def check(snapshot, seats, movie, theater, occupancy):
        search, capacity, reports, _ = snapshot
        for output in (search, capacity):
            (line,) = [line for line in output.splitlines() if line.startswith("107: ")]
            assert f"| {seats} seats (advisory)" in line
        for line in (movie, theater, occupancy):
            assert line in reports.splitlines()

    before = views()
    check(
        before,
        27,
        "Fixture Movie 4 | 3 tickets | EUR 43.20",
        "Theater 3 | 34 tickets | EUR 601.20",
        "Fixture Movie 4 | 3/40 seats | 7.50%",
    )
    assert "Purchase 309:" in cli("client", "3", "107", "2", "201", "0")
    after = views()
    check(
        after,
        25,
        "Fixture Movie 4 | 5 tickets | EUR 72.00",
        "Theater 3 | 36 tickets | EUR 630.00",
        "Fixture Movie 4 | 5/40 seats | 12.50%",
    )
    assert after[3].count("Purchase 309 (") == 1
    assert "total EUR 28.80 | Payment ****0201" in after[3]

    def stored_booking():
        with db_factory() as conn, conn.cursor() as cursor:
            cursor.execute("SELECT sold_tickets FROM screenings WHERE screening_id=107")
            counter = cursor.fetchone()
            cursor.execute("SELECT * FROM purchases ORDER BY purchase_id")
            return counter, cursor.fetchall()

    persisted = stored_booking()

    def reject(quantity, method, message):
        output = cli("client", "3", "107", quantity, method, "0")
        assert output.splitlines() == ["Client menu", message, "Goodbye."]
        assert stored_booking() == persisted

    reject("0", "201", "Ticket quantity must be a positive integer.")
    reject("26", "201", "Not enough seats available.")
    reject("1", "203", "Invalid payment method")
    reject("1", "202", "Invalid payment method")
    assert "Invalid payment method" in cli("client", "1", "3", "203", "0", "0")
    assert "Payment method is inactive." in cli("client", "1", "3", "201", "0", "0")
    reject("1", "201", "Invalid payment method")
    assert views() == after
    with db_factory() as conn, conn.cursor() as cursor:
        cursor.execute(
            "SELECT screening_id FROM screenings WHERE screening_id=107 FOR UPDATE NOWAIT"
        )
        assert cursor.fetchone() == (107,)
        cursor.execute(
            "SELECT payment_method_id FROM payment_methods "
            "WHERE payment_method_id IN (201, 203) ORDER BY payment_method_id FOR UPDATE NOWAIT"
        )
        assert cursor.fetchall() == [(201,), (203,)]


def test_admin_recovers_from_invalid_schedule_and_views_created_screening(cli):
    output = cli(
        "admin",
        "?",
        "1",
        "1",
        "1",
        "2",
        "bad-date",
        "1",
        "1",
        "1",
        "2",
        "2026-12-01 10:00",
        "1",
        "1",
        "1",
        "2",
        "2026-12-01 10:30",
        "2",
        "2026-12-01",
        "0",
    )
    assert "Invalid choice." in output
    assert "Use YYYY-MM-DD HH:MM for the start." in output
    assert "Screening 113 added." in output
    assert "Screening overlaps an existing screening." in output
    assert "113: Fixture Movie 1 | Theater 1 | 2026-12-01 10:00" in output
    assert "114:" not in output


def test_client_login_retry_payment_management_and_eof(cli):
    output = cli(
        "client",
        "client11@example.test",
        "?",
        "1",
        "2",
        "cash",
        "2",
        "credit",
        "0000000000000999",
        "Fixture address",
        "1",
        passwords=["incorrect", "DemoClient-2026!"],
    )
    assert "Invalid email or password. Try again." in output
    assert "Invalid choice." in output
    assert "Payment type must be credit or debit." in output
    assert "Added payment method:" in output
    assert output.count("credit ****0999 (active)") == 2
    assert "0000000000000999" not in output
    assert output.endswith("Goodbye.\n")


def test_cli_database_failure_and_service_role_denial(cli, monkeypatch, capsys):
    def offline():
        raise Error("private connector detail")

    with monkeypatch.context() as fault:
        fault.setattr(
            client, "book_tickets", partial(client.book_tickets, connect=offline)
        )
        output = cli("client", "3", "107", "1", "201", "4", "0")
    assert "Booking could not be confirmed. Check before trying again." in output
    assert "Purchase 301 (" in output
    assert "private connector detail" not in output
    assert "Purchase 309" not in output

    choices = iter(("5", "0"))
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    admin.run(Principal(11, "admin"))
    assert capsys.readouterr().out.splitlines() == [
        "Administrator menu",
        "Access denied.",
    ]
