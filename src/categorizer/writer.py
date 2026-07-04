"""Writes categorized transactions to a ledger-ready output CSV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import Transaction

OUTPUT_COLUMNS = ["date", "description", "amount", "account", "category", "source", "source_file"]


def write_ledger_csv(transactions: list[Transaction], output_path: str | Path) -> None:
    rows = [
        {
            "date": t.date.isoformat(),
            "description": t.description,
            "amount": t.amount,
            "account": t.account,
            "category": t.category or "NEEDS_REVIEW",
            "source": t.source,
            "source_file": t.source_file,
        }
        for t in transactions
    ]
    df = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    df.sort_values(by=["date"], inplace=True)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
