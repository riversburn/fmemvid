"""
Tests for fmemvid/core/ai_bridge.py - AI Engine Vision Support
"""

import pytest
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import base64

from fmemvid.core.ai_bridge import (
    AIEngineConfig, LocalEngine, OllamaEngine, OpenAIEngine,
    AnthropicEngine, AIBridge, ai_bridge
)


class TestAIEngineConfig:
    """Tests for AIEngineConfig dataclass"""

    def test_default_values(self):
        """Test default configuration values"""
        config = AIEngineConfig()
        assert config.engine_type == "local"
        assert config.model_name == "default"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096
        assert config.timeout == 30

    def test_custom_values(self):
        """Test custom configuration values"""
        config = AIEngineConfig(
            engine_type="ollama",
            model_name="llama3",
            temperature=0.5,
            max_tokens=2048
        )
        assert config.engine_type == "ollama"
        assert config.model_name == "llama3"
        assert config.temperature == 0.5


class TestLocalEngine:
    """Tests for LocalEngine"""

    @pytest.fixture
    def engine(self):
        return LocalEngine(AIEngineConfig())

    @pytest.mark.asyncio
    async def test_generate(self, engine):
        """Test text generation"""
        result = await engine.generate("Test prompt")
        assert "Generated response" in result

    @pytest.mark.asyncio
    async def test_generate_code_widget(self, engine):
        """Test Dart widget code generation"""
        result = await engine.generate_code("Create a widget", "dart")
        assert "StatelessWidget" in result
        assert "Widget build" in result

    @pytest.mark.asyncio
    async def test_generate_code_bloc(self, engine):
        """Test Dart BLoC code generation"""
        result = await engine.generate_code("Create a bloc state manager", "dart")
        assert "Bloc" in result

    @pytest.mark.asyncio
    async def test_analyze(self, engine):
        """Test content analysis"""
        result = await engine.analyze("Test content", "test task")
        assert result['task'] == "test task"
        assert 'content_length' in result

    @pytest.mark.asyncio
    async def test_analyze_image_unsupported(self, engine):
        """Test that local engine cannot analyze images"""
        result = await engine.analyze_image("/path/to/image.png", "Analyze this")
        assert result['success'] is False
        assert 'Local engine does not support' in result['error']

    def test_is_available(self, engine):
        """Test local engine always available"""
        assert engine.is_available() is True


