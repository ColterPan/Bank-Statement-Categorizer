"""Accumulates labeled transactions over time so the ML fallback classifier
has real training data to learn from, instead of requiring a hand-built
dataset up front.

Two things feed this store:
  1. Every run appends transactions the rules engine confidently categorized.
  2. The `feedback` CLI command appends bookkeeper corrections for rows that
     were flagged NEEDS_REVIEW in a previous output file.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .schema import Transaction

logger = logging.getLogger(__name__)

DEFAULT_STORE_PATH = Path(__file__).resolve().parents[2] / "data" / "labeled_transactions.csv"
STORE_COLUMNS = ["date", "description", "amount", "account", "category", "source_file"]


def load_labeled_transactions(path: str | Path = DEFAULT_STORE_PATH) -> pd.DataFrame:
    store_path = Path(path)
    if not store_path.exists():
        return pd.DataFrame(columns=STORE_COLUMNS)
    return pd.read_csv(store_path, dtype={"description": str, "category": str})


def append_rule_categorized(
    transactions: list[Transaction], path: str | Path = DEFAULT_STORE_PATH
) -> int:
    """Append transactions that the rules engine (not the ML model) categorized.

    Returns the number of rows appended.
    """
    rows = [t for t in transactions if t.source == "rule" and t.category]
    if not rows:
        return 0

    new_df = pd.DataFrame(
        [
            {
                "date": t.date.isoformat(),
                "description": t.description,
                "amount": t.amount,
                "account": t.account,
                "category": t.category,
                "source_file": t.source_file,
            }
            for t in rows
        ]
    )

    existing = load_labeled_transactions(path)
    combined = new_df if existing.empty else pd.concat([existing, new_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["date", "description", "amount", "source_file"])

    store_path = Path(path)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(store_path, index=False)
    return len(new_df)


def ingest_corrections(
    corrected_file: str | Path, path: str | Path = DEFAULT_STORE_PATH
) -> int:
    """Read a bookkeeper-corrected output file and append rows that now have
    a real category (i.e. no longer NEEDS_REVIEW) into the labeled store.

    Returns the number of corrected rows ingested.
    """
    corrected_df = pd.read_csv(corrected_file, dtype=str)
    required = {"date", "description", "amount", "category"}
    missing = required - set(corrected_df.columns)
    if missing:
        raise ValueError(f"Corrected file is missing required column(s): {missing}")

    corrected_df = corrected_df[corrected_df["category"].str.upper() != "NEEDS_REVIEW"]
    corrected_df = corrected_df[corrected_df["category"].notna() & (corrected_df["category"] != "")]

    if corrected_df.empty:
        logger.info("No corrected (non-NEEDS_REVIEW) rows found in %s", corrected_file)
        return 0

    new_df = corrected_df[
        [c for c in STORE_COLUMNS if c in corrected_df.columns]
    ].copy()
    for col in STORE_COLUMNS:
        if col not in new_df.columns:
            new_df[col] = ""

    existing = load_labeled_transactions(path)
    combined = (
        new_df[STORE_COLUMNS]
        if existing.empty
        else pd.concat([existing, new_df[STORE_COLUMNS]], ignore_index=True)
    )
    combined = combined.drop_duplicates(subset=["date", "description", "amount", "source_file"])

    store_path = Path(path)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(store_path, index=False)
    return len(new_df)
