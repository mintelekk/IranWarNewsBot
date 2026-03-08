from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import feedparser


@dataclass(frozen=True)
class Article:
    source: str
    title: str
    link: str
    excerpt: str


@dataclass(frozen=True)
class FeedSource:
    name: str
    url: str
    status: str


class NewsIngester:
    def __init__(self, feed_config_path: Path, timeout_seconds: int) -> None:
        self.feed_config_path = feed_config_path
        self.timeout_seconds = timeout_seconds

    def load_sources(self) -> list[FeedSource]:
        raw = json.loads(self.feed_config_path.read_text(encoding="utf-8"))
        return [
            FeedSource(
                name=item["name"],
                url=item["url"],
                status=item.get("status", "pending"),
            )
            for item in raw
        ]

    def fetch_articles(self) -> list[Article]:
        articles: list[Article] = []
        for source in self.load_sources():
            if source.status != "active":
                continue
            feed = feedparser.parse(source.url)
            if getattr(feed, "bozo", False) and not feed.entries:
                continue
            for entry in feed.entries:
                title = str(entry.get("title", "")).strip()
                link = str(entry.get("link", "")).strip()
                if not title or not link:
                    continue
                excerpt = str(entry.get("summary", "")).replace("\n", " ").strip()
                articles.append(
                    Article(
                        source=source.name,
                        title=title,
                        link=link,
                        excerpt=excerpt,
                    )
                )
        return articles
