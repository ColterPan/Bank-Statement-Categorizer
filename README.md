# Bank Statement Categorizer

Turns a folder of bank CSV statements into a categorized, ledger-ready
output file — replacing manual monthly transaction tagging.

Transactions are categorized with a transparent, editable keyword rules
engine first, and a scikit-learn text classifier as a fallback for anything
the rules don't recognize. The classifier trains itself over time from the
transactions the rules confidently tag, plus any corrections you make to
flagged rows — no hand-built training set required to get started.

See [docs/architecture.md](docs/architecture.md) for how the pipeline fits
together.

## Screenshots

_From running `categorize` on the bundled `sample_data/` statements._

![Run summary](docs/screenshots/categorize-run.png)
*Run summary*

![Output: rows the rules can't place are flagged for review instead of guessed](docs/screenshots/categorized.png)
*Output: rows the rules can't place are flagged for review instead of guessed*

## Install

Requires Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

## Usage

Categorize every CSV in a folder:

```bash
python -m categorizer.cli categorize --input sample_data/ --output out.csv
```

This prints a summary of how many transactions were categorized by rule, by
the ML fallback, and how many need manual review. Rows the tool couldn't
confidently categorize are written with `category = NEEDS_REVIEW`.

Open `out.csv`, fill in the correct category for any `NEEDS_REVIEW` rows,
save it (e.g. as `out_corrected.csv`), then feed the corrections back in so
future runs learn from them:

```bash
python -m categorizer.cli feedback --corrected out_corrected.csv
```

Run `categorize` again next month — the more corrections you've fed back,
the better the ML fallback gets. It only activates once there are at least
50 labeled examples (`MIN_TRAINING_ROWS` in `src/categorizer/ml_classifier.py`);
below that, unmatched transactions are flagged for review rather than
guessed.

## Supported input formats

- CSV files with either a single signed `Amount` column, or separate
  `Debit`/`Credit` columns.
- Column names are auto-detected from common variants (`Date` / `Posting Date` / `Transaction Date`, `Description` / `Memo` / `Details`, etc.) —
  see `src/categorizer/parser.py` for the full candidate list.
- PDF statement support is not yet implemented (planned for a later phase).

## Editing categories and rules

Categories and their keyword rules live in [config/rules.yaml](config/rules.yaml)
— no code changes needed to add a merchant keyword or a new category.

## Output columns

`date, description, amount, account, category, source, source_file`

`source` is one of `rule`, `ml`, or `needs_review`, so you can always see
why a transaction got the category it did.

## Running tests

```bash
pytest
```

## Project structure

```
src/categorizer/   Core package: parsing, rules engine, ML classifier, CLI
config/rules.yaml   Editable category taxonomy and keyword rules
data/               Accumulated training data + trained model (gitignored)
sample_data/        Synthetic example statements for the quick start above
tests/              pytest unit tests
docs/               Architecture notes
```

## License

MIT — see [LICENSE](LICENSE).
