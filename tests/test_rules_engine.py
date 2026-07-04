from datetime import date

from categorizer.rules_engine import RulesEngine
from categorizer.schema import Transaction


def make_transaction(description: str, amount: float) -> Transaction:
    return Transaction(date=date(2026, 1, 1), description=description, amount=amount)


def test_keyword_match_returns_expected_category():
    engine = RulesEngine()
    t = make_transaction("WHOLE FOODS MARKET #123", -84.32)
    assert engine.categorize(t) == "Groceries"


def test_case_insensitive_match():
    engine = RulesEngine()
    t = make_transaction("whole foods market", -20.00)
    assert engine.categorize(t) == "Groceries"


def test_positive_amount_fallback_to_income():
    engine = RulesEngine()
    t = make_transaction("UNKNOWN DEPOSIT XYZ", 500.00)
    assert engine.categorize(t) == "Payroll/Income"


def test_no_match_returns_none():
    engine = RulesEngine()
    t = make_transaction("TOTALLY UNRECOGNIZABLE MERCHANT 998877", -19.99)
    assert engine.categorize(t) is None


def test_first_matching_category_wins():
    engine = RulesEngine()
    # "payroll" appears in Payroll/Income keywords; should not fall through
    # to any other category even though descriptions can be noisy.
    t = make_transaction("PAYROLL DIRECT DEP ACME CORP", 3200.00)
    assert engine.categorize(t) == "Payroll/Income"
