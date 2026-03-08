from pathlib import Path

from src.db import Database


def test_monthly_budget_tracking(tmp_path: Path) -> None:
    db = Database(tmp_path / "bot.db")
    assert db.current_month_ai_spend_usd() == 0.0
    db.record_ai_cost(usd=0.25, tokens_in=1000, tokens_out=500)
    db.record_ai_cost(usd=0.50, tokens_in=2000, tokens_out=1000)
    assert db.current_month_ai_spend_usd() == 0.75
