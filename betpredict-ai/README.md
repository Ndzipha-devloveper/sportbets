# BetPredict AI

A local, offline-first football prediction demo with a FastAPI API, SQLite signal history, a small ML model, and a responsive dark-mode frontend. The included fixtures are **synthetic** and the odds are mock prices: this project is not a source of real betting advice, and its output is not evidence of profitable predictions.

## Requirements

- Python 3.11 or newer
- Internet access for the first dependency installation (the app itself runs offline)

## Install and run

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). On first prediction, the app trains and saves `backend/ml/model.pkl` from the bundled synthetic fixtures if no model file exists. To use the training page or retrain via the API, select **Admin / train**. API docs are available at `/docs`.

The API is also runnable from the workspace parent with:

```bash
cd betpredict-ai
uvicorn backend.main:app --reload
```

## API

- `GET /api/health` — service status
- `POST /api/predict` — accepts `league`, `home_team`, `away_team`, and ISO `match_date`
- `GET /api/history` — recent signals and settled win rate (no results are settled automatically)
- `POST /api/train` — retrain using `data/sample_matches.csv`

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"league":"Premier League","home_team":"Arsenal","away_team":"Chelsea","match_date":"2026-12-10"}'
```

## Data and configuration

- `data/sample_matches.csv` contains 600 fictional match rows for offline training.
- Mock form, ratings, xG and injury features are generated locally in `backend/ml/features.py`.
- `backend/services/data_fetcher.py` marks where API-Football and Football-Data.co.uk integrations can be added. An API-Football key is not needed for the demo.
- SQLite is the default store at `backend/betpredict.db`. Copy `backend/.env.example` to `backend/.env` to configure the database. For PostgreSQL, configure a SQLAlchemy PostgreSQL URL and install an appropriate driver.
- Odds are locally derived mock prices in `backend/services/odds_service.py`; connect a licensed odds provider before using real prices.
- The model uses XGBoost for the 1X2 outcome if available and scikit-learn for goal/BTTS models. A scikit-learn fallback is used if XGBoost is unavailable. LightGBM is included as a dependency for future model experiments.
- Stake text is a fixed display example, not personalized staking advice.

## Suggested VS Code extensions

Python, Pylance, FastAPI, Tailwind CSS IntelliSense, SQLite Viewer, Prettier.

Predictions are for informational purposes only. No guarantee of winning. Bet responsibly. 18+