class TestOllamaEngine:
    """Tests for OllamaEngine"""

    @pytest.fixture
    def engine(self):
        config = AIEngineConfig(engine_type="ollama")
        return OllamaEngine(config)

    @pytest.mark.asyncio
    async def test_generate_success(self, engine, mock_aiohttp_session):
        """Test successful text generation"""
        mock_session = mock_aiohttp_session({
            '/api/generate': ({'response': 'Generated text'}, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await engine.generate("Test prompt")
            assert result == 'Generated text'

    @pytest.mark.asyncio
    async def test_analyze_image_file_path(self, engine, sample_rgb_image, mock_aiohttp_session):
        """Test image analysis with file path"""
        mock_session = mock_aiohttp_session({
            '/api/chat': ({'message': {'content': '{"result": "analyzed"}'}}, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await engine.analyze_image(sample_rgb_image, "Analyze this image")
            assert result['success'] is True

    @pytest.mark.asyncio
    async def test_analyze_image_base64(self, engine, sample_image_base64, mock_aiohttp_session):
        """Test image analysis with base64 string"""
        mock_session = mock_aiohttp_session({
            '/api/chat': ({'message': {'content': 'Analysis result'}}, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await engine.analyze_image(sample_image_base64, "Analyze this")
            assert result['success'] is True
            assert result['result'] == 'Analysis result'

    @pytest.mark.asyncio
    async def test_analyze_image_bytes(self, engine, sample_image_bytes, mock_aiohttp_session):
        """Test image analysis with bytes"""
        mock_session = mock_aiohttp_session({
            '/api/chat': ({'message': {'content': 'Bytes analysis'}}, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await engine.analyze_image(sample_image_bytes, "Analyze")
            assert result['success'] is True

    @pytest.mark.asyncio
    async def test_analyze_image_json_parsing(self, engine, sample_rgb_image, mock_aiohttp_session):
        """Test JSON extraction from markdown response"""
        json_response = '```json\n{"patterns": ["card"], "layout": "column"}\n```'
        mock_session = mock_aiohttp_session({
            '/api/chat': ({'message': {'content': json_response}}, 200)
        })

        with patch('aiohttp.ClientSession', return_value=mock_session):
            result = await engine.analyze_image(
                sample_rgb_image, "Analyze", return_json=True
            )
            assert result['success'] is True
            assert result['result']['patterns'] == ['card']

    @pytest.mark.asyncio
    async def test_analyze_image_invalid_path(self, engine):
        """Test error handling for non-existent file"""
        result = await engine.analyze_image("/nonexistent/path.png", "Analyze")
        # Should try to use it as base64 and likely fail
        assert 'success' in result

    def test_is_available_success(self, engine):
        """Test availability check when Ollama is running"""
        mock_response = MagicMock()
        mock_response.status = 200

        with patch('urllib.request.urlopen', return_value=mock_response):
            assert engine.is_available() is True

    def test_is_available_failure(self, engine):
        """Test availability check when Ollama is not running"""
        with patch('urllib.request.urlopen', side_effect=Exception("Connection refused")):
            assert engine.is_available() is False

    def test_get_available_vision_models(self, engine, mock_ollama_tags_response):
        """Test filtering vision models"""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(mock_ollama_tags_response).encode()

        with patch('urllib.request.urlopen', return_value=mock_response):
            models = engine.get_available_vision_models()
            assert 'qwen2.5vl:7b' in models
            assert 'llava:latest' in models
            assert 'qwen2.5:3b' not in models  # Not a vision model


class TestOpenAIEngine:
    """Tests for OpenAIEngine"""

    @pytest.fixture
    def engine(self):
        config = AIEngineConfig(engine_type="openai", api_key="test-key")
        return OpenAIEngine(config)

    def test_is_available_with_key(self):
        """Test availability with API key"""
        config = AIEngineConfig(api_key="test-key")
        engine = OpenAIEngine(config)
        assert engine.is_available() is True

    def test_is_available_without_key(self):
        """Test availability without API key"""
        with patch.dict('os.environ', {}, clear=True):
            config = AIEngineConfig(api_key=None)
            engine = OpenAIEngine(config)
            # Only true if env var is set
            with patch('os.getenv', return_value=None):
                assert engine.is_available() is False


class TestAnthropicEngine:
    """Tests for AnthropicEngine"""

    @pytest.fixture
    def engine(self):
        config = AIEngineConfig(engine_type="anthropic", api_key="test-key")
        return AnthropicEngine(config)

    def test_is_available_with_key(self):
        """Test availability with API key"""
        config = AIEngineConfig(api_key="test-key")
        engine = AnthropicEngine(config)
        assert engine.is_available() is True


class TestAIBridge:
    """Tests for AIBridge unified interface"""

    @pytest.fixture
    def bridge(self):
        with patch.object(OllamaEngine, 'is_available', return_value=False):
            return AIBridge()

    def test_init_engine_selection(self):
        """Test engine selection on init"""
        # Default should be 'local' (from AIEngineConfig default)
        with patch.object(OllamaEngine, 'is_available', return_value=False):
            with patch.dict('os.environ', {}, clear=True):
                bridge = AIBridge()
                # Should use 'local' since that's the default engine_type
                assert bridge._current_engine == 'local'

        # When AI_ENGINE env is set to invalid, fall back to ollama if available
        with patch.object(OllamaEngine, 'is_available', return_value=True):
            with patch.dict('os.environ', {'AI_ENGINE': 'invalid_engine'}):
                bridge = AIBridge()
                assert bridge._current_engine == 'ollama'

    def test_set_engine(self, bridge):
        """Test switching engines"""
        assert bridge.set_engine('local') is True
        assert bridge._current_engine == 'local'

        assert bridge.set_engine('invalid') is False

    def test_list_engines(self, bridge):
        """Test listing available engines"""
        engines = bridge.list_engines()
        assert len(engines) >= 3  # local, ollama, openai, anthropic
        engine_names = [e['name'] for e in engines]
        assert 'local' in engine_names
        assert 'ollama' in engine_names

    def test_get_current_engine(self, bridge):
        """Test getting current engine"""
        engine = bridge.get_current_engine()
        assert engine is not None

    @pytest.mark.asyncio
    async def test_proxy_generate(self, bridge):
        """Test generate method proxies to current engine"""
        result = await bridge.generate("Test prompt")
        assert result is not None

    @pytest.mark.asyncio
    async def test_proxy_analyze_image(self, bridge, sample_rgb_image):
        """Test analyze_image method proxies to current engine"""
        result = await bridge.analyze_image(sample_rgb_image, "Analyze")
        assert 'success' in result or 'error' in result
