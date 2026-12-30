"""Repeatable import of the two WFP CSV files.
Usage: python app/import_data.py [markets.csv prices.csv]"""
import csv
import hashlib
import sys
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation

from psycopg.types.json import Jsonb

import core

FLAGS = {"actual", "aggregate", "actual,aggregate"}


def optional(value):
    return value.strip() or None          # blank field -> NULL


def required(row, name):
    value = (row.get(name) or "").strip()
    if not value:
        raise ValueError(f"missing {name}")
    return value


def parse_market(r):
    lat, lon = optional(r["latitude"]), optional(r["longitude"])
    return (int(required(r, "market_id")), required(r, "market"), required(r, "countryiso3"),
            optional(r["admin1"]), optional(r["admin2"]),
            Decimal(lat) if lat else None, Decimal(lon) if lon else None)


def parse_price(r, market_ids):
    try:
        price = Decimal(required(r, "price"))
        usd = Decimal(r["usdprice"]) if r["usdprice"].strip() else None
    except InvalidOperation:
        raise ValueError("price is not a number")
    if not price > 0:
        raise ValueError("price must be positive")
    market_id = int(required(r, "market_id"))
    if market_id not in market_ids:
        raise ValueError("unknown market_id")
    flag = required(r, "priceflag")
    if flag not in FLAGS:
        raise ValueError("unknown priceflag")
    return (date.fromisoformat(required(r, "date")), market_id,
            int(required(r, "commodity_id")), required(r, "unit"), required(r, "pricetype"),
            required(r, "currency"), flag, price, usd)


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from enumerate(csv.DictReader(f), start=2)


def record(conn, path, loaded, unchanged, rejects):
    with open(path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    run_id = conn.execute(
        """INSERT INTO mp.import_run (file_name, sha256, loaded, unchanged, rejected)
           VALUES (%s,%s,%s,%s,%s) RETURNING run_id""",
        (str(path).split("/")[-1], sha, loaded, unchanged, len(rejects))).fetchone()["run_id"]
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO mp.import_reject VALUES (%s,%s,%s,%s)",
                        [(run_id, n, why, Jsonb(row)) for n, why, row in rejects])
    print(f"{str(path).split('/')[-1]}: loaded={loaded} unchanged={unchanged} rejected={len(rejects)}")
    for why, n in Counter(why for _, why, _ in rejects).items():
        print(f"   {n} x {why}")


def import_markets(conn, path):
    stored = {r["market_id"] for r in conn.execute("SELECT market_id FROM mp.market")}
    new, seen, rejects, unchanged = [], set(), [], 0
    for line, row in read(path):
        try:
            m = parse_market(row)
        except (ValueError, KeyError, InvalidOperation) as e:
            rejects.append((line, str(e), row))
            continue
        if m[0] in seen:
            rejects.append((line, "duplicate row in file", row))
        elif m[0] in stored:
            unchanged += 1
        else:
            new.append(m)
        seen.add(m[0])
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO mp.market VALUES (%s,%s,%s,%s,%s,%s,%s)", new)
    record(conn, path, len(new), unchanged, rejects)


def import_prices(conn, path):
    market_ids = {r["market_id"] for r in conn.execute("SELECT market_id FROM mp.market")}
    # key -> (priceflag, price) of observations already in the database
    stored = {(r["obs_date"], r["market_id"], r["commodity_id"], r["unit"], r["pricetype"],
               r["currency"]): (r["priceflag"], r["price"])
              for r in conn.execute("SELECT * FROM mp.observation")}
    new, commodities, seen, rejects, unchanged = [], {}, set(), [], 0
    for line, row in read(path):
        try:
            o = parse_price(row, market_ids)
            commodity = (o[2], required(row, "commodity"), required(row, "category"))
        except (ValueError, KeyError) as e:
            rejects.append((line, str(e), row))
            continue
        key = o[:6]
        if key in seen:
            rejects.append((line, "duplicate row in file", row))
        elif key in stored:
            if stored[key] == (o[6], o[7]):
                unchanged += 1
            else:
                rejects.append((line, "conflicts with stored observation", row))
        else:
            new.append(o)
            commodities[o[2]] = commodity
        seen.add(key)
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO mp.commodity VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                        list(commodities.values()))
        cur.executemany(
            """INSERT INTO mp.observation (obs_date, market_id, commodity_id, unit,
               pricetype, currency, priceflag, price, usdprice)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", new)
    record(conn, path, len(new), unchanged, rejects)


def main(markets="data/wfp_markets_eth.csv", prices="data/wfp_food_prices_eth.csv"):
    with core.connect() as conn, conn.transaction():   # all or nothing
        import_markets(conn, markets)
        import_prices(conn, prices)
        conn.execute("SELECT mp.refresh_monthly()")


if __name__ == "__main__":
    main(*sys.argv[1:])
