"""
AI provider configuration registry for agentic workflow tests.
"""

import os
import typing
from dataclasses import dataclass

from qa_test_framework.utils.config import Config


def _default_llama_url(predictor: str) -> str:
    """Construct default llama service URL using sandbox and organization configuration."""
    sandbox = Config.SANDBOX
    organization = Config.ORGANIZATION
    return f"http://{predictor}.{sandbox}-{organization}.svc.cluster.local/openai/v1/"


@dataclass(frozen=True)
class AIProviderConfig:
    """Represents configuration needed to connect to an AI provider."""

    name: str
    api_url: str
    api_key_ref: str | None = None
    requires_api_key: bool = True

    @property
    def api_key(self) -> str:
        """Return the API key for the provider from environment variables or direct values."""
        reference = (self.api_key_ref or "").strip()
        if not reference:
            if self.requires_api_key:
                msg = f"No API key reference configured for provider '{self.name}'."
                raise ValueError(msg)
            return ""

        env_value = os.getenv(reference, "")
        if env_value:
            return env_value

        if not self.requires_api_key:
            return ""

        if self._looks_like_env_var(reference):
            msg = f"Environment variable '{reference}' is required for provider '{self.name}'."
            raise ValueError(
                msg,
            )

        return reference

    def to_payload_fragment(self) -> dict[str, str | None]:
        """Return a payload fragment with sanitized information (API key masked)."""
        masked_key = self._mask_key(self.api_key)
        return {
            "name": self.name,
            "api_url": self.api_url,
            "api_key_ref": self.api_key_ref,
            "masked_api_key": masked_key,
        }

    @staticmethod
    def _mask_key(raw_value: str, visible_chars: int = 4) -> str:
        """Mask sensitive key values for logging purposes."""
        if not raw_value:
            return ""
        if len(raw_value) <= visible_chars:
            return "*" * len(raw_value)
        return f"{raw_value[:visible_chars]}{'*' * (len(raw_value) - visible_chars)}"

    @staticmethod
    def _looks_like_env_var(reference: str) -> bool:
        """Heuristically determine if reference looks like an environment variable name."""
        if not reference:
            return False
        normalized = reference.replace("_", "")
        return normalized.isalnum() and reference.upper() == reference


class AIProviderRegistry:
    """Registry of supported AI provider configurations."""

    _PROVIDERS: typing.Final[dict[str, AIProviderConfig]] = {
        "openai": AIProviderConfig(
            name="openai",
            api_url=os.getenv("OPENAI_API_URL", "https://api.openai.com/v1"),
            api_key_ref="OPENAI_API_KEY",
        ),
        "llama_2": AIProviderConfig(
            name="llama-2-7b-4096",
            api_url=os.getenv("LLAMA_2_API_URL", _default_llama_url("llama-2-7b-4096-predictor")),
            api_key_ref="LLAMA_2_API_KEY",
            requires_api_key=False,
        ),
        "llama_2_13b_chat": AIProviderConfig(
            name="llama-2-13b-chat",
            api_url=os.getenv(
                "LLAMA_2_13B_CHAT_API_URL",
                _default_llama_url("llama-2-13b-chat-predictor"),
            ),
            api_key_ref="LLAMA_2_13B_CHAT_API_KEY",
            requires_api_key=False,
        ),
        "llama_32_1b": AIProviderConfig(
            name="llama-32-1b-instruct",
            api_url=os.getenv("LLAMA_32_1B_API_URL", _default_llama_url("llama-32-1b-instruct-predictor")),
            api_key_ref="LLAMA_32_1B_API_KEY",
            requires_api_key=False,
        ),
        "llama_32_3b": AIProviderConfig(
            name="llama-32-3b-instruct",
            api_url=os.getenv("LLAMA_32_3B_API_URL", _default_llama_url("llama-32-3b-instruct-predictor")),
            api_key_ref="LLAMA_32_3B_API_KEY",
            requires_api_key=False,
        ),
    }

    @classmethod
    def get_provider(cls, provider_key: str) -> AIProviderConfig:
        """Retrieve provider configuration by key."""
        normalized = provider_key.lower()
        if normalized not in cls._PROVIDERS:
            msg = f"Provider '{provider_key}' is not registered."
            raise KeyError(msg)
        return cls._PROVIDERS[normalized]

    @classmethod
    def all_providers(cls) -> dict[str, AIProviderConfig]:
        """Return all registered provider configurations."""
        return dict(cls._PROVIDERS)
