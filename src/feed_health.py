from __future__ import annotations

from dataclasses import dataclass

import feedparser

from .news_ingester import FeedSource


@dataclass(frozen=True)
class FeedHealthResult:
    source_name: str
    ok: bool
    message: str



def check_feed_health(source: FeedSource) -> FeedHealthResult:
    parsed = feedparser.parse(source.url)
    if getattr(parsed, "bozo", False) and not parsed.entries:
        return FeedHealthResult(source.name, False, "parse_error")
    if not parsed.entries:
        return FeedHealthResult(source.name, False, "empty_feed")
    return FeedHealthResult(source.name, True, f"entries={len(parsed.entries)}")
