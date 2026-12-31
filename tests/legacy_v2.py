"""Availability of the withdrawn V2 artifacts used by historical tests."""

from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / "vercel-app"
CHAMPION_AVAILABLE = (APP_DIR / "models" / "champion_churn_model.joblib").is_file()
REASON = "Historical V2 artifacts are withdrawn from V4 pending provenance verification."
