from __future__ import annotations

from datetime import datetime

from .news_ingester import Article



def compose_digest(
    articles: list[Article],
    summaries_by_link: dict[str, str],
    timezone_name: str,
    max_length: int = 1500,
) -> str:
    parts: list[str] = [f"News update ({timezone_name})"]

    for idx, article in enumerate(articles, start=1):
        summary = summaries_by_link.get(article.link) or article.excerpt[:180]
        parts.append(f"{idx}. {article.title}")
        parts.append(summary[:240])
        parts.append(article.link)
        parts.append("")

    parts.append(f"Generated at {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    message = "\n".join(parts)
    if len(message) <= max_length:
        return message
    return message[: max_length - 4] + "..."
