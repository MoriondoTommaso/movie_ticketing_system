"""Repeatable last-seat demonstration on a disposable local test database."""

import sys
from concurrent.futures import Future
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from threading import Event, Thread
from time import monotonic

from mysql.connector import Error, connect, errorcode

from src import booking, database
from src.auth import Principal
from src.database import CapacityError, CinemaError, ValidationError


def _test_target():
    dev = database.settings_from_env(target="dev")
    test = database.settings_from_env(target="test")
    name = test.name.casefold()
    if (
        test.host not in ("localhost", "127.0.0.1", "::1")
        or test.port == dev.port
        or name == dev.name.casefold()
        or test.user.casefold() in ("root", dev.user.casefold())
        or test.password == dev.password
        or not (name.startswith("test_") or name.endswith("_test"))
    ):
        raise ValidationError("Unsafe test database target")
    return test


def _reset(cursor, settings):
    cursor.execute("SELECT DATABASE(), CURRENT_USER()")
    name, user = cursor.fetchone()
    if name != settings.name or user.rsplit("@", 1)[0] != settings.user:
        raise ValidationError("Unexpected test database identity")
    cursor.execute("SHOW GRANTS")
    scope = " ON `" + settings.name.replace("_", r"\_") + "`.*"
    grants = [row[0] for row in cursor.fetchall()]
    privileges = [grant.split(" TO ", 1)[0] for grant in grants]
    if (
        not any(privilege.endswith(scope) for privilege in privileges)
        or any("WITH GRANT OPTION" in grant for grant in grants)
        or any(
            privilege != "GRANT USAGE ON *.*" and not privilege.endswith(scope)
            for privilege in privileges
        )
    ):
        raise ValidationError("Unsafe test database grants")
    root = Path(__file__).resolve().parents[1]
    artifacts = [(root / name).read_text() for name in ("schema.sql", "data.sql")]
    cursor.execute(
        "SELECT TABLE_NAME FROM information_schema.tables "
        "WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'",
        (settings.name,),
    )
    tables = cursor.fetchall()
    if ("last_seat_demo_marker",) not in tables:
        raise ValidationError("Missing disposable demo marker")
    cursor.execute("SET FOREIGN_KEY_CHECKS=0")
    try:
        for (table,) in tables:
            if table == "last_seat_demo_marker":
                continue
            quoted = table.replace("`", "``")
            cursor.execute(f"DROP TABLE `{settings.name}`.`{quoted}`")
    finally:
        cursor.execute("SET FOREIGN_KEY_CHECKS=1")
    for artifact in artifacts:
        cursor.execute(artifact)
        while cursor.nextset():
            pass


def _state(cursor):
    cursor.execute(
        "SELECT t.capacity, s.sold_tickets FROM screenings s "
        "JOIN theaters t USING (theater_id) WHERE s.screening_id=101"
    )
    counts = cursor.fetchone()
    cursor.execute(
        "SELECT purchase_id, client_id, payment_method_id, quantity FROM purchases "
        "WHERE screening_id=101 ORDER BY purchase_id"
    )
    return counts, cursor.fetchall()


def _race(session, cursor):
    held, release, connected = Event(), Event(), Event()
    workers = []
    now = datetime(2026, 11, 23, 8, tzinfo=UTC)

    def start(user, method, first=False):
        result, session_ids = Future(), []

        def clock():
            if first:
                held.set()
                if not release.wait(10):
                    raise RuntimeError("Booking lock holder timed out")
            return now

        def run():
            try:
                with session() as conn:
                    session_ids.append(conn.connection_id)
                    if not first:
                        connected.set()
                    receipt = booking.book_tickets(
                        Principal(user, "client"),
                        101,
                        1,
                        method,
                        connect=lambda: conn,
                        clock=clock,
                    )
                result.set_result(receipt)
            except BaseException as exc:
                result.set_exception(exc)

        worker = Thread(target=run, daemon=True)
        worker.start()
        workers.append((worker, session_ids))
        return result, session_ids

    try:
        winner, first_ids = start(11, 201, first=True)
        if not held.wait(4):
            winner.result(timeout=0)
            raise RuntimeError("First booking did not acquire the screening lock")
        loser, second_ids = start(12, 203)
        if not connected.wait(4) or first_ids == second_ids:
            raise RuntimeError("Expected two independent booking sessions")
        deadline = monotonic() + 3
        while monotonic() < deadline and not loser.done():
            cursor.execute("SHOW FULL PROCESSLIST")
            if any(
                row[0] == second_ids[0] and row[7] and "FOR UPDATE OF s" in row[7]
                for row in cursor.fetchall()
            ):
                break
        else:
            raise RuntimeError("Contender did not reach the screening lock")
    finally:
        release.set()
        forced = []
        deadline = monotonic() + 7
        for worker, ids in workers:
            worker.join(max(0, deadline - monotonic()))
            if worker.is_alive():
                try:
                    if ids:
                        with session() as cleanup, cleanup.cursor() as killer:
                            killer.execute("KILL CONNECTION %s", (ids[0],))
                except Error as exc:
                    if exc.errno != errorcode.ER_NO_SUCH_THREAD:
                        forced.append("session termination failed")
                forced.append("worker timed out")
        deadline = monotonic() + 6
        for worker, _ in workers:
            worker.join(max(0, deadline - monotonic()))
            if worker.is_alive():
                forced.append("worker still running")
        if forced:
            raise RuntimeError(", ".join(forced))
    receipt = winner.result()
    try:
        loser.result()
    except CapacityError:
        return receipt
    raise RuntimeError("Expected the second booking to be rejected for capacity")


def main():
    try:
        settings = _test_target()

        def session():
            conn = connect(
                host=settings.host,
                port=settings.port,
                database=settings.name,
                user=settings.user,
                password=settings.password,
                autocommit=True,
                connection_timeout=3,
                read_timeout=8,
                write_timeout=5,
            )
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SET SESSION innodb_lock_wait_timeout = 5")
                    cursor.execute("SET SESSION lock_wait_timeout = 5")
                return conn
            except BaseException:
                conn.close()
                raise

        with session() as conn, conn.cursor() as cursor:
            lock_name = sha256(f"demo:{settings.name.casefold()}".encode()).hexdigest()
            cursor.execute("SELECT GET_LOCK(%s, 0)", (lock_name,))
            if cursor.fetchone() != (1,):
                raise RuntimeError("Another demonstration is using this database")
            _reset(cursor, settings)
            initial, history = _state(cursor)
            if initial != (10, 9) or history != [(301, 11, 202, 5), (302, 12, 203, 4)]:
                raise RuntimeError("Unexpected starting fixture")
            print("Capacity 10, sold 9, history 9")
            receipt = _race(session, cursor)
            final, purchases = _state(cursor)
            if final != (10, 10) or purchases != [
                *history,
                (receipt.purchase_id, 11, 201, 1),
            ]:
                raise RuntimeError(
                    "Final sold count and purchase rows did not reconcile"
                )
            print(
                f"One purchase, one capacity rejection (receipt {receipt.purchase_id})"
            )
            print("Final sold 10, history 10")
    except (CinemaError, Error, RuntimeError, TimeoutError, OSError) as exc:
        message = "MySQL operation failed" if isinstance(exc, Error) else str(exc)
        print(f"Demo failed: {message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
