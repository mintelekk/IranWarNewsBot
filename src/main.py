from __future__ import annotations

from flask import Flask, request

from .command_handlers import CommandHandlers
from .command_router import CommandRouter
from .db import Database
from .llm_provider import OpenAILLMProvider
from .news_ingester import NewsIngester
from .schedule_manager import ScheduleManager
from .scheduler import BotScheduler
from .settings import load_settings
from .summarizer import Summarizer
from .whatsapp_sender import WhatsAppSender


class Application:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.db = Database(self.settings.database_path)
        self.schedule_manager = ScheduleManager(self.db)
        self.handlers = CommandHandlers(
            db=self.db,
            schedule_manager=self.schedule_manager,
            default_timezone=self.settings.timezone_default,
        )
        self.router = CommandRouter(self.handlers)
        self.ingester = NewsIngester(
            feed_config_path=self.settings.database_path.parent.parent / "config" / "feeds.json",
            timeout_seconds=self.settings.feed_fetch_timeout_seconds,
        )
        self.llm = OpenAILLMProvider(
            api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
        )
        self.summarizer = Summarizer(
            db=self.db,
            llm=self.llm,
            monthly_budget_usd=self.settings.monthly_ai_budget_usd,
        )
        self.sender = WhatsAppSender(
            account_sid=self.settings.twilio_account_sid,
            auth_token=self.settings.twilio_auth_token,
            from_number=self.settings.twilio_whatsapp_from,
            dry_run=self.settings.dry_run,
        )
        self.bot_scheduler = BotScheduler(
            db=self.db,
            ingester=self.ingester,
            summarizer=self.summarizer,
            sender=self.sender,
            max_articles_per_digest=self.settings.max_articles_per_digest,
        )

    def create_flask_app(self) -> Flask:
        app = Flask(__name__)

        @app.get("/health")
        def health() -> tuple[str, int]:
            return "ok", 200

        @app.post("/webhook/whatsapp")
        def webhook_whatsapp() -> tuple[str, int]:
            from_number = request.form.get("From", "").strip()
            body = request.form.get("Body", "").strip()
            response = self.router.route(from_number, body)
            self.db.log_command(from_number, body, response.text)
            if response.reload_scheduler:
                self.bot_scheduler.reload_schedules()
            self.sender.send_message(from_number, response.text)
            return "", 204

        return app



def main() -> None:
    application = Application()
    application.bot_scheduler.start()
    app = application.create_flask_app()
    app.run(host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()
