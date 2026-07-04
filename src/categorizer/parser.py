"""Ingests bank CSV exports with unknown/varying column layouts and normalizes
them into a common Transaction schema.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

from .schema import Transaction

logger = logging.getLogger(__name__)

# Candidate column names (lowercase, matched as substrings against the
# CSV header) for each normalized field. Order matters: earlier candidates
# are preferred when multiple columns match.
DATE_CANDIDATES = ["transaction date", "posting date", "trans date", "date"]
DESCRIPTION_CANDIDATES = ["description", "memo", "details", "narrative", "payee", "merchant"]
AMOUNT_CANDIDATES = ["amount", "transaction amount"]
DEBIT_CANDIDATES = ["debit", "withdrawal"]
CREDIT_CANDIDATES = ["credit", "deposit"]
ACCOUNT_CANDIDATES = ["account name", "account number", "account"]


class StatementParseError(Exception):
    """Raised when a CSV file's layout cannot be recognized at all."""


def _find_column(columns: list[str], candidates: list[str]) -> str | None:
    lowered = {col: col.strip().lower() for col in columns}
    for candidate in candidates:
        for original, low in lowered.items():
            if candidate == low or candidate in low:
                return original
    return None


def _clean_amount(raw: object) -> float | None:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    text = str(raw).strip()
    if not text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    text = re.sub(r"[^0-9.\-]", "", text)
    if not text or text in {"-", "."}:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return -value if negative else value


def _parse_file(path: Path) -> list[Transaction]:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    columns = list(df.columns)

    date_col = _find_column(columns, DATE_CANDIDATES)
    desc_col = _find_column(columns, DESCRIPTION_CANDIDATES)
    amount_col = _find_column(columns, AMOUNT_CANDIDATES)
    debit_col = _find_column(columns, DEBIT_CANDIDATES)
    credit_col = _find_column(columns, CREDIT_CANDIDATES)
    account_col = _find_column(columns, ACCOUNT_CANDIDATES)

    if date_col is None or desc_col is None:
        raise StatementParseError(
            f"{path.name}: could not identify date/description columns "
            f"(found columns: {columns})"
        )
    if amount_col is None and debit_col is None and credit_col is None:
        raise StatementParseError(
            f"{path.name}: could not identify an amount, debit, or credit column "
            f"(found columns: {columns})"
        )

    transactions: list[Transaction] = []
    skipped = 0

    for i, row in df.iterrows():
        try:
            parsed_date = pd.to_datetime(row[date_col], errors="raise").date()
        except (ValueError, TypeError):
            logger.warning("%s row %d: unparseable date %r, skipping", path.name, i, row[date_col])
            skipped += 1
            continue

        description = str(row[desc_col]).strip()
        if not description:
            logger.warning("%s row %d: empty description, skipping", path.name, i)
            skipped += 1
            continue

        if amount_col is not None:
            amount = _clean_amount(row[amount_col])
        else:
            debit = _clean_amount(row[debit_col]) if debit_col else None
            credit = _clean_amount(row[credit_col]) if credit_col else None
            if debit is None and credit is None:
                amount = None
            else:
                amount = (credit or 0.0) - abs(debit or 0.0)

        if amount is None:
            logger.warning("%s row %d: unparseable amount, skipping", path.name, i)
            skipped += 1
            continue

        transactions.append(
            Transaction(
                date=parsed_date,
                description=description,
                amount=amount,
                account=str(row[account_col]).strip() if account_col else "",
                source_file=path.name,
            )
        )

    if skipped:
        logger.warning("%s: skipped %d unparseable row(s) out of %d", path.name, skipped, len(df))

    return transactions


def parse_folder(folder: str | Path) -> list[Transaction]:
    """Parse every .csv file in a folder into a flat list of Transactions.

    Files that cannot be recognized are logged and skipped rather than
    aborting the whole run.
    """
    folder_path = Path(folder)
    csv_files = sorted(folder_path.glob("*.csv"))
    if not csv_files:
        raise StatementParseError(f"No .csv files found in {folder_path}")

    all_transactions: list[Transaction] = []
    for csv_file in csv_files:
        try:
            all_transactions.extend(_parse_file(csv_file))
        except StatementParseError as exc:
            logger.warning("Skipping file: %s", exc)

    return all_transactions
