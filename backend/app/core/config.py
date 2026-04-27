from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None  # type: ignore[assignment, misc]

BASE_DIR = Path(__file__).resolve().parents[2]
# Repo root = parent of `backend/` (e.g. Soccer/) — load .env from either place
_REPO_ROOT = BASE_DIR.parent

if load_dotenv is not None:
    load_dotenv(_REPO_ROOT / ".env")
    load_dotenv(BASE_DIR / ".env", override=True)

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

MATCHES_CSV = DATA_DIR / "matches.csv"
PLAYER_STATS_CSV = DATA_DIR / "player_stats.csv"
PLAYER_FEATURES_CSV = DATA_DIR / "player_features.csv"
TEAM_FEATURES_CSV = DATA_DIR / "team_features.csv"
INJURIES_CSV = DATA_DIR / "injuries.csv"
PIPELINE_META_JSON = DATA_DIR / "pipeline_meta.json"
