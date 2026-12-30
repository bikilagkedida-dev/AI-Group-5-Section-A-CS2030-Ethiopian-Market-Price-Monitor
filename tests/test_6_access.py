import psycopg
import pytest

import core
from conftest import load, new_case

@pytest.mark.parametrize("role, sql", [
    ("mp_analyst", "INSERT INTO mp.review_case (obs_id, reason, priority) VALUES (1,'x','high')"),
    ("mp_analyst", "UPDATE mp.review_case SET status='resolved'"),
    ("mp_reviewer", "UPDATE mp.observation SET price = 1"),
    ("mp_reviewer", "DELETE FROM mp.observation"),
    ("mp_reviewer", "UPDATE mp.audit_log SET reviewer = 'x'"),
    ("mp_reviewer", "DELETE FROM mp.audit_log"),
    ("mp_importer", "UPDATE mp.observation SET price = 1"),
])
def test_forbidden(db, role, sql):
    db.execute(f"SET ROLE {role}")
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute(sql)


def test_reviewer_can_file_and_resolve(db):
    load(db, {1: 1})
    db.execute("SET ROLE mp_reviewer")
    case = new_case(db)
    assert core.resolve_case(db, case, "Keep", "TEST")
