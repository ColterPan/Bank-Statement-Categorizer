from datetime import date
from pathlib import Path

import pytest

from categorizer.parser import StatementParseError, parse_folder

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_data"


def test_parse_folder_reads_all_csvs():
    transactions = parse_folder(SAMPLE_DIR)
    assert len(transactions) > 30


def test_amount_column_layout_parsed_correctly():
    transactions = parse_folder(SAMPLE_DIR)
    payroll = [t for t in transactions if "PAYROLL" in t.description]
    assert payroll
    assert payroll[0].amount == 3200.00
    assert payroll[0].date == date(2026, 6, 1)

    groceries = [t for t in transactions if "WHOLE FOODS" in t.description]
    assert groceries[0].amount == -84.32


def test_debit_credit_column_layout_parsed_correctly():
    transactions = parse_folder(SAMPLE_DIR)
    kroger = [t for t in transactions if "KROGER" in t.description]
    assert kroger
    assert kroger[0].amount == -52.18
    assert kroger[0].account == "CC-9981"

    payment = [t for t in transactions if "PAYMENT THANK YOU" in t.description]
    assert payment[0].amount == 500.00


def test_unrecognized_file_is_skipped_not_fatal(tmp_path):
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("Foo,Bar\n1,2\n")
    # An unrecognized file is logged and skipped rather than aborting the run.
    assert parse_folder(tmp_path) == []


def test_empty_folder_raises(tmp_path):
    with pytest.raises(StatementParseError):
        parse_folder(tmp_path)


def test_unparseable_rows_are_skipped_not_fatal(tmp_path):
    csv_path = tmp_path / "statement.csv"
    csv_path.write_text(
        "Date,Description,Amount\n"
        "2026-01-01,Good Row,-10.00\n"
        "not-a-date,Bad Row,-5.00\n"
        "2026-01-02,,-5.00\n"
    )
    transactions = parse_folder(tmp_path)
    assert len(transactions) == 1
    assert transactions[0].description == "Good Row"
