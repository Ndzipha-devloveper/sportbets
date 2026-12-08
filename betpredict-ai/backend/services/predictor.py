from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ..ml.features import FEATURE_COLUMNS
from .odds_service import expected_value, mock_odds

MODEL_PATH = Path(__file__).resolve().parents[1] / "ml" / "model.pkl"

SIGNAL_LABELS = {
    ("1X2", "home"): ("HOME WIN", "Arsenal"),
    ("1X2", "draw"): ("DRAW", "the match"),
    ("1X2", "away"): ("AWAY WIN", "Chelsea"),
    ("Goals", "over"): ("OVER 2.5 GOALS", "both teams"),
    ("Goals", "under"): ("UNDER 2.5 GOALS", "both teams"),
    ("BTTS", "btts_yes"): ("BTTS YES", "both teams"),
    ("BTTS", "btts_no"): ("BTTS NO", "both teams"),
}


def load_model():
    if not MODEL_PATH.exists():
        from ..ml.train_model import train_model

        train_model()
    return joblib.load(MODEL_PATH)


def _probabilities(model: dict, features: pd.DataFrame) -> dict[str, float]:
    result_values = model["result_model"].predict_proba(features)[0]
    result_probabilities = {
        label: float(result_values[index])
        for index, label in enumerate(model["result_encoder"].classes_)
    }
    over = float(model["over_model"].predict_proba(features)[0][1])
    btts_yes = float(model["btts_model"].predict_proba(features)[0][1])
    return {
        **result_probabilities,
        "over": over,
        "under": 1 - over,
        "btts_yes": btts_yes,
        "btts_no": 1 - btts_yes,
    }


def predict_signal(features: pd.DataFrame, home_team: str, away_team: str) -> dict:
    model = load_model()
    features = features[FEATURE_COLUMNS]
    probabilities = _probabilities(model, features)
    odds = mock_odds(probabilities)
    markets = [
        ("1X2", "home"),
        ("1X2", "draw"),
        ("1X2", "away"),
        ("Goals", "over"),
        ("Goals", "under"),
        ("BTTS", "btts_yes"),
        ("BTTS", "btts_no"),
    ]
    ranked = sorted(
        (
            (expected_value(probabilities[selection], odds[selection]), market, selection)
            for market, selection in markets
        ),
        reverse=True,
    )
    best_value, market, selection = ranked[0]
    if best_value < 0.04:
        return {
            "signal": "NO BET - SKIP THIS MATCH",
            "reason": "No available mock price clears the minimum value threshold.",
            "market": "none",
            "selection": "none",
            "value": best_value,
        }

    strength, detail_team = SIGNAL_LABELS[(market, selection)]
    selected_probability = probabilities[selection]
    confidence = "STRONG BET" if best_value > 0.08 and selected_probability >= 0.58 else "MEDIUM BET"
    if selection == "home":
        detail_team = home_team
        reason = f"{home_team} has the stronger modeled form and home advantage."
    elif selection == "away":
        detail_team = away_team
        reason = f"{away_team} has the stronger modeled rating for this matchup."
    elif selection in ("over", "under"):
        reason = f"Mock xG estimates are {features.iloc[0]['xg_home']:.1f} home and {features.iloc[0]['xg_away']:.1f} away."
    elif selection == "btts_yes":
        reason = f"Both sides show attacking potential in the offline form model."
    elif selection == "btts_no":
        reason = f"The offline model expects at least one side to be held scoreless."
    else:
        reason = "The offline model sees closely matched teams."

    return {
        "signal": f"BET: {strength} - {confidence}",
        "reason": reason,
        "market": market,
        "selection": selection,
        "value": best_value,
    }
