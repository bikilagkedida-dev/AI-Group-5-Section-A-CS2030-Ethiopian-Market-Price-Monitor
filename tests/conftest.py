"""Shared test setup. Run: pytest -v tests   (as a PostgreSQL superuser).
Creates its own database 'market_monitor_test' with small made-up data,
so test records never mix with source observations."""
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import core          # noqa: E402
import import_data   # noqa: E402

DB = "market_monitor_test"
A, B = 900001, 900002        # test market ids
HEADER = ("date,market_id,category,commodity,commodity_id,unit,priceflag,"
          "pricetype,currency,price,usdprice\n")


def price_line(month, market, price):
    return f"2025-{month:02}-15,{market},pulses,TEST Lentils,108,100 KG,actual,Retail,ETB,{price},1\n"


@pytest.fixture
def db():
    subprocess.run(["dropdb", "--if-exists", "--force", DB], check=True)
    subprocess.run(["createdb", DB], check=True)
    for f in ("01_tables.sql", "02_summary.sql", "03_review.sql", "04_roles.sql"):
        subprocess.run(["psql", "-q", "-v", "ON_ERROR_STOP=1", "-d", DB, "-f",
                        str(ROOT / "sql" / f)], check=True)
    conn = core.connect(dbname=DB)
    for m in (A, B):
        conn.execute("INSERT INTO mp.market (market_id, market, countryiso3, admin1) "
                     "VALUES (%s, %s, 'ETH', 'TEST')", (m, f"TEST {m}"))
    conn.execute("INSERT INTO mp.commodity VALUES (108, 'TEST Lentils', 'pulses')")
    yield conn
    conn.close()


def load(conn, gaps):
    """gaps: {month: gap}. Market A = 100 + gap, market B = 100. None = A missing."""
    for month, gap in gaps.items():
        for market, price in ((A, None if gap is None else 100 + gap), (B, 100)):
            if price is not None:
                conn.execute(
                    """INSERT INTO mp.observation (obs_date, market_id, commodity_id, unit,
                       pricetype, currency, priceflag, price)
                       VALUES (%s,%s,108,'100 KG','Retail','ETB','actual',%s)""",
                    (date(2025, month, 15), market, price))
    conn.execute("SELECT mp.refresh_monthly()")


def rule_months(conn):
    return [r["month"].month for r in
            core.report(conn, "5_group_rule", market_a=A, market_b=B)]


def new_case(db, priority="normal"):
    obs = db.execute("""SELECT obs_id FROM mp.observation o WHERE NOT EXISTS
        (SELECT 1 FROM mp.review_case c WHERE c.obs_id = o.obs_id) LIMIT 1""").fetchone()["obs_id"]
    return core.open_case(db, obs, "TEST case", priority, is_test=True)[0]


def audit_count(db):
    return db.execute("SELECT count(*) AS n FROM mp.audit_log").fetchone()["n"]
