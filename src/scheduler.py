from __future__ import annotations

import hashlib
from collections import defaultdict

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .db import Database, Recipient
from .dedup import article_hash, unique_articles
from .message_composer import compose_digest
from .news_ingester import NewsIngester
from .summarizer import Summarizer
from .whatsapp_sender import WhatsAppSender


class BotScheduler:
    def __init__(
        self,
        db: Database,
        ingester: NewsIngester,
        summarizer: Summarizer,
        sender: WhatsAppSender,
        max_articles_per_digest: int,
    ) -> None:
        self.db = db
        self.ingester = ingester
        self.summarizer = summarizer
        self.sender = sender
        self.max_articles_per_digest = max_articles_per_digest
        self.scheduler = BackgroundScheduler(timezone="UTC")

    def start(self) -> None:
        self.reload_schedules()
        self.scheduler.start()

    def shutdown(self) -> None:
        self.scheduler.shutdown(wait=False)

    def reload_schedules(self) -> None:
        self.scheduler.remove_all_jobs()
        for recipient in self.db.list_recipients():
            if not recipient.enabled:
                continue
            schedules = self.db.get_schedules(recipient.id)
            for schedule in schedules:
                hour, minute = schedule.send_time.split(":")
                job_id = f"send-{recipient.id}-{schedule.send_time}"
                self.scheduler.add_job(
                    func=self.send_digest_for_recipient,
                    trigger=CronTrigger(
                        hour=int(hour),
                        minute=int(minute),
                        timezone=recipient.timezone_name,
                    ),
                    args=[recipient],
                    id=job_id,
                    replace_existing=True,
                    misfire_grace_time=120,
                )

    def send_digest_for_recipient(self, recipient: Recipient) -> None:
        articles = unique_articles(self.ingester.fetch_articles())
        if not articles:
            return

        selected = articles[: self.max_articles_per_digest]
        summaries: dict[str, str] = {}
        for article in selected:
            summaries[article.link] = self.summarizer.summarize_article(article)

        message = compose_digest(selected, summaries, recipient.timezone_name)
        digest_key = self._digest_hash(selected)
        if self.db.has_sent_content_hash(recipient.id, digest_key):
            return

        try:
            sid = self.sender.send_message(recipient.phone_number, message)
            self.db.log_send_result(recipient.id, digest_key, status="sent", twilio_sid=sid)
        except Exception as exc:
            self.db.log_send_result(recipient.id, digest_key, status="failed", error_message=str(exc))

    @staticmethod
    def _digest_hash(articles: list) -> str:
        payload = "|".join(article_hash(article) for article in articles).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def preview_next_runs(self) -> dict[int, list[str]]:
        output: dict[int, list[str]] = defaultdict(list)
        for job in self.scheduler.get_jobs():
            rid = int(job.id.split("-")[1])
            output[rid].append(str(job.next_run_time))
        return dict(output)
