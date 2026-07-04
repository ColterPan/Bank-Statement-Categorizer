"""Command-line entrypoint.

Usage:
    python -m categorizer.cli categorize --input sample_data/ --output out.csv
    python -m categorizer.cli feedback --corrected out_corrected.csv
"""

from __future__ import annotations


import argparse
import logging
import sys

from . import feedback_store
from .ml_classifier import MLClassifier
from .parser import StatementParseError, parse_folder
from .rules_engine import RulesEngine
from .writer import write_ledger_csv

logger = logging.getLogger(__name__)


def run_categorize(input_folder: str, output_file: str) -> None:
    transactions = parse_folder(input_folder)
    if not transactions:
        logger.warning("No transactions parsed from %s", input_folder)

    rules_engine = RulesEngine()

    ml_classifier = MLClassifier()
    labeled_df = feedback_store.load_labeled_transactions()
    if not ml_classifier.train(labeled_df):
        ml_classifier.load()

    counts = {"rule": 0, "ml": 0, "needs_review": 0}
    for t in transactions:
        rule_category = rules_engine.categorize(t)
        if rule_category:
            t.category = rule_category
            t.source = "rule"
            counts["rule"] += 1
            continue

        ml_category = ml_classifier.predict(t.description) if ml_classifier.is_available() else None
        if ml_category:
            t.category = ml_category
            t.source = "ml"
            counts["ml"] += 1
        else:
            t.category = rules_engine.unmatched_category
            t.source = "needs_review"
            counts["needs_review"] += 1

    write_ledger_csv(transactions, output_file)
    appended = feedback_store.append_rule_categorized(transactions)

    print(f"Processed {len(transactions)} transaction(s) -> {output_file}")
    print(
        f"  rule-categorized: {counts['rule']}, ml-categorized: {counts['ml']}, "
        f"needs review: {counts['needs_review']}"
    )
    if appended:
        print(f"  added {appended} rule-categorized row(s) to the training feedback store")
    if counts["needs_review"]:
        print(
            "  -> Review NEEDS_REVIEW rows in the output file, fill in the correct "
            "category, then run:\n"
            f"     python -m categorizer.cli feedback --corrected {output_file}"
        )


def run_feedback(corrected_file: str) -> None:
    added = feedback_store.ingest_corrections(corrected_file)
    print(f"Ingested {added} corrected row(s) into the training feedback store.")


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(prog="categorizer", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    categorize_parser = subparsers.add_parser(
        "categorize", help="Parse and categorize bank statement CSVs in a folder"
    )
    categorize_parser.add_argument("--input", required=True, help="Folder containing CSV statements")
    categorize_parser.add_argument("--output", required=True, help="Path for the output ledger CSV")

    feedback_parser = subparsers.add_parser(
        "feedback", help="Ingest bookkeeper-corrected categories back into the training data"
    )
    feedback_parser.add_argument(
        "--corrected", required=True, help="Path to a corrected output CSV"
    )

    args = parser.parse_args(argv)

    try:
        if args.command == "categorize":
            run_categorize(args.input, args.output)
        elif args.command == "feedback":
            run_feedback(args.corrected)
    except StatementParseError as exc:
        logger.error(str(exc))
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
