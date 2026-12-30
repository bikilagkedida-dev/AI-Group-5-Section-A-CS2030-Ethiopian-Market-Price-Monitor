import import_data
import core
from conftest import A, HEADER, price_line

def test_import_rejects_bad_rows_and_is_repeatable(db, tmp_path):
    f = tmp_path / "prices.csv"
    f.write_text(HEADER + price_line(1, A, 100) + price_line(1, A, 100)
                 + price_line(2, A, -5) + price_line(3, 123, 100))
    import_data.import_prices(db, f)
    run = db.execute("SELECT loaded, rejected FROM mp.import_run").fetchone()
    assert (run["loaded"], run["rejected"]) == (1, 3)
    obs = db.execute("SELECT obs_id FROM mp.observation").fetchone()["obs_id"]
    core.open_case(db, obs, "TEST case", is_test=True)
    before = db.execute("SELECT * FROM mp.observation").fetchall()
    import_data.import_prices(db, f)           # second import
    assert db.execute("SELECT * FROM mp.observation").fetchall() == before
    assert len(core.queue(db)) == 1            # review history kept
