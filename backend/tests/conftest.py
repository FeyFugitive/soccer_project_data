import sys
from pathlib import Path

# Allow `from app...` when running pytest from repo root or from backend/.
_backend = Path(__file__).resolve().parents[1]
if str(_backend) not in sys.path:
    sys.path.insert(0, str(_backend))
