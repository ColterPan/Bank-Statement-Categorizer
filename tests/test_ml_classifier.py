import pandas as pd

from categorizer.ml_classifier import MIN_TRAINING_ROWS, MLClassifier


def make_labeled_df(n_per_category: int = 30) -> pd.DataFrame:
    rows = []
    categories = {
        "Groceries": ["WHOLE FOODS MARKET", "KROGER STORE", "SAFEWAY #12", "TRADER JOES"],
        "Dining": ["STARBUCKS COFFEE", "MCDONALDS", "CHIPOTLE GRILL", "DOORDASH ORDER"],
    }
    for category, descriptions in categories.items():
        for i in range(n_per_category):
            rows.append({"description": descriptions[i % len(descriptions)], "category": category})
    return pd.DataFrame(rows)


def test_train_below_threshold_does_not_train(tmp_path):
    clf = MLClassifier(model_path=tmp_path / "model.joblib")
    tiny_df = pd.DataFrame(
        {"description": ["STARBUCKS COFFEE"], "category": ["Dining"]}
    )
    assert len(tiny_df) < MIN_TRAINING_ROWS
    trained = clf.train(tiny_df)
    assert trained is False
    assert clf.is_available() is False
    assert clf.predict("STARBUCKS COFFEE") is None


def test_train_above_threshold_trains_and_predicts(tmp_path):
    clf = MLClassifier(model_path=tmp_path / "model.joblib")
    df = make_labeled_df(n_per_category=30)
    assert len(df) >= MIN_TRAINING_ROWS
    trained = clf.train(df)
    assert trained is True
    assert clf.is_available() is True

    prediction = clf.predict("STARBUCKS COFFEE SHOP DOWNTOWN")
    assert prediction == "Dining"


def test_save_and_load_roundtrip(tmp_path):
    model_path = tmp_path / "model.joblib"
    clf = MLClassifier(model_path=model_path)
    df = make_labeled_df(n_per_category=30)
    clf.train(df)
    assert model_path.exists()

    reloaded = MLClassifier(model_path=model_path)
    assert reloaded.load() is True
    assert reloaded.predict("KROGER STORE") == "Groceries"
