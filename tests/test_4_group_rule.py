from conftest import load, rule_months

def test_rule_normal(db):
    load(db, {1: 1, 2: 2, 3: 3, 4: 1})
    assert rule_months(db) == [3]


def test_rule_tie_is_not_larger(db):
    load(db, {1: 1, 2: 5, 3: 5})
    assert rule_months(db) == []


def test_rule_missing_month_blocks_next_two(db):
    load(db, {1: 1, 2: None, 3: 3, 4: 4, 5: 5})
    assert rule_months(db) == [5]          # months 3 and 4 need month 2
