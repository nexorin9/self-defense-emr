"""Anthropic Claude API client."""

import os
import time
from typing import Optional, Generator, Any

from anthropic import Anthropic
from anthropic.types import Message

from llm.base_client import BaseLLMClient, LLMConfig, LLMResponse, LLMProvider


class AnthropicClient(BaseLLMClient):
    """Client for Anthropic Claude API."""

    def __init__(self, config: LLMConfig):
        """Initialize Anthropic client.

        Args:
            config: LLM configuration with Anthropic settings
        """
        super().__init__(config)
        self._client = Anthropic(
            api_key=self.config.api_key or os.environ.get("ANTHROPIC_API_KEY"),
            timeout=self.config.timeout,
        )

    def _validate_config(self) -> None:
        """Validate Anthropic configuration."""
        if not self.config.api_key and not os.environ.get("ANTHROPIC_API_KEY"):
            # Allow initialization without key for testing/mock scenarios
            pass

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate response from Claude.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments (max_tokens, temperature, etc.)

        Returns:
            LLMResponse: Standardized response
        """
        start_time = time.time()

        try:
            # Merge config defaults with provided kwargs
            request_kwargs = {
                "model": self.config.model,
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
                "temperature": kwargs.get("temperature", self.config.temperature),
                "messages": [{"role": "user", "content": prompt}],
            }

            if system_prompt:
                request_kwargs["system"] = system_prompt

            # Handle streaming parameter
            if kwargs.get("stream"):
                return self._generate_streaming_response(
                    prompt, system_prompt, request_kwargs, start_time
                )

            # Make API call
            message = self._client.messages.create(**request_kwargs)

            latency_ms = (time.time() - start_time) * 1000

            return LLMResponse(
                content=message.content[0].text,
                raw_response=message.model_dump(),
                model=message.model,
                provider=LLMProvider.ANTHROPIC,
                usage={
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens,
                },
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            return LLMResponse(
                content="",
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.ANTHROPIC,
                latency_ms=latency_ms,
                error=str(e),
            )

    async def generate_async(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Async generate response from Claude.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments

        Returns:
            LLMResponse: Standardized response
        """
        import asyncio

        return await asyncio.to_thread(self.generate, prompt, system_prompt, **kwargs)

    def generate_streaming(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Generator[str, None, LLMResponse]:
        """Generate streaming response from Claude.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments

        Yields:
            str: Response chunks
        """
        request_kwargs = {
            "model": self.config.model,
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
        }

        if system_prompt:
            request_kwargs["system"] = system_prompt

        start_time = time.time()
        full_content = []

        try:
            with self._client.messages.stream(**request_kwargs) as stream:
                for chunk in stream.text_stream:
                    full_content.append(chunk)
                    yield chunk

            latency_ms = (time.time() - start_time) * 1000
            final_content = "".join(full_content)

            # Get final message for usage stats
            message = stream.get_final_message()

            yield LLMResponse(
                content=final_content,
                raw_response=message.model_dump(),
                model=message.model,
                provider=LLMProvider.ANTHROPIC,
                usage={
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens,
                },
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            yield LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.ANTHROPIC,
                latency_ms=latency_ms,
                error=str(e),
            )

    def _generate_streaming_response(
        self,
        prompt: str,
        system_prompt: Optional[str],
        request_kwargs: dict,
        start_time: float,
    ) -> LLMResponse:
        """Internal method to handle streaming responses."""
        full_content = []
        request_kwargs["stream"] = True

        try:
            with self._client.messages.stream(**request_kwargs) as stream:
                for chunk in stream.text_stream:
                    full_content.append(chunk)

            latency_ms = (time.time() - start_time) * 1000
            message = stream.get_final_message()

            return LLMResponse(
                content="".join(full_content),
                raw_response=message.model_dump(),
                model=message.model,
                provider=LLMProvider.ANTHROPIC,
                usage={
                    "input_tokens": message.usage.input_tokens,
                    "output_tokens": message.usage.output_tokens,
                },
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            return LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.ANTHROPIC,
                latency_ms=latency_ms,
                error=str(e),
            )


class ClaudeModel:
    """Anthropic Claude model identifiers."""

    CLAUDE_3_5_SONNET = "claude-3-5-sonnet-20241022"
    CLAUDE_3_5_HAIKU = "claude-3-5-haiku-20241022"
    CLAUDE_3_OPUS = "claude-3-opus-20240229"
    CLAUDE_3_SONNET = "claude-3-sonnet-20240229"
    CLAUDE_3_HAIKU = "claude-3-haiku-20240307"