from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

from .features import FEATURE_COLUMNS, generate_sample_matches

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "sample_matches.csv"
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"


def train_model() -> dict:
    if DATA_PATH.exists():
        data = pd.read_csv(DATA_PATH)
    else:
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = generate_sample_matches()
        data.to_csv(DATA_PATH, index=False)

    if len(data) < 100 or not set(FEATURE_COLUMNS).issubset(data.columns):
        raise ValueError("Training data must contain at least 100 rows and all feature columns.")

    features = data[FEATURE_COLUMNS].astype(float)
    encoder = LabelEncoder().fit(["away", "draw", "home"])
    result_labels = encoder.transform(data["result"].astype(str))

    try:
        from xgboost import XGBClassifier

        result_model = XGBClassifier(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.06,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=2,
        )
        result_model.fit(features, result_labels)
        model_family = "XGBoost"
    except ImportError:
        result_model = RandomForestClassifier(n_estimators=160, min_samples_leaf=4, random_state=42)
        result_model.fit(features, result_labels)
        model_family = "scikit-learn fallback"

    def fit_binary(target: str):
        labels = data[target].astype(int)
        model = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, random_state=42)
        model.fit(features, labels)
        return model

    artifact = {
        "result_model": result_model,
        "result_encoder": encoder,
        "over_model": fit_binary("over_2_5"),
        "btts_model": fit_binary("btts_yes"),
        "feature_columns": FEATURE_COLUMNS,
        "model_family": model_family,
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)
    return {"rows": len(data), "model_family": model_family, "path": str(MODEL_PATH)}


if __name__ == "__main__":
    print(train_model())
