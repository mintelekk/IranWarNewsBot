from __future__ import annotations

from .db import Database
from .dedup import article_hash
from .llm_provider import OpenAILLMProvider
from .news_ingester import Article
from .summarizer_prompts import build_summary_prompt


class Summarizer:
    def __init__(self, db: Database, llm: OpenAILLMProvider, monthly_budget_usd: float) -> None:
        self.db = db
        self.llm = llm
        self.monthly_budget_usd = monthly_budget_usd

    def summarize_article(self, article: Article) -> str:
        key = article_hash(article)
        cached = self.db.lookup_cached_summary(key)
        if cached:
            return cached

        if self.db.current_month_ai_spend_usd() >= self.monthly_budget_usd:
            return article.excerpt[:220] or "Summary unavailable due to budget cap."

        prompt = build_summary_prompt(article.title, article.excerpt, article.source)
        result = self.llm.summarize(prompt)
        text = result.text[:280]

        if result.estimated_cost_usd > 0:
            self.db.record_ai_cost(result.estimated_cost_usd, result.tokens_in, result.tokens_out)

        self.db.save_cached_summary(key, text, self.llm.model)
        return text
