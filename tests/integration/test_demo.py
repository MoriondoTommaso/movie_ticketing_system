import os
import subprocess
import sys
from unittest.mock import Mock

import pytest
from mysql.connector import Error

from src import database, demo_concurrency


def run_demo(environ):
    return subprocess.run(
        [sys.executable, "-m", "src.demo_concurrency"],
        env=environ,
        capture_output=True,
        text=True,
        timeout=40,
        check=False,
    )


def test_demo_refuses_development_port():
    port = database.settings_from_env(target="dev").port
    environ = {**os.environ, "TEST_DB_PORT": str(port)}
    result = run_demo(environ)
    assert result.returncode != 0
    assert "Unsafe test database target" in result.stderr


@pytest.fixture
def demo_database(empty_database, db_connection):
    with db_connection.cursor() as cursor:
        cursor.execute("CREATE TABLE last_seat_demo_marker (id INT PRIMARY KEY)")


def test_demo_is_repeatable(demo_database):
    for _ in range(2):
        result = run_demo(os.environ)
        assert result.returncode == 0, result.stderr
        assert "Capacity 10, sold 9, history 9" in result.stdout
        assert "One purchase, one capacity rejection" in result.stdout
        assert "Final sold 10, history 10" in result.stdout


@pytest.mark.parametrize(
    "identity, grants",
    [
        (("wrong", "demo@localhost"), []),
        (("cinema_test", "wrong@localhost"), []),
        (("cinema_test", "demo@localhost"), [("GRANT ALL ON *.* TO `demo`",)]),
        (("cinema_test", "demo@localhost"), [("GRANT USAGE ON *.* TO `demo`",)]),
        (
            ("cinema_test", "demo@localhost"),
            [(r"GRANT ALL ON `cinema\_test`.* TO `demo` WITH GRANT OPTION",)],
        ),
    ],
)
def test_unsafe_connected_target_never_reaches_ddl(identity, grants):
    cursor = Mock()
    cursor.fetchone.return_value = identity
    cursor.fetchall.return_value = grants
    settings = database.DatabaseSettings("127.0.0.1", 3307, "cinema_test", "demo", "x")
    with pytest.raises(database.ValidationError):
        demo_concurrency._reset(cursor, settings)
    assert all(
        call.args[0] in {"SELECT DATABASE(), CURRENT_USER()", "SHOW GRANTS"}
        for call in cursor.execute.call_args_list
    )


def test_unmarked_database_is_not_reset(probe_table, db_connection):
    with db_connection.cursor() as cursor:
        cursor.execute("INSERT INTO t03_probe VALUES (7)")
    db_connection.commit()
    result = run_demo(os.environ)
    assert result.returncode != 0
    assert "Missing disposable demo marker" in result.stderr
    with db_connection.cursor() as cursor:
        cursor.execute("SELECT * FROM t03_probe")
        assert cursor.fetchall() == [(7,)]


def test_observer_failure_releases_workers_and_allows_rerun(demo_database, monkeypatch):
    original = demo_concurrency._race
    ids = []

    class BrokenObserver:
        def execute(self, statement):
            assert statement == "SHOW FULL PROCESSLIST"
            raise Error("observer unavailable")

    def fail_observer(session, cursor):
        def track_session():
            conn = session()
            ids.append(conn.connection_id)
            return conn

        return original(track_session, BrokenObserver())

    with monkeypatch.context() as fault:
        fault.setattr(demo_concurrency, "_race", fail_observer)
        assert demo_concurrency.main() == 1
    assert len(ids) >= 2
    with database.connect(target="test") as conn, conn.cursor() as cursor:
        cursor.execute("SHOW FULL PROCESSLIST")
        assert not set(ids).intersection(row[0] for row in cursor.fetchall())
    assert demo_concurrency.main() == 0
