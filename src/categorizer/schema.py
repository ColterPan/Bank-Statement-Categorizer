"""Normalized transaction schema shared across parsing, categorization, and output."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date as date_type


@dataclass
class Transaction:
    """A single bank transaction, normalized from whatever column layout the
    source CSV used."""

    date: date_type
    description: str
    amount: float
    account: str = ""
    source_file: str = ""
    category: str = ""
    # Where the category came from: "rule", "ml", or "needs_review".
    source: str = field(default="needs_review")
