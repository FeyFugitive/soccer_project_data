from __future__ import annotations

import json
from typing import Any, Dict

import pandas as pd

from app.core.config import ODDS_META_JSON, ODDS_SNAPSHOTS_CSV


def load_odds_meta() -> Dict[str, Any]:
    if not ODDS_META_JSON.exists():
        return {}
    try:
        return json.loads(ODDS_META_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"error": "invalid_odds_meta_json"}


def load_odds_df() -> pd.DataFrame:
    if not ODDS_SNAPSHOTS_CSV.exists():
        return pd.DataFrame()
    return pd.read_csv(ODDS_SNAPSHOTS_CSV)


def sanitize_records(records: list[dict]) -> list[dict]:
    for r in records:
        for k, v in list(r.items()):
            if pd.isna(v):
                r[k] = None
    return records
