from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

LEAGUES = (
    "Premier League",
    "La Liga",
    "PSL",
    "Champions League",
    "Serie A",
)


class PredictionRequest(BaseModel):
    league: str = Field(min_length=2, max_length=80)
    home_team: str = Field(min_length=2, max_length=100)
    away_team: str = Field(min_length=2, max_length=100)
    match_date: date

    @model_validator(mode="after")
    def teams_must_differ(self):
        if self.home_team.strip().casefold() == self.away_team.strip().casefold():
            raise ValueError("Home and away teams must be different.")
        if self.league not in LEAGUES:
            raise ValueError(f"League must be one of: {', '.join(LEAGUES)}.")
        return self


class SignalResponse(BaseModel):
    id: int
    signal: str
    reason: str
    suggested_stake: str = "2% of bankroll"
    match: str
    league: str
    match_date: date


class HistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    signal: str
    result: Literal["Won", "Lost", "Pending"]
    reason: str
    created_at: datetime
    match: str
    league: str


class HistoryResponse(BaseModel):
    signals: list[HistoryEntry]
    win_rate: float | None
    settled: int
