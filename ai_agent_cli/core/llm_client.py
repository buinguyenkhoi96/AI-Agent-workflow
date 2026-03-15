"""
LLM Client abstraction - designed for easy provider swapping.
Uses OpenAI-compatible API; can switch to OpenAI, Anthropic, local models, etc.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional

# Default: use OpenAI (OpenAI-compatible API)
from openai import OpenAI


@dataclass
class LLMConfig:
    """Configuration for LLM provider - swap base_url and api_key for different providers."""
    api_key: str
    base_url: Optional[str] = None  # None = OpenAI default
    model: str = "gpt-4o-mini"
    temperature: float = 0.2


class BaseLLMClient(ABC):
    """Abstract base for LLM clients - implement for different providers."""

    @abstractmethod
    def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Send messages and return the model's text response."""
        pass

    def generate(self, prompt: str, **kwargs: Any) -> str:
        """Convenience: send a single user message and return the model's text response."""
        return self.complete([{"role": "user", "content": prompt}], **kwargs)

    def generate(self, prompt: str, **kwargs: Any) -> str:
        """
        Convenience method: single prompt in, text out.
        Agents use this for simple prompt-response flows.
        """
        return self.complete([{"role": "user", "content": prompt}], **kwargs)


class OpenAICompatibleClient(BaseLLMClient):
    """
    OpenAI-compatible client. Works with:
    - OpenAI API
    - Azure OpenAI
    - Local models (Ollama, LM Studio, vLLM, etc.) via base_url
    """

    def __init__(self, config: LLMConfig):
        self.config = config
        self._client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )

    def complete(
        self,
        messages: list[dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: int = 4096,
    ) -> str:
        temperature = temperature if temperature is not None else self.config.temperature
        response = self._client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""


def create_llm_client(
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> BaseLLMClient:
    """
    Factory to create an LLM client. Reads from env if api_key not provided.
    """
    import os
    key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("API_KEY")
    if not key:
        raise ValueError("API key required. Set OPENAI_API_KEY or pass api_key=.")
    config = LLMConfig(
        api_key=key,
        base_url=base_url or os.environ.get("OPENAI_BASE_URL"),
        model=model or os.environ.get("LLM_MODEL", "gpt-4o-mini"),
    )
    return OpenAICompatibleClient(config)
