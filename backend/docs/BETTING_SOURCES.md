# Betting / odds data sources

This project ingests **normalized head-to-head (`h2h`) odds** for the Premier League and Top 5 European leagues using a **hybrid** approach aligned with coursework constraints:

| Layer | Adapter | What it does | Compliance notes |
|-------|---------|----------------|------------------|
| Primary (no API key) | `EspnScoreboardOddsAdapter` | Reads **public ESPN scoreboard JSON** where embedded provider blocks include moneyline (often DraftKings American odds). | Use only if your instructor/program permits reliance on **public ESPN endpoints** for academic analytics—not commercial redistribution of sportsbook lines. |
| Optional (API key) | `TheOddsApiAdapter` | Calls **[The Odds API](https://the-odds-api.com/)** `v4` with `markets=h2h` and `oddsFormat=decimal`. | Requires **`ODDS_API_KEY`** and adherence to **their** pricing/terms. Suitable when scraping betting sites is disallowed. |

## Pilot “bookmaker site” posture

Direct HTML scraping of retail bookmaker domains was **not** activated by default: selectors break often and **Terms of Service / robots.txt** vary by operator and jurisdiction. For a pilot scraper, the course team should:

1. Pick **one** operator explicitly approved by the instructor.
2. Record **ToS / robots.txt summary** and whether use is **research-only**.
3. Implement an isolated module under `app/ingestion/bookmakers/` with **fixture-based tests** (no live network in CI).

Until then, **ESPN embedded lines + optional The Odds API** provide an end-to-end odds path without brittle DOM parsers.

## Environment

- `ODDS_API_KEY` — optional; when unset, The Odds API adapter is skipped (see `.env.example`).
