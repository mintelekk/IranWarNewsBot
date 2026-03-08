from __future__ import annotations

from dataclasses import dataclass

from openai import OpenAI


@dataclass(frozen=True)
class LLMResult:
    text: str
    tokens_in: int
    tokens_out: int
    estimated_cost_usd: float


class OpenAILLMProvider:
    def __init__(self, api_key: str, model: str) -> None:
        self.client = OpenAI(api_key=api_key) if api_key else None
        self.model = model

    def summarize(self, prompt: str) -> LLMResult:
        if not self.client:
            # No key means dry mode for local development.
            text = "Summary unavailable (no API key configured)."
            return LLMResult(text=text, tokens_in=0, tokens_out=0, estimated_cost_usd=0.0)

        response = self.client.responses.create(model=self.model, input=prompt)
        text = (response.output_text or "").strip()

        usage = getattr(response, "usage", None)
        tokens_in = int(getattr(usage, "input_tokens", 0) or 0)
        tokens_out = int(getattr(usage, "output_tokens", 0) or 0)

        # Conservative estimate to enforce monthly cap.
        cost_in = (tokens_in / 1_000_000) * 0.15
        cost_out = (tokens_out / 1_000_000) * 0.60

        if not text:
            text = "Summary unavailable right now."
        return LLMResult(
            text=text,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            estimated_cost_usd=round(cost_in + cost_out, 6),
        )
