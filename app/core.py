"""Database functions used by the menu (app.py) and by the tests."""
import os
from datetime import date
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

REPORTS = Path(__file__).resolve().parent.parent / "sql" / "reports"

# Group 5, Section A: Lentils (100 KG), Ajeber and Deder, retail ETB, 2025, actual.
GROUP = dict(commodity=108, unit="100 KG", pricetype="Retail", currency="ETB",
             flags=["actual"], start=date(2025, 1, 1), end=date(2025, 12, 1),
             market_a=489, market_b=464, threshold=15, areas=["Amhara", "Oromia"])


def connect(**kw):
    """Uses PGDATABASE, PGHOST, PGUSER, PGPASSWORD (or ~/.pgpass)."""
    kw.setdefault("dbname", os.getenv("PGDATABASE", "market_monitor"))
    return psycopg.connect(row_factory=dict_row, autocommit=True, **kw)


def report(conn, name, **changes):
    """Run one report. Inputs go to PostgreSQL as bound parameters."""
    sql = (REPORTS / f"{name}.sql").read_text()
    # '%' inside SQL comments would confuse the driver, so comments are removed
    sql = "\n".join(line.split("--")[0] for line in sql.splitlines())
    return conn.execute(sql, {**GROUP, **changes}).fetchall()


def open_case(conn, obs_id, reason, priority="normal", is_test=False):
    """Return (case_id, created). A second filing returns the existing case."""
    with conn.transaction():
        row = conn.execute(
            """INSERT INTO mp.review_case (obs_id, reason, priority, is_test)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (obs_id) WHERE status = 'open' DO NOTHING
               RETURNING case_id""", (obs_id, reason, priority, is_test)).fetchone()
        if row:
            return row["case_id"], True
        row = conn.execute(
            "SELECT case_id FROM mp.review_case WHERE obs_id = %s AND status = 'open'",
            (obs_id,)).fetchone()
        return row["case_id"], False


RESOLVE_SQL = """UPDATE mp.review_case
    SET status = 'resolved', decision = %s, resolution_reason = %s
    WHERE case_id = %s AND status = 'open'"""


def resolve_case(conn, case_id, decision, reason):
    """True if this call resolved the case. The trigger writes the audit record."""
    with conn.transaction():
        return conn.execute(RESOLVE_SQL, (decision, reason, case_id)).rowcount == 1


def queue(conn):
    """Open cases: high priority first, then oldest first."""
    return conn.execute(
        """SELECT case_id, priority, obs_id, reason, filed_by, filed_at
           FROM mp.review_case WHERE status = 'open'
           ORDER BY (priority = 'high') DESC, filed_at, case_id""").fetchall()


def case_status(conn):
    return conn.execute(
        """SELECT case_id, status, decision, market, obs_date, price,
                  reason, resolution_reason, resolved_by, is_test
           FROM mp.case_status ORDER BY case_id""").fetchall()
