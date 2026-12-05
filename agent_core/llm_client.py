"""Zero-dependency OpenAI/DeepSeek-compatible Chat Completions API client.

Supports standard `tools` / `tool_calls`, retry with backoff, and exact live
prompt/completion token accounting + USD cost calculation.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .config import AgentConfig


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0

    def add(self, prompt: int, completion: int, in_rate: float, out_rate: float) -> None:
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.total_tokens += prompt + completion
        self.estimated_cost_usd += (prompt / 1_000_000.0) * in_rate + (
            completion / 1_000_000.0
        ) * out_rate


class LLMError(RuntimeError):
    """Raised when the DeepSeek/OpenAI-compatible API call fails."""


class DeepSeekClient:
    """Minimal, reliable HTTP client for DeepSeek official API (and OpenAI-compatible APIs)."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.usage = TokenUsage()

    def _endpoint(self) -> str:
        base = self.config.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/chat/completions"

    def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        if not self.config.api_key or not self.config.api_key.strip():
            raise LLMError("API Key is empty. Please enter a valid DeepSeek API Key.")

        if self.usage.estimated_cost_usd >= self.config.max_budget_usd:
            raise LLMError(
                f"Budget guard triggered: estimated cost ${self.usage.estimated_cost_usd:.4f} "
                f"reached limit ${self.config.max_budget_usd:.2f}."
            )

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key.strip()}",
            "User-Agent": "WHU-SpaceFractions-CodeAgent/1.0",
        }

        last_err: Optional[Exception] = None
        for attempt in range(3):
            req = urllib.request.Request(
                self._endpoint(), data=body, headers=headers, method="POST"
            )
            try:
                with urllib.request.urlopen(
                    req, timeout=self.config.request_timeout_sec
                ) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    data = json.loads(raw)
                    usage = data.get("usage") or {}
                    p_tok = int(usage.get("prompt_tokens", 0) or 0)
                    c_tok = int(usage.get("completion_tokens", 0) or 0)
                    self.usage.add(
                        p_tok,
                        c_tok,
                        self.config.input_per_1m_usd,
                        self.config.output_per_1m_usd,
                    )
                    return data
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")[:500]
                last_err = LLMError(f"HTTP {e.code} from {self._endpoint()}: {err_body}")
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise last_err from e
            except Exception as e:
                last_err = LLMError(f"Network/API error: {e}")
                if attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise last_err from e

        raise last_err or LLMError("Unknown API failure")
