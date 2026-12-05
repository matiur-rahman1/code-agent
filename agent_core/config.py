"""Configuration, model presets, and token-cost pricing for the Code Agent."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPreset:
    label: str
    base_url: str
    model: str
    input_per_1m_usd: float
    output_per_1m_usd: float


# Default is DeepSeek Official API (per Task 1 specification), with optional
# OpenAI-compatible free-tier endpoints for zero-cost testing.
MODEL_PRESETS = [
    ModelPreset(
        label="DeepSeek Official (deepseek-chat)",
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
        input_per_1m_usd=0.27,
        output_per_1m_usd=1.10,
    ),
    ModelPreset(
        label="DeepSeek Official (deepseek-reasoner)",
        base_url="https://api.deepseek.com",
        model="deepseek-reasoner",
        input_per_1m_usd=0.55,
        output_per_1m_usd=2.19,
    ),
    ModelPreset(
        label="OpenRouter Free (nemotron-3-ultra-550b:free)",
        base_url="https://openrouter.ai/api/v1",
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        input_per_1m_usd=0.0,
        output_per_1m_usd=0.0,
    ),
    ModelPreset(
        label="OpenRouter Free Auto (openrouter/free)",
        base_url="https://openrouter.ai/api/v1",
        model="openrouter/free",
        input_per_1m_usd=0.0,
        output_per_1m_usd=0.0,
    ),
]


@dataclass
class AgentConfig:
    api_key: str
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    max_turns: int = 40
    max_budget_usd: float = 0.95  # Hard safety guard strictly under $1.00
    temperature: float = 0.2
    input_per_1m_usd: float = 0.27
    output_per_1m_usd: float = 1.10
    request_timeout_sec: int = 120
