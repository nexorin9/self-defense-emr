"""OpenAI GPT-4 API client."""

import os
import time
from typing import Optional, Generator, Any

from openai import OpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessage

from llm.base_client import BaseLLMClient, LLMConfig, LLMResponse, LLMProvider


class OpenAIClient(BaseLLMClient):
    """Client for OpenAI GPT-4 API."""

    def __init__(self, config: LLMConfig):
        """Initialize OpenAI client.

        Args:
            config: LLM configuration with OpenAI settings
        """
        super().__init__(config)

        # Use base_url if provided, otherwise default to OpenAI
        base_url = self.config.base_url or os.environ.get("OPENAI_BASE_URL")

        self._client = OpenAI(
            api_key=self.config.api_key or os.environ.get("OPENAI_API_KEY"),
            timeout=self.config.timeout,
            base_url=base_url,
        )

        # Map config model to OpenAI model ID
        self._model_map = {
            "gpt-4": "gpt-4",
            "gpt-4-turbo": "gpt-4-turbo",
            "gpt-4o": "gpt-4o",
            "gpt-4o-mini": "gpt-4o-mini",
            "gpt-3.5-turbo": "gpt-3.5-turbo",
        }

    def _validate_config(self) -> None:
        """Validate OpenAI configuration."""
        if not self.config.api_key and not os.environ.get("OPENAI_API_KEY"):
            # Allow initialization without key for testing/mock scenarios
            pass

    def _get_openai_model(self) -> str:
        """Get OpenAI model identifier."""
        return self._model_map.get(self.config.model, self.config.model)

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Generate response from GPT-4.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments (max_tokens, temperature, etc.)

        Returns:
            LLMResponse: Standardized response
        """
        start_time = time.time()

        try:
            # Build messages
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Merge config defaults with provided kwargs
            request_kwargs = {
                "model": self._get_openai_model(),
                "messages": messages,
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
                "temperature": kwargs.get("temperature", self.config.temperature),
            }

            if kwargs.get("stream"):
                return self._generate_streaming_response(
                    prompt, system_prompt, request_kwargs, start_time
                )

            # Make API call
            completion = self._client.chat.completions.create(**request_kwargs)

            latency_ms = (time.time() - start_time) * 1000

            return LLMResponse(
                content=completion.choices[0].message.content or "",
                raw_response=completion.model_dump(),
                model=completion.model,
                provider=LLMProvider.OPENAI,
                usage={
                    "input_tokens": completion.usage.prompt_tokens,
                    "output_tokens": completion.usage.completion_tokens,
                    "total_tokens": completion.usage.total_tokens,
                },
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            return LLMResponse(
                content="",
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.OPENAI,
                latency_ms=latency_ms,
                error=str(e),
            )

    async def generate_async(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """Async generate response from GPT-4.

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
        """Generate streaming response from GPT-4.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional arguments

        Yields:
            str: Response chunks
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        request_kwargs = {
            "model": self._get_openai_model(),
            "messages": messages,
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "stream": True,
        }

        start_time = time.time()
        full_content = []

        try:
            stream = self._client.chat.completions.create(**request_kwargs)

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_content.append(content)
                    yield content

            latency_ms = (time.time() - start_time) * 1000

            yield LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self._get_openai_model(),
                provider=LLMProvider.OPENAI,
                usage={},
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            yield LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.OPENAI,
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
            stream = self._client.chat.completions.create(**request_kwargs)

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    full_content.append(chunk.choices[0].delta.content)

            latency_ms = (time.time() - start_time) * 1000

            return LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self._get_openai_model(),
                provider=LLMProvider.OPENAI,
                usage={},
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            return LLMResponse(
                content="".join(full_content),
                raw_response=None,
                model=self.config.model,
                provider=LLMProvider.OPENAI,
                latency_ms=latency_ms,
                error=str(e),
            )


class GPTModel:
    """OpenAI GPT model identifiers."""

    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_4_TURBO = "gpt-4-turbo"
    GPT_4 = "gpt-4"
    GPT_3_5_TURBO = "gpt-3.5-turbo"