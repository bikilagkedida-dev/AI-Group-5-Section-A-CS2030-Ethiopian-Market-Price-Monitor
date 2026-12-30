import subprocess
import threading
import time

import psycopg
import pytest

import core
from conftest import DB, audit_count, load, new_case

def test_duplicate_filing_and_queue_order(db):
    load(db, {1: 1, 2: 2})
    first = new_case(db)
    high = new_case(db, "high")
    third = new_case(db)
    obs = core.queue(db)[1]["obs_id"]
    assert core.open_case(db, obs, "again") == (first, False)
    assert [r["case_id"] for r in core.queue(db)] == [high, first, third]


def test_resolution_outside_app_is_audited_and_final(db):
    load(db, {1: 1})
    case = new_case(db)
    subprocess.run(["psql", "-q", "-d", DB, "-c",
        f"UPDATE mp.review_case SET status='resolved', decision='Keep', "
        f"resolution_reason='TEST psql' WHERE case_id={case}"], check=True)
    assert audit_count(db) == 1
    with pytest.raises(psycopg.errors.RaiseException):
        db.execute("UPDATE mp.review_case SET decision='Follow up' WHERE case_id=%s", (case,))


def test_two_concurrent_resolutions(db):
    load(db, {1: 1})
    case = new_case(db)
    first, second = core.connect(dbname=DB), core.connect(dbname=DB)
    second_pid = second.info.backend_pid
    result = {}
    with first.transaction():
        assert first.execute(core.RESOLVE_SQL, ("Keep", "TEST first", case)).rowcount == 1
        t = threading.Thread(target=lambda: result.update(
            ok=core.resolve_case(second, case, "Follow up", "TEST second")))
        t.start()
        for _ in range(100):           # wait until the second session is blocked
            row = db.execute("SELECT wait_event_type AS w FROM pg_stat_activity "
                             "WHERE pid=%s", (second_pid,)).fetchone()
            if row["w"] == "Lock":
                break
            time.sleep(0.05)
        assert row["w"] == "Lock"
    t.join(10)
    assert result == {"ok": False}
    assert audit_count(db) == 1
    first.close()
    second.close()


def test_failure_after_write_rolls_back(db):
    load(db, {1: 1})
    case = new_case(db)
    with pytest.raises(psycopg.errors.DivisionByZero):
        with db.transaction():
            db.execute(core.RESOLVE_SQL, ("Keep", "TEST", case))
            assert audit_count(db) == 1          # written inside the transaction
            db.execute("SELECT 1/0")             # forced failure
    assert audit_count(db) == 0
    assert len(core.queue(db)) == 1
