import psycopg
import pytest

from conftest import A, load

def test_constraints_reject_bad_data(db):
    load(db, {1: 1})
    insert = """INSERT INTO mp.observation (obs_date, market_id, commodity_id, unit,
        pricetype, currency, priceflag, price)
        VALUES (%s,%s,108,'100 KG','Retail','ETB','actual',%s)"""
    for values, error in [
        (("2025-01-15", A, 5), psycopg.errors.UniqueViolation),
        (("2025-02-15", A, -5), psycopg.errors.CheckViolation),
        (("2025-02-15", 123, 5), psycopg.errors.ForeignKeyViolation),
    ]:
        with pytest.raises(error):
            db.execute(insert, values)
