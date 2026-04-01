"""Tests for LLM API clients."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from llm.base_client import BaseLLMClient, LLMConfig, LLMResponse, LLMProvider
from llm.anthropic_client import AnthropicClient, ClaudeModel
from llm.openai_client import OpenAIClient, GPTModel
from llm.client_factory import LLMClientFactory


class TestLLMConfig:
    """Tests for LLMConfig dataclass."""

    def test_default_config(self):
        """Test default configuration values."""
        config = LLMConfig()
        assert config.provider == LLMProvider.ANTHROPIC
        assert config.model == "claude-3-5-sonnet-20241022"
        assert config.max_tokens == 4096
        assert config.temperature == 0.7
        assert config.timeout == 120
        assert config.api_key is None

    def test_custom_config(self):
        """Test custom configuration."""
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model=GPTModel.GPT_4O,
            api_key="test-key",
            max_tokens=2048,
            temperature=0.5,
        )
        assert config.provider == LLMProvider.OPENAI
        assert config.model == GPTModel.GPT_4O
        assert config.api_key == "test-key"
        assert config.max_tokens == 2048
        assert config.temperature == 0.5


class TestLLMResponse:
    """Tests for LLMResponse dataclass."""

    def test_response_creation(self):
        """Test response creation."""
        response = LLMResponse(
            content="Test response",
            raw_response={"test": "data"},
            model="claude-3-5-sonnet",
            provider=LLMProvider.ANTHROPIC,
            usage={"input_tokens": 100, "output_tokens": 50},
            latency_ms=1500.0,
        )
        assert response.content == "Test response"
        assert response.raw_response == {"test": "data"}
        assert response.model == "claude-3-5-sonnet"
        assert response.provider == LLMProvider.ANTHROPIC
        assert response.usage["input_tokens"] == 100
        assert response.latency_ms == 1500.0
        assert response.error is None
        assert not response.is_error

    def test_error_response(self):
        """Test error response."""
        response = LLMResponse(
            content="",
            raw_response=None,
            model="claude-3-5-sonnet",
            provider=LLMProvider.ANTHROPIC,
            error="API Error: Invalid request",
        )
        assert response.is_error
        assert response.error == "API Error: Invalid request"

    def test_to_dict(self):
        """Test response serialization to dict."""
        response = LLMResponse(
            content="Test",
            raw_response={"test": True},
            model="gpt-4o",
            provider=LLMProvider.OPENAI,
            usage={"input_tokens": 10, "output_tokens": 20},
            latency_ms=500.0,
        )
        data = response.to_dict()
        assert data["content"] == "Test"
        assert data["model"] == "gpt-4o"
        assert data["provider"] == "openai"
        assert data["usage"]["input_tokens"] == 10
        assert data["error"] is None


class TestAnthropicClient:
    """Tests for AnthropicClient."""

    def test_client_creation(self):
        """Test client creation with config."""
        config = LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            model=ClaudeModel.CLAUDE_3_5_SONNET,
            api_key="test-key",
        )
        client = AnthropicClient(config)
        assert client.config.provider == LLMProvider.ANTHROPIC
        assert client.get_provider_name() == "anthropic"

    def test_client_without_api_key(self):
        """Test client can be created without API key (for mocking)."""
        config = LLMConfig(provider=LLMProvider.ANTHROPIC)
        client = AnthropicClient(config)
        assert client.config.api_key is None

    @patch("llm.anthropic_client.Anthropic")
    def test_generate_success(self, mock_anthropic):
        """Test successful generate call."""
        # Setup mock
        mock_message = Mock()
        mock_message.content = [Mock(text="Test response")]
        mock_message.model = "claude-3-5-sonnet-20241022"
        mock_message.usage = Mock(input_tokens=100, output_tokens=50)
        mock_message.model_dump.return_value = {}

        mock_client_instance = Mock()
        mock_client_instance.messages.create.return_value = mock_message
        mock_anthropic.return_value = mock_client_instance

        # Create client and generate
        config = LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            model=ClaudeModel.CLAUDE_3_5_SONNET,
            api_key="test-key",
        )
        client = AnthropicClient(config)
        response = client.generate("Test prompt")

        assert response.content == "Test response"
        assert response.provider == LLMProvider.ANTHROPIC
        assert not response.is_error

    @patch("llm.anthropic_client.Anthropic")
    def test_generate_with_system_prompt(self, mock_anthropic):
        """Test generate call with system prompt."""
        mock_message = Mock()
        mock_message.content = [Mock(text="Response with system")]
        mock_message.model = "claude-3-5-sonnet-20241022"
        mock_message.usage = Mock(input_tokens=150, output_tokens=30)
        mock_message.model_dump.return_value = {}

        mock_client_instance = Mock()
        mock_client_instance.messages.create.return_value = mock_message
        mock_anthropic.return_value = mock_client_instance

        config = LLMConfig(
            provider=LLMProvider.ANTHROPIC,
            model=ClaudeModel.CLAUDE_3_5_SONNET,
            api_key="test-key",
        )
        client = AnthropicClient(config)
        response = client.generate(
            "User prompt",
            system_prompt="You are a helpful assistant."
        )

        # Verify system prompt was passed
        call_kwargs = mock_client_instance.messages.create.call_args.kwargs
        assert "system" in call_kwargs
        assert call_kwargs["system"] == "You are a helpful assistant."


class TestOpenAIClient:
    """Tests for OpenAIClient."""

    def test_client_creation(self):
        """Test client creation with config."""
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model=GPTModel.GPT_4O,
            api_key="test-key",
        )
        client = OpenAIClient(config)
        assert client.config.provider == LLMProvider.OPENAI
        assert client.get_provider_name() == "openai"

    def test_client_with_explicit_api_key(self):
        """Test client uses explicitly provided API key."""
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            api_key="explicit-test-key"
        )
        client = OpenAIClient(config)
        assert client.config.api_key == "explicit-test-key"

    @patch("llm.openai_client.OpenAI")
    def test_generate_success(self, mock_openai):
        """Test successful generate call."""
        # Setup mock
        mock_completion = Mock()
        mock_completion.choices = [Mock(message=Mock(content="GPT response"))]
        mock_completion.model = "gpt-4o"
        mock_completion.usage = Mock(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150
        )
        mock_completion.model_dump.return_value = {}

        mock_client_instance = Mock()
        mock_client_instance.chat.completions.create.return_value = mock_completion
        mock_openai.return_value = mock_client_instance

        # Create client and generate
        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model=GPTModel.GPT_4O,
            api_key="test-key",
        )
        client = OpenAIClient(config)
        response = client.generate("Test prompt")

        assert response.content == "GPT response"
        assert response.provider == LLMProvider.OPENAI
        assert not response.is_error

    @patch("llm.openai_client.OpenAI")
    def test_generate_with_system_prompt(self, mock_openai):
        """Test generate call with system prompt."""
        mock_completion = Mock()
        mock_completion.choices = [Mock(message=Mock(content="Response"))]
        mock_completion.model = "gpt-4o"
        mock_completion.usage = Mock(prompt_tokens=100, completion_tokens=30, total_tokens=130)
        mock_completion.model_dump.return_value = {}

        mock_client_instance = Mock()
        mock_client_instance.chat.completions.create.return_value = mock_completion
        mock_openai.return_value = mock_client_instance

        config = LLMConfig(
            provider=LLMProvider.OPENAI,
            model=GPTModel.GPT_4O,
            api_key="test-key",
        )
        client = OpenAIClient(config)
        response = client.generate(
            "User prompt",
            system_prompt="You are a medical expert."
        )

        # Verify system prompt was passed
        call_kwargs = mock_client_instance.chat.completions.create.call_args.kwargs
        messages = call_kwargs["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a medical expert."


class TestLLMClientFactory:
    """Tests for LLMClientFactory."""

    @patch("llm.client_factory.AnthropicClient")
    def test_create_anthropic(self, mock_anthropic):
        """Test creating Anthropic client via factory."""
        mock_anthropic.return_value = Mock()

        client = LLMClientFactory.create_anthropic(
            model=ClaudeModel.CLAUDE_3_5_SONNET,
            api_key="test-key"
        )

        mock_anthropic.assert_called_once()
        call_config = mock_anthropic.call_args[0][0]
        assert call_config.provider == LLMProvider.ANTHROPIC
        assert call_config.model == ClaudeModel.CLAUDE_3_5_SONNET

    @patch("llm.client_factory.OpenAIClient")
    def test_create_openai(self, mock_openai):
        """Test creating OpenAI client via factory."""
        mock_openai.return_value = Mock()

        client = LLMClientFactory.create_openai(
            model=GPTModel.GPT_4O,
            api_key="test-key"
        )

        mock_openai.assert_called_once()
        call_config = mock_openai.call_args[0][0]
        assert call_config.provider == LLMProvider.OPENAI
        assert call_config.model == GPTModel.GPT_4O

    @patch.dict("os.environ", {"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "env-key"})
    @patch("llm.client_factory.OpenAIClient")
    def test_create_from_env(self, mock_openai):
        """Test creating client from environment variables."""
        mock_openai.return_value = Mock()

        client = LLMClientFactory.create()

        mock_openai.assert_called_once()

    def test_parse_provider_anthropic(self):
        """Test parsing anthropic provider strings."""
        assert LLMClientFactory._parse_provider("anthropic") == LLMProvider.ANTHROPIC
        assert LLMClientFactory._parse_provider("claude") == LLMProvider.ANTHROPIC
        assert LLMClientFactory._parse_provider("ANTHROPIC") == LLMProvider.ANTHROPIC

    def test_parse_provider_openai(self):
        """Test parsing openai provider strings."""
        assert LLMClientFactory._parse_provider("openai") == LLMProvider.OPENAI
        assert LLMClientFactory._parse_provider("gpt") == LLMProvider.OPENAI
        assert LLMClientFactory._parse_provider("OPENAI") == LLMProvider.OPENAI

    def test_parse_provider_invalid(self):
        """Test parsing invalid provider raises error."""
        with pytest.raises(ValueError, match="Unknown provider"):
            LLMClientFactory._parse_provider("invalid_provider")

    def test_list_providers(self):
        """Test listing supported providers."""
        providers = LLMClientFactory.list_providers()
        assert "anthropic" in providers
        assert "openai" in providers

    def test_get_default_model_anthropic(self):
        """Test getting default model for Anthropic."""
        model = LLMClientFactory.get_default_model("anthropic")
        assert model == ClaudeModel.CLAUDE_3_5_SONNET

    def test_get_default_model_openai(self):
        """Test getting default model for OpenAI."""
        model = LLMClientFactory.get_default_model("openai")
        assert model == GPTModel.GPT_4O


class TestClaudeModel:
    """Tests for ClaudeModel constants."""

    def test_model_identifiers(self):
        """Test Claude model identifiers."""
        assert ClaudeModel.CLAUDE_3_5_SONNET == "claude-3-5-sonnet-20241022"
        assert ClaudeModel.CLAUDE_3_5_HAIKU == "claude-3-5-haiku-20241022"
        assert ClaudeModel.CLAUDE_3_OPUS == "claude-3-opus-20240229"


class TestGPTModel:
    """Tests for GPTModel constants."""

    def test_model_identifiers(self):
        """Test GPT model identifiers."""
        assert GPTModel.GPT_4O == "gpt-4o"
        assert GPTModel.GPT_4O_MINI == "gpt-4o-mini"
        assert GPTModel.GPT_4_TURBO == "gpt-4-turbo"
        assert GPTModel.GPT_4 == "gpt-4"
        assert GPTModel.GPT_3_5_TURBO == "gpt-3.5-turbo"
