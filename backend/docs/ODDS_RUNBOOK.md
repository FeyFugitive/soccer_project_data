# Odds ingestion runbook

## Prerequisites

- Python deps from `backend/requirements.txt`.
- Optional: `ODDS_API_KEY` in `.env` (repo root or `backend/`) for The Odds API fill-in bookmakers.

## Refresh snapshots

From the `backend/` directory:

```bash
python -m app.pipeline.run_pipeline
```

Artifacts:

- `backend/data/odds_snapshots.csv` — canonical rows (`match_key`, `league_id`, `market=h2h`, `selection`, `price_decimal`, provenance).
- `backend/data/odds_meta.json` — adapter stats, errors, `captured_at_latest`.
- `backend/data/pipeline_meta.json` — includes `odds` subsection and `counts.odds_rows`.

## API smoke checks

Start the API (example):

```bash
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then:

- `GET http://127.0.0.1:8000/health/odds` — freshness and rows per `league_id`.
- `GET http://127.0.0.1:8000/v1/odds/league/epl` — league slice (optional `?date=YYYY-MM-DD`).
- `GET http://127.0.0.1:8000/v1/odds/match/espn_<EVENT_ID>` — rows for one ESPN event key when present in CSV.

Sample payloads also live under `backend/docs/samples/`.

## Weekend checklist

1. Run pipeline once before demos; confirm `counts.odds_rows` > 0 for EPL at minimum.
2. Spot-check `/health/odds` `captured_at_latest` is recent.
3. If ESPN embed is sparse for a league, set `ODDS_API_KEY` and re-run to merge decimal quotes.
