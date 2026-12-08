from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .ml.train_model import train_model
from .models import Match, Prediction
from .schemas import HistoryEntry, HistoryResponse, PredictionRequest, SignalResponse
from .services.data_fetcher import get_fixture_features
from .services.predictor import predict_signal

Base.metadata.create_all(bind=engine)
app = FastAPI(title="BetPredict AI", version="1.0.0")
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "offline-demo"}


@app.post("/api/predict", response_model=SignalResponse)
def create_prediction(payload: PredictionRequest, db: Session = Depends(get_db)):
    try:
        features = get_fixture_features(
            payload.league, payload.home_team, payload.away_team, payload.match_date
        )
        result = predict_signal(features, payload.home_team, payload.away_team)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=500, detail=f"Prediction unavailable: {exc}") from exc

    match = Match(
        league=payload.league,
        home_team=payload.home_team.strip(),
        away_team=payload.away_team.strip(),
        match_date=payload.match_date,
    )
    match.prediction = Prediction(
        signal=result["signal"],
        market=result["market"],
        selection=result["selection"],
        reason=result["reason"],
        value=result["value"],
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return SignalResponse(
        id=match.prediction.id,
        signal=result["signal"],
        reason=result["reason"],
        match=f"{match.home_team} vs {match.away_team}",
        league=match.league,
        match_date=match.match_date,
    )


@app.get("/api/history", response_model=HistoryResponse)
def get_history(db: Session = Depends(get_db)):
    predictions = db.scalars(
        select(Prediction)
        .options(joinedload(Prediction.match))
        .order_by(desc(Prediction.created_at))
        .limit(100)
    ).all()
    settled = [prediction for prediction in predictions if prediction.result in ("Won", "Lost")]
    win_rate = (
        round(sum(prediction.result == "Won" for prediction in settled) / len(settled) * 100, 1)
        if settled
        else None
    )
    return HistoryResponse(
        signals=[
            HistoryEntry(
                id=prediction.id,
                signal=prediction.signal,
                result=prediction.result,
                reason=prediction.reason,
                created_at=prediction.created_at,
                match=f"{prediction.match.home_team} vs {prediction.match.away_team}",
                league=prediction.match.league,
            )
            for prediction in predictions
        ],
        win_rate=win_rate,
        settled=len(settled),
    )


@app.post("/api/train")
def retrain():
    try:
        return train_model()
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=500, detail=f"Model training failed: {exc}") from exc
