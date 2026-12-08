from datetime import date

import pandas as pd

from ..ml.features import fixture_features


def get_fixture_features(
    league: str, home_team: str, away_team: str, match_date: date
) -> pd.DataFrame:
    """Return deterministic mock data; TODO: plug in API-Football key/provider here."""
    # TODO: Fetch recent form, xG, head-to-head and injuries from API-Football.
    # TODO: Import historical fixtures from Football-Data.co.uk when configured.
    return fixture_features(home_team, away_team, league, match_date)
