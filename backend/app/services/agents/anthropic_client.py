from __future__ import annotations

import json
import re

from anthropic import Anthropic

from app.core.config import get_settings


class AnthropicJSONClient:
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for this prototype.")
        self.model = settings.anthropic_model
        self.client = Anthropic(api_key=settings.anthropic_api_key)

    def generate_json(self, system: str, prompt: str) -> dict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            temperature=0.3,
            system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ).strip()
        if not text:
            raise RuntimeError("Anthropic returned no text blocks for JSON decoding.")
        return json.loads(_extract_json_payload(text))


def _extract_json_payload(text: str) -> str:
    stripped = text.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()

    starts = [idx for idx in (stripped.find("{"), stripped.find("[")) if idx != -1]
    if starts:
        start = min(starts)
        object_end = stripped.rfind("}")
        array_end = stripped.rfind("]")
        end = max(object_end, array_end)
        if end > start:
            return stripped[start : end + 1]

    return stripped
