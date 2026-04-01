"""LLM client factory for creating appropriate client instances."""

import os
from typing import Optional

from llm.base_client import BaseLLMClient, LLMConfig, LLMProvider
from llm.anthropic_client import AnthropicClient, ClaudeModel
from llm.openai_client import OpenAIClient, GPTModel


class LLMClientFactory:
    """Factory for creating LLM client instances."""

    # Default configurations for each provider
    DEFAULT_CONFIGS = {
        LLMProvider.ANTHROPIC: LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            model=ClaudeModel.CLAUDE_3_5_SONNET,
            max_tokens=4096,
            temperature=0.7,
            timeout=120,
        ),
        LLMProvider.OPENAI: LLMConfig(
            provider=LLMProvider.OPENAI,
            model=GPTModel.GPT_4O,
            max_tokens=4096,
            temperature=0.7,
            timeout=120,
        ),
    }

    @classmethod
    def create(
        cls,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        config: Optional[LLMConfig] = None,
        **kwargs
    ) -> BaseLLMClient:
        """Create an LLM client instance.

        Args:
            provider: Provider name ("anthropic" or "openai").
                     If None, reads from LLM_PROVIDER env var.
            model: Model name. If None, uses provider default.
            api_key: API key. If None, reads from env var.
            config: Pre-configured LLMConfig. Takes precedence over other args.
            **kwargs: Additional configuration options.

        Returns:
            BaseLLMClient: Configured LLM client instance

        Raises:
            ValueError: If provider is invalid or not supported
        """
        # Determine provider
        if config:
            actual_provider = config.provider
        elif provider:
            actual_provider = cls._parse_provider(provider)
        else:
            env_provider = os.environ.get("LLM_PROVIDER", "anthropic").lower()
            actual_provider = cls._parse_provider(env_provider)

        # Create config if not provided
        if not config:
            config = cls.DEFAULT_CONFIGS.get(actual_provider, LLMConfig(provider=actual_provider))

            if model:
                config.model = model
            if api_key:
                config.api_key = api_key

            # Apply additional kwargs
            for key, value in kwargs.items():
                if hasattr(config, key):
                    setattr(config, key, value)

        # Create and return appropriate client
        if config.provider == LLMProvider.ANTHROPIC:
            return AnthropicClient(config)
        elif config.provider == LLMProvider.OPENAI:
            return OpenAIClient(config)
        else:
            raise ValueError(f"Unsupported provider: {config.provider}")

    @classmethod
    def _parse_provider(cls, provider: str) -> LLMProvider:
        """Parse provider string to LLMProvider enum.

        Args:
            provider: Provider string

        Returns:
            LLMProvider: Parsed provider enum

        Raises:
            ValueError: If provider is not recognized
        """
        provider_lower = provider.lower().strip()

        if provider_lower in ("anthropic", "claude", "anthropic/claude"):
            return LLMProvider.ANTHROPIC
        elif provider_lower in ("openai", "gpt", "openai/gpt"):
            return LLMProvider.OPENAI
        else:
            raise ValueError(
                f"Unknown provider: '{provider}'. "
                f"Supported providers: 'anthropic', 'openai'"
            )

    @classmethod
    def create_anthropic(
        cls,
        model: str = ClaudeModel.CLAUDE_3_5_SONNET,
        api_key: Optional[str] = None,
        **kwargs
    ) -> AnthropicClient:
        """Create an Anthropic Claude client.

        Args:
            model: Claude model name
            api_key: API key (reads from env if not provided)
            **kwargs: Additional configuration options

        Returns:
            AnthropicClient: Configured Anthropic client
        """
        config = LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            model=model,
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"),
            **kwargs
        )
        return AnthropicClient(config)

    @classmethod
    def create_openai(
        cls,
        model: str = GPTModel.GPT_4O,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        **kwargs
    ) -> OpenAIClient:
        """Create an OpenAI GPT client.

        Args:
            model: GPT model name
            api_key: API key (reads from env if not provided)
            base_url: Custom base URL for OpenAI-compatible APIs
            **kwargs: Additional configuration options

        Returns:
            OpenAIClient: Configured OpenAI client
        """
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model=model,
            api_key=api_key or os.environ.get("OPENAI_API_KEY"),
            base_url=base_url or os.environ.get("OPENAI_BASE_URL"),
            **kwargs
        )
        return OpenAIClient(config)

    @classmethod
    def list_providers(cls) -> list[str]:
        """Get list of supported providers.

        Returns:
            list[str]: List of provider names
        """
        return ["anthropic", "openai"]

    @classmethod
    def get_default_model(cls, provider: str) -> str:
        """Get default model for a provider.

        Args:
            provider: Provider name

        Returns:
            str: Default model name
        """
        if provider.lower() == "anthropic":
            return ClaudeModel.CLAUDE_3_5_SONNET
        elif provider.lower() == "openai":
            return GPTModel.GPT_4O
        else:
            return ClaudeModel.CLAUDE_3_5_SONNET