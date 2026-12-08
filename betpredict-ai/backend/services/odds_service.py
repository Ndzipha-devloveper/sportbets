from collections.abc import Mapping


def mock_odds(probabilities: Mapping[str, float]) -> dict[str, float]:
    """Return stable demo odds with an approximate bookmaker margin."""
    base = {
        "home": 1.0 / max(probabilities["home"], 0.08),
        "draw": 1.0 / max(probabilities["draw"], 0.08),
        "away": 1.0 / max(probabilities["away"], 0.08),
        "over": 1.0 / max(probabilities["over"], 0.08),
        "under": 1.0 / max(probabilities["under"], 0.08),
        "btts_yes": 1.0 / max(probabilities["btts_yes"], 0.08),
        "btts_no": 1.0 / max(probabilities["btts_no"], 0.08),
    }
    # Apply a small margin. Replace these mock prices with a licensed odds provider.
    return {market: round(max(1.05, odd * 0.93), 2) for market, odd in base.items()}


def expected_value(probability: float, decimal_odds: float) -> float:
    return probability * decimal_odds - 1.0
