# Architecture

## Pipeline

```
CSV folder --> parser.py --> Transaction[] --> rules_engine.py --> categorized?
                                                       |
                                                no match found
                                                       v
                                          ml_classifier.py (if trained) --> categorized?
                                                       |
                                                no match / model not trained
                                                       v
                                              category = NEEDS_REVIEW
                                                       |
                                                       v
                                                  writer.py --> ledger CSV
                                                       |
                                    (rule-categorized rows also fed to)
                                                       v
                                    feedback_store.py: data/labeled_transactions.csv
```

## Why rules first, ML second

Deterministic keyword rules (`config/rules.yaml`) are transparent, instantly
editable by a non-engineer, and don't require any training data. They handle
the large majority of recurring, recognizable transactions (payroll,
well-known merchants, rent, utilities).

The ML classifier exists for the long tail: transactions whose descriptions
don't match any keyword rule. Since no historical labeled data existed at
project start, the classifier bootstraps itself from two sources over time:

1. Every transaction the rules engine successfully categorizes is
   automatically added to `data/labeled_transactions.csv`.
2. Transactions that neither the rules nor the ML model can categorize are
   marked `NEEDS_REVIEW` in the output. The bookkeeper fills in the correct
   category and runs `categorizer feedback --corrected <file>`, which appends
   those corrections to the same labeled dataset.

Once `data/labeled_transactions.csv` has at least `MIN_TRAINING_ROWS` (50 by
default, see `ml_classifier.py`) rows, the next `categorize` run automatically
trains a TF-IDF + Logistic Regression pipeline on the full accumulated
dataset and uses it as the fallback for anything the rules miss. Below that
threshold, unmatched transactions stay `NEEDS_REVIEW` rather than getting an
unreliable guess from an undertrained model.

## Generic bank support

Because statements come from unknown/varying banks, `parser.py` does not
assume a fixed column layout. It matches header names against candidate
lists (e.g. "Date", "Transaction Date", "Posting Date") and supports both a
single signed `Amount` column and a split `Debit`/`Credit` column layout,
normalizing everything into the same `Transaction` schema before
categorization runs.
