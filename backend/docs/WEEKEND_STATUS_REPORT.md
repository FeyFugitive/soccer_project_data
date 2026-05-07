# Weekend release status — odds expansion

## Scope delivered

- **Canonical odds schema** (`CanonicalOddsRow`) with decimal price, market `h2h`, selections `home` / `draw` / `away`, and provenance (`source_provider`, `bookmaker_*`, `source_url`, `captured_at`).
- **League registry** (`backend/data/registry/leagues.json`): EPL + La Liga, Bundesliga, Serie A, Ligue 1 with ESPN slug + optional The Odds API sport key.
- **Ingestion**: ESPN scoreboard embedded moneylines (primary) + optional The Odds API (keyed); retries inside adapters; validation + dedupe in aggregate; pipeline writes CSV + `odds_meta.json`.
- **API**: `GET /v1/odds/match/{match_key}`, `GET /v1/odds/league/{league_id}`, `GET /health/odds`.

## Known limitations

- **`match_key`** values are **provider-specific** (`espn_<id>` from ESPN, `tao_<id>` from The Odds API). Aligning to internal `match_id` from `matches.csv` requires a separate mapping layer (team aliases + kickoff), planned as follow-on work.
- **ESPN** availability of `competitions[].odds` varies by league window and ESPN’s own coverage; treat **`ODDS_API_KEY`** as the redundancy path when embeds are empty.
- **No production bookmaker HTML scraper** is shipped by default; see `BETTING_SOURCES.md` for compliance-first rationale.

## Handoff for modeling team

- Use **`price_decimal`** as the baseline; implied probability = `1 / price_decimal` (normalize over outcomes if needed).
- Prefer **`source_provider`** + **`bookmaker_title`** when auditing line provenance.
