import hashlib
from datetime import date

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "home_strength",
    "away_strength",
    "home_form",
    "away_form",
    "home_advantage",
    "h2h",
    "xg_home",
    "xg_away",
    "injuries_home",
    "injuries_away",
]

TEAM_RATINGS = {
    "arsenal": 0.82,
    "chelsea": 0.75,
    "manchester city": 0.91,
    "liverpool": 0.88,
    "manchester united": 0.77,
    "tottenham hotspur": 0.76,
    "real madrid": 0.92,
    "barcelona": 0.88,
    "bayern munich": 0.91,
    "psg": 0.88,
    "mamelodi sundowns": 0.84,
    "orlando pirates": 0.75,
    "kaizer chiefs": 0.69,
}


def _stable_unit(text: str) -> float:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") / 0xFFFFFFFF


def team_rating(name: str) -> float:
    return TEAM_RATINGS.get(name.strip().casefold(), 0.55 + _stable_unit(name.casefold()) * 0.25)


def fixture_features(
    home_team: str,
    away_team: str,
    league: str,
    match_date: date,
) -> pd.DataFrame:
    """Create reproducible offline features; replace with provider data when available."""
    seed = f"{league}:{home_team.casefold()}:{away_team.casefold()}:{match_date.isoformat()}"
    home = team_rating(home_team)
    away = team_rating(away_team)
    form_home = 0.35 + _stable_unit(f"{seed}:home-form") * 0.55
    form_away = 0.35 + _stable_unit(f"{seed}:away-form") * 0.55
    row = {
        "home_strength": home,
        "away_strength": away,
        "home_form": form_home,
        "away_form": form_away,
        "home_advantage": 1.0,
        "h2h": (home - away) * 0.25,
        "xg_home": 0.85 + home * 1.55 + (form_home - 0.6) * 0.6,
        "xg_away": 0.65 + away * 1.5 + (form_away - 0.6) * 0.55,
        "injuries_home": _stable_unit(f"{seed}:home-injuries") * 0.35,
        "injuries_away": _stable_unit(f"{seed}:away-injuries") * 0.35,
    }
    return pd.DataFrame([row], columns=FEATURE_COLUMNS, dtype=np.float64)


def generate_sample_matches(rows: int = 600, seed: int = 2026) -> pd.DataFrame:
    """Generate fictional historical fixtures for an offline demo, not real results."""
    rng = np.random.default_rng(seed)
    home_strength = rng.uniform(0.35, 0.95, rows)
    away_strength = rng.uniform(0.35, 0.95, rows)
    home_form = rng.uniform(0.2, 1.0, rows)
    away_form = rng.uniform(0.2, 1.0, rows)
    home_advantage = np.ones(rows)
    h2h = (home_strength - away_strength) * 0.25 + rng.normal(0, 0.08, rows)
    injuries_home = rng.uniform(0, 0.5, rows)
    injuries_away = rng.uniform(0, 0.5, rows)
    xg_home = np.clip(
        0.5 + 1.1 * home_strength + 0.35 * home_form + 0.38 - injuries_home,
        0.25,
        3.8,
    )
    xg_away = np.clip(
        0.45 + 1.1 * away_strength + 0.35 * away_form - injuries_away,
        0.2,
        3.5,
    )
    home_goals = rng.poisson(xg_home)
    away_goals = rng.poisson(xg_away)
    result = np.where(home_goals > away_goals, "home", np.where(home_goals == away_goals, "draw", "away"))
    total_goals = home_goals + away_goals
    return pd.DataFrame(
        {
            "home_strength": home_strength,
            "away_strength": away_strength,
            "home_form": home_form,
            "away_form": away_form,
            "home_advantage": home_advantage,
            "h2h": h2h,
            "xg_home": xg_home,
            "xg_away": xg_away,
            "injuries_home": injuries_home,
            "injuries_away": injuries_away,
            "result": result,
            "over_2_5": (total_goals > 2.5).astype(int),
            "btts_yes": ((home_goals > 0) & (away_goals > 0)).astype(int),
        }
    )
