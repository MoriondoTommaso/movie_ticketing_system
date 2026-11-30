import re
from dataclasses import astuple
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path

import pytest

from src import analytics, booking, screenings
from src.auth import Principal

CLIENT = Principal(11, "client")
ADMIN = Principal(1, "admin")


@pytest.fixture
def execute_query(seeded_database):
    text = (Path(__file__).resolve().parents[2] / "queries.sql").read_text()
    sections = re.split(r"^-- (Q\d+):[^\n]*\n", text, flags=re.MULTILINE)
    assert sections[1::2] == ["Q1", "Q2", "Q3", "Q4", "Q5"]

    def execute(label, params=None):
        sql = sections[sections.index(label) + 1].strip()
        with seeded_database.cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            assert not cursor.nextset(), f"{label} contains extra statements"
            return rows

    return execute


@pytest.mark.parametrize("filtered", [False, True])
def test_q1_search(execute_query, db_factory, filtered):
    filters = dict(
        genre_id=None,
        language_id=None,
        screening_date=None,
        time_from=None,
        time_to=None,
    )
    if filtered:
        filters.update(
            genre_id=1,
            language_id=2,
            screening_date=date(2026, 11, 24),
            time_from=time(10),
            time_to=time(10),
        )
    rows = execute_query(
        "Q1",
        dict(
            **filters,
            now_local=datetime(2026, 11, 23, 9),
            title_pattern="%Movie 1%" if filtered else None,
        ),
    )
    assert [r[0] for r in rows] == (
        [101, 102]
        if filtered
        else [101, 102, 103, 104, 106, 107, 105, 109, 110, 108, 112, 111]
    )
    service = screenings.search_screenings(
        CLIENT,
        **filters,
        title="Movie 1" if filtered else None,
        clock=lambda: datetime(2026, 11, 23, 8, tzinfo=UTC),
        connect=db_factory,
    )
    assert rows == [astuple(row) for row in service]


def test_q2_history(execute_query, db_factory):
    rows = execute_query("Q2", {"client_id": CLIENT.user_id})
    assert [(r[0], r[-1]) for r in rows] == [(308, 18), (303, 20), (301, 75)]
    assert rows == [
        astuple(r) for r in booking.list_purchases(CLIENT, connect=db_factory)
    ]


@pytest.mark.parametrize("minimum", [0, 3])
def test_q3_movie_revenue(execute_query, db_factory, minimum):
    rows = execute_query("Q3", {"minimum_tickets": minimum})
    expected = [
        (2, 30, "540"),
        (1, 13, "215"),
        (4, 3, "43.20"),
        (3, 2, "24"),
        (5, 1, "18"),
        (6, 0, "0"),
        (7, 0, "0"),
        (8, 0, "0"),
    ]
    assert [(r[0], r[2], r[3]) for r in rows] == [
        (i, sold, Decimal(amount)) for i, sold, amount in expected if sold >= minimum
    ]
    assert rows == [
        astuple(r)
        for r in analytics.revenue_by_movie(
            ADMIN, minimum_tickets=minimum, connect=db_factory
        )
    ]


def test_q4_theater_revenue(execute_query, db_factory):
    rows = execute_query("Q4")
    assert rows == [(3, 34, Decimal("601.20")), (1, 11, 159), (2, 4, 80)]
    assert rows == [
        astuple(r) for r in analytics.revenue_by_theater(ADMIN, connect=db_factory)
    ]


def test_q5_occupancy(execute_query, db_factory):
    rows = execute_query("Q5")
    expected = [
        (13, 30, "43.33"),
        (30, 40, "75"),
        (2, 30, "6.67"),
        (3, 40, "7.50"),
        (1, 50, "2"),
        (0, 10, "0"),
        (0, 20, "0"),
        (0, 0, None),
    ]
    assert [(r[0], *r[2:]) for r in rows] == [
        (i, sold, seats, Decimal(pct) if pct is not None else None)
        for i, (sold, seats, pct) in enumerate(expected, 1)
    ]
    assert rows == [
        astuple(r) for r in analytics.occupancy_by_movie(ADMIN, connect=db_factory)
    ]
