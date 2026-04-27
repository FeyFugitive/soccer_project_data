# Soccer analytics — data pipeline (MVP)

Backend service for **ingestion → features → injury signals → API**, aimed at a **May 5–10** handoff to the course team.

## Quick start

From the repo root:

```bash
python3 -m pip install -r backend/requirements.txt
python3 backend/main.py
cd backend && uvicorn app.main:app --reload
```

- **Pipeline output:** `backend/data/*.csv` and `backend/data/pipeline_meta.json`
- **API docs:** http://127.0.0.1:8000/docs

## Getting real data from the internet (not the bundled sample)

FBref often returns **HTTP 403** to automated clients, so you may see `ingestion_mode: "fallback"` and fixed `m1`/`m2` rows. Two ways to get **live** data:

### Option A (recommended): football-data.org API

1. Register for a free token at [football-data.org](https://www.football-data.org/client/register).
2. In the same terminal where you run the pipeline:

```bash
export FOOTBALL_DATA_API_TOKEN="your_token_here"
python3 backend/main.py
```

Or put the token in a **`.env` file** so you do not need to `export` every time:

1. Copy `.env.example` to `.env` in the project root (next to this README) **or** in `backend/.env`.
2. Set `FOOTBALL_DATA_API_TOKEN=your_actual_token` (no quotes).
3. Run `python3 backend/main.py` as usual. `python-dotenv` loads automatically when the app starts.

3. Check the printed line: `Data source: football_data_api  |  mode: live` and `match_id` values like `fd_1234567` in `backend/data/matches.csv`.

**Player features:** with the API token, `player_features.csv` uses **real player names and ids** from the [PL scorers](https://www.football-data.org/documentation/api#competitionScorers) endpoint (`player_id` like `fdp_815`, not synthetic “Team Forward” rows). Only players on the scorers list appear; the rest of the squad would need extra endpoints.

### Injuries (Premier League)

The pipeline loads **structured injury data** from [SportsGambler PL injuries](https://www.sportsgambler.com/injuries/football/england-premier-league/) (player, team, position, return date). If that request fails, it falls back to rule-based text from general sports pages.

### Option B: FBref HTML

Run from a network where `curl -I` to the schedule URL returns **200** (home Wi‑Fi often works; some campus networks block or alter scraping). The pipeline will use FBref if the API token is not set and the request succeeds.

- **Local sample only:** `ingestion_mode: fallback` and `m1`/`m2` in `matches.csv` means no live source succeeded on that run.

## Useful endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness |
| `GET /health/pipeline` | Last run metadata + CSV timestamps |
| `GET /features/player/{player_id}` | Player lambda + aggregates |
| `GET /features/match/{match_id}` | Home/away team strength for that match |
| `GET /injuries` | Rule-based injury/suspension records |

## May 5 checklist

- [ ] Run `python3 backend/main.py` and confirm `pipeline_meta.json` shows `ingestion_mode: live` on a machine with network (or document why fallback was used).
- [ ] Spot-check `matches.csv` and `team_features.csv` for the target league/week.
- [ ] Save a dated copy of `backend/data/` for the professor bundle.
- [ ] Demo: `curl -s http://127.0.0.1:8000/health/pipeline` and one feature endpoint.

## Tests

```bash
cd backend && python3 -m pytest tests/ -q
```

If `pytest` is missing: `python3 -m pip install pytest`.
