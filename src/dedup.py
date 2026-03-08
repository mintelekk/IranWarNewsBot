from __future__ import annotations

import hashlib

from .news_ingester import Article



def article_hash(article: Article) -> str:
    key = f"{article.source}|{article.title}|{article.link}".encode("utf-8")
    return hashlib.sha256(key).hexdigest()



def unique_articles(articles: list[Article]) -> list[Article]:
    seen: set[str] = set()
    output: list[Article] = []
    for article in articles:
        key = article_hash(article)
        if key in seen:
            continue
        seen.add(key)
        output.append(article)
    return output
