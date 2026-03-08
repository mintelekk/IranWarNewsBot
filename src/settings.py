from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class AppSettings:
    openai_api_key: str
    openai_model: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_from: str
    admin_whatsapp_numbers: set[str]
    database_path: Path
    monthly_ai_budget_usd: float
    timezone_default: str
    max_articles_per_digest: int
    feed_fetch_timeout_seconds: int
    dry_run: bool



def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}



def load_settings() -> AppSettings:
    load_dotenv()

    admin_raw = os.getenv("ADMIN_WHATSAPP_NUMBERS", "")
    admin_numbers = {
        number.strip()
        for number in admin_raw.split(",")
        if number.strip()
    }

    database_path = Path(os.getenv("DATABASE_PATH", "data/bot.db"))

    return AppSettings(
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
        twilio_whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM", ""),
        admin_whatsapp_numbers=admin_numbers,
        database_path=database_path,
        monthly_ai_budget_usd=float(os.getenv("MONTHLY_AI_BUDGET_USD", "2.0")),
        timezone_default=os.getenv("TIMEZONE_DEFAULT", "UTC"),
        max_articles_per_digest=int(os.getenv("MAX_ARTICLES_PER_DIGEST", "5")),
        feed_fetch_timeout_seconds=int(os.getenv("FEED_FETCH_TIMEOUT_SECONDS", "12")),
        dry_run=_to_bool(os.getenv("DRY_RUN"), default=True),
    )
