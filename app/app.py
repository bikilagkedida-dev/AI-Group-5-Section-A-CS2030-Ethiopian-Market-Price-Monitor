"""Ethiopian Market Price Monitor - command line menu."""
import getpass
import os
import sys
from datetime import datetime

import psycopg

import core

MENU = """
1 Price history      2 Market comparison   3 Changes to review
4 Coverage           5 Group rule          6 Open a review case
7 Review queue       8 Resolve a case      9 Case status
s Change selection   0 Exit"""

sel = dict(core.GROUP)


def show(rows):
    if not rows:
        print("(no rows)")
        return
    cols = list(rows[0])
    text = [[("-" if r[c] is None else
              f"{r[c]:%Y-%m}" if "month" in c and hasattr(r[c], "year") else str(r[c]))
             for c in cols] for r in rows]
    width = [max(len(c), *(len(t[i]) for t in text)) for i, c in enumerate(cols)]
    for line in [cols] + text:
        print("  ".join(v.ljust(w) for v, w in zip(line, width)))


def ask(label, default, convert=str):
    value = input(f"{label} [{default}]: ").strip()
    return convert(value) if value else default


def change_selection():
    month = lambda s: datetime.strptime(s, "%Y-%m").date()
    new = dict(sel)
    for key in ("commodity", "market_a", "market_b"):
        new[key] = ask(f"{key} id", new[key], int)
    for key in ("unit", "pricetype", "currency"):
        new[key] = ask(key, new[key])
    new["start"] = ask("start month YYYY-MM", new["start"], month)
    new["end"] = ask("end month YYYY-MM", new["end"], month)
    new["flags"] = ask("price flags, separated by ;", new["flags"], lambda s: s.split(";"))
    new["areas"] = ask("admin areas for coverage, separated by ;", new["areas"], lambda s: s.split(";"))
    new["threshold"] = ask("large change threshold %", new["threshold"], float)
    if new["start"] > new["end"]:
        raise ValueError("start month is after end month")
    sel.update(new)


def markets(conn):
    """Name the markets and flags behind a result."""
    name = {r["market_id"]: r["market"] for r in conn.execute("SELECT market_id, market FROM mp.market")}
    return (f"A = {name.get(sel['market_a'])} ({sel['market_a']}), "
            f"B = {name.get(sel['market_b'])} ({sel['market_b']}), price flags {sel['flags']}")


def run(conn, choice):
    names = {"1": "1_history", "3": "3_changes", "4": "4_coverage", "5": "5_group_rule"}
    if choice in names:
        print(markets(conn))
        if choice == "1":
            market = ask("market id", sel["market_a"], int)
            show(core.report(conn, "1_history", **{**sel, "market_a": market}))
        else:
            show(core.report(conn, names[choice], **sel))
    elif choice == "2":
        print(markets(conn))
        rows = core.report(conn, "2_comparison", **sel)
        show(rows)
        print("Matched months:", len(rows))
        print("Excluded months:")
        show(core.report(conn, "2b_excluded", **sel))
    elif choice == "6":
        obs = int(input("observation id (from obs_ids): "))
        reason = input("reason: ")
        priority = ask("priority normal/high", "normal")
        is_test = ask("demo or test case? y/n", "n") == "y"
        case_id, created = core.open_case(conn, obs, reason, priority, is_test)
        print(f"Case {case_id} " + ("opened." if created else "is ALREADY open for this observation."))
    elif choice == "7":
        show(core.queue(conn))
    elif choice == "8":
        case_id = int(input("case id: "))
        decision = input("decision (Keep / Follow up / Insufficient evidence): ")
        reason = input("reason: ")
        ok = core.resolve_case(conn, case_id, decision, reason)
        print("Resolved." if ok else "Not resolved: no OPEN case with this id.")
    elif choice == "9":
        show(core.case_status(conn))
    elif choice == "s":
        change_selection()


def main():
    user = os.getenv("PGUSER") or input("database user: ")
    password = os.getenv("PGPASSWORD") or getpass.getpass("password: ")
    try:
        conn = core.connect(user=user, password=password,
                            host=os.getenv("PGHOST", "localhost"))
    except psycopg.OperationalError as e:
        sys.exit(f"Cannot connect: {e}")
    with conn:
        while True:
            print(MENU)
            choice = input("> ").strip()
            if choice == "0":
                break
            try:
                run(conn, choice)
            except psycopg.errors.InsufficientPrivilege:
                print("Permission denied: your role cannot do this.")
            except (psycopg.Error, ValueError) as e:
                print("Error:", str(e).splitlines()[0])


if __name__ == "__main__":
    main()
