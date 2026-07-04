"""Deterministic keyword-based categorization, driven by config/rules.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from .schema import Transaction

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "rules.yaml"


class RulesEngine:
    def __init__(self, rules_path: str | Path = DEFAULT_RULES_PATH):
        with open(rules_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)

        # Preserve category order from the YAML file: first match wins.
        self.category_keywords: list[tuple[str, list[str]]] = [
            (category, [kw.lower() for kw in (spec.get("keywords") or [])])
            for category, spec in (config.get("categories") or {}).items()
        ]
        self.fallback_positive_amount_category = config.get("fallback_positive_amount_category")
        self.unmatched_category = config.get("unmatched_category", "Uncategorized")

    def categorize(self, transaction: Transaction) -> str | None:
        """Return a category name if a rule matches, else None."""
        description_lower = transaction.description.lower()

        for category, keywords in self.category_keywords:
            if any(keyword in description_lower for keyword in keywords):
                return category

        if transaction.amount > 0 and self.fallback_positive_amount_category:
            return self.fallback_positive_amount_category

        return None
