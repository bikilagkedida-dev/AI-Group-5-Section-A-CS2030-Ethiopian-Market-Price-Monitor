from datetime import date

import core
from conftest import A, B, load

def test_history_and_excluded_show_missing_month(db):
    load(db, {1: 1, 2: None, 3: 1})
    rows = core.report(db, "1_history", market_a=A, end=date(2025, 3, 1))
    assert [r["note"] for r in rows] == ["", "MISSING", ""]
    out = core.report(db, "2b_excluded", market_a=A, market_b=B, end=date(2025, 3, 1))
    assert [r["month"].month for r in out] == [2]


def test_changes_skip_non_consecutive_months(db):
    load(db, {1: 0, 3: 100})
    assert core.report(db, "3_changes", market_a=A, market_b=B) == []


def test_coverage_lists_market_with_zero_months(db):
    db.execute("INSERT INTO mp.market (market_id, market, countryiso3, admin1) "
               "VALUES (900003, 'TEST empty', 'ETH', 'TEST')")
    load(db, {1: 1})
    rows = core.report(db, "4_coverage", areas=["TEST"])
    assert {r["market_id"]: r["months"] for r in rows}[900003] == 0
