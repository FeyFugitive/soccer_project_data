from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import pandas as pd

from app.core.config import INJURIES_CSV, MATCHES_CSV, PIPELINE_META_JSON, PLAYER_FEATURES_CSV, PLAYER_STATS_CSV, TEAM_FEATURES_CSV
from app.features.feature_engineering import compute_player_lambda, compute_team_strength
from app.ingestion.fbref_ingestor import fetch_match_and_player_data
from app.news.injury_extractor import build_injury_dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_full_pipeline() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, dict], Dict[str, dict], List[dict], Dict[str, Any]]:
    logger.info("Step 1/4: Fetching match and player data")
    matches_df, player_stats_df, ingest_meta = fetch_match_and_player_data()

    logger.info("Step 2/4: Saving raw outputs")
    matches_df.to_csv(MATCHES_CSV, index=False)
    player_stats_df.to_csv(PLAYER_STATS_CSV, index=False)

    logger.info("Step 3/4: Computing features")
    player_features = compute_player_lambda(player_stats_df)
    team_features = compute_team_strength(matches_df)

    pd.DataFrame(player_features.values()).to_csv(PLAYER_FEATURES_CSV, index=False)
    pd.DataFrame(team_features.values()).to_csv(TEAM_FEATURES_CSV, index=False)

    logger.info("Step 4/4: Extracting injury data")
    injuries = build_injury_dataset()
    pd.DataFrame(injuries).to_csv(INJURIES_CSV, index=False)

    inj_src = "empty"
    if injuries:
        inj_src = "sportsgambler" if (injuries[0].get("keyword") == "sportsgambler") else "news_keywords"

    meta: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ingestion": ingest_meta,
        "injury_source": inj_src,
        "counts": {
            "matches": len(matches_df),
            "player_stat_rows": len(player_stats_df),
            "player_features": len(player_features),
            "team_features": len(team_features),
            "injury_records": len(injuries),
        },
    }
    PIPELINE_META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    logger.info(
        "Pipeline finished: %s matches, %s player rows, %s player features, %s teams, %s injuries (mode=%s)",
        len(matches_df),
        len(player_stats_df),
        len(player_features),
        len(team_features),
        len(injuries),
        ingest_meta.get("ingestion_mode"),
    )

    return matches_df, player_stats_df, player_features, team_features, injuries, ingest_meta
