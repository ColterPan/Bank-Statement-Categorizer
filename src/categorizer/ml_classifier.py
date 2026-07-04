"""ML fallback classifier for transactions the rules engine can't confidently
categorize.

Trains a small TF-IDF + Logistic Regression pipeline on the accumulated
labeled_transactions.csv feedback store. Deliberately refuses to predict
until there is a minimum amount of labeled data, since a model trained on
too few examples is worse than an honest "needs review" flag.
"""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

logger = logging.getLogger(__name__)

MIN_TRAINING_ROWS = 50
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "data" / "model.joblib"


class MLClassifier:
    def __init__(self, model_path: str | Path = DEFAULT_MODEL_PATH):
        self.model_path = Path(model_path)
        self.pipeline: Pipeline | None = None

    def is_available(self) -> bool:
        return self.pipeline is not None

    def train(self, labeled_df: pd.DataFrame) -> bool:
        """Train on a DataFrame with 'description' and 'category' columns.

        Returns True if training happened, False if there wasn't enough data.
        """
        if len(labeled_df) < MIN_TRAINING_ROWS:
            logger.info(
                "Only %d labeled row(s) available (need %d); skipping ML training.",
                len(labeled_df),
                MIN_TRAINING_ROWS,
            )
            self.pipeline = None
            return False

        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(min_df=1, ngram_range=(1, 2))),
                ("clf", LogisticRegression(max_iter=1000)),
            ]
        )
        pipeline.fit(labeled_df["description"], labeled_df["category"])
        self.pipeline = pipeline
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipeline, self.model_path)
        logger.info("Trained ML fallback classifier on %d labeled rows.", len(labeled_df))
        return True

    def load(self) -> bool:
        if self.model_path.exists():
            self.pipeline = joblib.load(self.model_path)
            return True
        return False

    def predict(self, description: str) -> str | None:
        if self.pipeline is None:
            return None
        return str(self.pipeline.predict([description])[0])
