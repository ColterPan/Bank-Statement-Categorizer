from datetime import date

import pandas as pd

from categorizer.schema import Transaction
from categorizer.writer import write_ledger_csv


def test_write_ledger_csv_columns_and_values(tmp_path):
    transactions = [
        Transaction(
            date=date(2026, 6, 2),
            description="WHOLE FOODS MARKET",
            amount=-84.32,
            account="Checking",
            source_file="statement.csv",
            category="Groceries",
            source="rule",
        ),
        Transaction(
            date=date(2026, 6, 1),
            description="UNKNOWN MERCHANT",
            amount=-19.99,
            account="Checking",
            source_file="statement.csv",
            category="",
            source="needs_review",
        ),
    ]

    output_path = tmp_path / "out.csv"
    write_ledger_csv(transactions, output_path)

    df = pd.read_csv(output_path)
    assert list(df.columns) == [
        "date",
        "description",
        "amount",
        "account",
        "category",
        "source",
        "source_file",
    ]
    # Sorted by date ascending.
    assert df.iloc[0]["description"] == "UNKNOWN MERCHANT"
    assert df.iloc[0]["category"] == "NEEDS_REVIEW"
    assert df.iloc[1]["category"] == "Groceries"
