from __future__ import annotations



def build_summary_prompt(title: str, excerpt: str, source: str) -> str:
    return (
        "Summarize this news item in 1-2 factual sentences for WhatsApp. "
        "Do not speculate. Keep it neutral and concise.\n\n"
        f"Source: {source}\n"
        f"Title: {title}\n"
        f"Excerpt: {excerpt}\n"
    )
