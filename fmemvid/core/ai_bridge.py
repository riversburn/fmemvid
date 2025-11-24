"""
AI Bridge Abstraction for fmemvid
Provides pluggable AI engine interface following memvid-env protocol
"""

import os
import json
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
import base64
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


@dataclass
class AIEngineConfig:
    """Configuration for AI Engine"""
    engine_type: str = "local"  # local, openai, anthropic, custom
    model_name: str = "default"
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 30

    @classmethod
    def from_env(cls, env_path: str = "/Users/kckc/Desktop/fmemvid/memvid-env") -> 'AIEngineConfig':
        """Load configuration from memvid-env"""
        config_file = Path(env_path) / "config.json"

        if config_file.exists():
            with open(config_file, 'r') as f:
                data = json.load(f)
                return cls(**data.get('ai_engine', {}))

        # Default configuration
        return cls()


class AIEngineBase(ABC):
    """Abstract base class for AI engines"""

    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from prompt"""
        pass

    @abstractmethod
    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code from prompt"""
        pass

    @abstractmethod
    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content for specific task"""
        pass

    @abstractmethod
    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Analyze image with vision model

        Args:
            image: Either a file path (str) or base64-encoded image bytes
            prompt: The analysis prompt
            **kwargs: Additional parameters (model override, etc.)

        Returns:
            Dict with analysis results
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if engine is available"""
        pass


class LocalEngine(AIEngineBase):
    """Local/Template-based engine (no external API required)"""

    def __init__(self, config: AIEngineConfig):
        self.config = config
        self._templates: Dict[str, str] = {}

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate using templates or patterns"""
        # For local engine, return structured response based on prompt keywords
        return f"Generated response for: {prompt[:100]}..."

    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code using templates"""
        if language == "dart":
            return self._generate_dart_code(prompt)
        return f"// Code generation for {language}\n// Prompt: {prompt}"

    def _generate_dart_code(self, prompt: str) -> str:
        """Generate Dart code based on prompt"""
        prompt_lower = prompt.lower()

        if "widget" in prompt_lower:
            return """
import 'package:flutter/material.dart';

class GeneratedWidget extends StatelessWidget {
  const GeneratedWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      child: const Text('Generated Widget'),
    );
  }
}
"""
        elif "bloc" in prompt_lower or "state" in prompt_lower:
            return """
import 'package:flutter_bloc/flutter_bloc.dart';

// Events
abstract class GeneratedEvent {}

// States
abstract class GeneratedState {}

class GeneratedInitial extends GeneratedState {}

// Bloc
class GeneratedBloc extends Bloc<GeneratedEvent, GeneratedState> {
  GeneratedBloc() : super(GeneratedInitial()) {
    // Add event handlers
  }
}
"""
        return f"// Generated code for: {prompt}"

    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content"""
        return {
            'task': task,
            'content_length': len(content),
            'analysis': f'Analysis completed for task: {task}'
        }

    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Local engine cannot analyze images - returns placeholder"""
        return {
            'success': False,
            'error': 'Local engine does not support image analysis. Use Ollama with a vision model.',
            'prompt': prompt
        }

    def is_available(self) -> bool:
        """Local engine is always available"""
        return True


class OllamaEngine(AIEngineBase):
    """Ollama local LLM engine with vision support"""

    # Vision-capable models
    VISION_MODELS = ['llava', 'bakllava', 'llava-llama3', 'moondream', 'minicpm-v', 'qwen2.5vl', 'qwen2-vl']

    def __init__(self, config: AIEngineConfig):
        self.config = config
        self.base_url = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
        self.model = os.getenv('OLLAMA_MODEL', 'qwen2.5:3b')
        self.vision_model = os.getenv('OLLAMA_VISION_MODEL', 'qwen2.5vl:7b')

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate using Ollama API"""
        import aiohttp

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": kwargs.get('model', self.model),
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": kwargs.get('temperature', self.config.temperature),
                            "num_predict": kwargs.get('max_tokens', self.config.max_tokens)
                        }
                    },
                    timeout=aiohttp.ClientTimeout(total=self.config.timeout)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('response', '')
                    else:
                        error_text = await response.text()
                        logger.error(f"Ollama error: {error_text}")
                        return f"Error: {error_text}"
        except Exception as e:
            logger.error(f"Ollama generation error: {e}")
            return f"Error: {e}"

    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code using Ollama"""
        code_prompt = f"""Generate {language} code for the following requirement.
Provide ONLY the code without explanations or markdown formatting.

Requirement: {prompt}

Code:"""
        return await self.generate(code_prompt, **kwargs)

    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content using Ollama"""
        analysis_prompt = f"""Analyze the following content for {task}.
Provide your analysis as valid JSON.

Content:
{content}

JSON Analysis:"""
        result = await self.generate(analysis_prompt, **kwargs)
        try:
            return json.loads(result)
        except:
            return {'raw_analysis': result}

    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Analyze image using Ollama vision model

        Args:
            image: Either a file path (str) or base64-encoded image string
            prompt: The analysis prompt
            **kwargs: model (override vision model), return_json (parse as JSON)

        Returns:
            Dict with analysis results
        """
        import aiohttp

        # Get image as base64
        if isinstance(image, str):
            if Path(image).exists():
                # It's a file path - read and encode
                with open(image, 'rb') as f:
                    image_data = base64.b64encode(f.read()).decode('utf-8')
            else:
                # Assume it's already base64
                image_data = image
        elif isinstance(image, bytes):
            image_data = base64.b64encode(image).decode('utf-8')
        else:
            return {'success': False, 'error': 'Invalid image format'}

        # Use vision model
        model = kwargs.get('model', self.vision_model)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": model,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt,
                                "images": [image_data]
                            }
                        ],
                        "stream": False,
                        "options": {
                            "temperature": kwargs.get('temperature', 0.3),
                            "num_predict": kwargs.get('max_tokens', 4096)
                        }
                    },
                    timeout=aiohttp.ClientTimeout(total=kwargs.get('timeout', 120))
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        content = data.get('message', {}).get('content', '')

                        # Try to parse as JSON if requested
                        if kwargs.get('return_json', False):
                            try:
                                # Extract JSON from response (handle markdown code blocks)
                                json_match = content
                                if '```json' in content:
                                    json_match = content.split('```json')[1].split('```')[0]
                                elif '```' in content:
                                    json_match = content.split('```')[1].split('```')[0]
                                return {'success': True, 'result': json.loads(json_match.strip())}
                            except:
                                return {'success': True, 'result': content}

                        return {'success': True, 'result': content}
                    else:
                        error_text = await response.text()
                        logger.error(f"Ollama vision error: {error_text}")
                        return {'success': False, 'error': error_text}
        except Exception as e:
            logger.error(f"Ollama vision error: {e}")
            return {'success': False, 'error': str(e)}

    def is_available(self) -> bool:
        """Check if Ollama is available"""
        import urllib.request
        try:
            req = urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=2)
            return req.status == 200
        except:
            return False

    def get_available_vision_models(self) -> List[str]:
        """Get list of available vision models"""
        import urllib.request
        try:
            req = urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=2)
            if req.status == 200:
                data = json.loads(req.read().decode())
                models = [m['name'] for m in data.get('models', [])]
                return [m for m in models if any(v in m.lower() for v in self.VISION_MODELS)]
        except:
            pass
        return []


class OpenAIEngine(AIEngineBase):
    """OpenAI API engine (requires API key)"""

    def __init__(self, config: AIEngineConfig):
        self.config = config
        self._client = None

    def _get_client(self):
        """Get or create OpenAI client"""
        if self._client is None:
            try:
                import openai
                self._client = openai.AsyncOpenAI(
                    api_key=self.config.api_key or os.getenv('OPENAI_API_KEY'),
                    base_url=self.config.api_base
                )
            except ImportError:
                logger.warning("OpenAI package not installed")
                return None
        return self._client

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate using OpenAI API"""
        client = self._get_client()
        if not client:
            return "OpenAI client not available"

        try:
            response = await client.chat.completions.create(
                model=self.config.model_name or "gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=kwargs.get('temperature', self.config.temperature),
                max_tokens=kwargs.get('max_tokens', self.config.max_tokens)
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return f"Error: {e}"

    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code using OpenAI"""
        code_prompt = f"Generate {language} code for the following:\n\n{prompt}\n\nProvide only the code, no explanations."
        return await self.generate(code_prompt, **kwargs)

    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content using OpenAI"""
        analysis_prompt = f"Analyze the following content for {task}:\n\n{content}\n\nProvide structured JSON analysis."
        result = await self.generate(analysis_prompt, **kwargs)
        try:
            return json.loads(result)
        except:
            return {'raw_analysis': result}

    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Analyze image using OpenAI Vision"""
        client = self._get_client()
        if not client:
            return {'success': False, 'error': 'OpenAI client not available'}

        # Get image as base64
        if isinstance(image, str) and Path(image).exists():
            with open(image, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
        elif isinstance(image, bytes):
            image_data = base64.b64encode(image).decode('utf-8')
        else:
            image_data = image

        try:
            response = await client.chat.completions.create(
                model=kwargs.get('model', 'gpt-4o'),
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data}"}}
                        ]
                    }
                ],
                max_tokens=kwargs.get('max_tokens', 4096)
            )
            content = response.choices[0].message.content
            return {'success': True, 'result': content}
        except Exception as e:
            logger.error(f"OpenAI vision error: {e}")
            return {'success': False, 'error': str(e)}

    def is_available(self) -> bool:
        """Check if OpenAI is available"""
        return bool(self.config.api_key or os.getenv('OPENAI_API_KEY'))


class AnthropicEngine(AIEngineBase):
    """Anthropic Claude API engine"""

    def __init__(self, config: AIEngineConfig):
        self.config = config
        self._client = None

    def _get_client(self):
        """Get or create Anthropic client"""
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.AsyncAnthropic(
                    api_key=self.config.api_key or os.getenv('ANTHROPIC_API_KEY')
                )
            except ImportError:
                logger.warning("Anthropic package not installed")
                return None
        return self._client

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate using Anthropic API"""
        client = self._get_client()
        if not client:
            return "Anthropic client not available"

        try:
            response = await client.messages.create(
                model=self.config.model_name or "claude-3-sonnet-20240229",
                max_tokens=kwargs.get('max_tokens', self.config.max_tokens),
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic generation error: {e}")
            return f"Error: {e}"

    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code using Anthropic"""
        code_prompt = f"Generate {language} code for the following:\n\n{prompt}\n\nProvide only the code, no explanations."
        return await self.generate(code_prompt, **kwargs)

    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content using Anthropic"""
        analysis_prompt = f"Analyze the following content for {task}:\n\n{content}\n\nProvide structured JSON analysis."
        result = await self.generate(analysis_prompt, **kwargs)
        try:
            return json.loads(result)
        except:
            return {'raw_analysis': result}

    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Analyze image using Anthropic Claude Vision"""
        client = self._get_client()
        if not client:
            return {'success': False, 'error': 'Anthropic client not available'}

        # Get image as base64
        if isinstance(image, str) and Path(image).exists():
            with open(image, 'rb') as f:
                image_data = base64.b64encode(f.read()).decode('utf-8')
            # Detect media type from extension
            ext = Path(image).suffix.lower()
            media_type = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'gif': 'image/gif', 'webp': 'image/webp'}.get(ext, 'image/png')
        elif isinstance(image, bytes):
            image_data = base64.b64encode(image).decode('utf-8')
            media_type = 'image/png'
        else:
            image_data = image
            media_type = 'image/png'

        try:
            response = await client.messages.create(
                model=kwargs.get('model', 'claude-3-sonnet-20240229'),
                max_tokens=kwargs.get('max_tokens', 4096),
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": image_data}},
                            {"type": "text", "text": prompt}
                        ]
                    }
                ]
            )
            content = response.content[0].text
            return {'success': True, 'result': content}
        except Exception as e:
            logger.error(f"Anthropic vision error: {e}")
            return {'success': False, 'error': str(e)}

    def is_available(self) -> bool:
        """Check if Anthropic is available"""
        return bool(self.config.api_key or os.getenv('ANTHROPIC_API_KEY'))


class AIBridge:
    """
    AI Bridge - Main interface for AI operations
    Provides unified access to multiple AI engines
    """

    def __init__(self, config: Optional[AIEngineConfig] = None):
        self.config = config or AIEngineConfig.from_env()
        self._engines: Dict[str, AIEngineBase] = {}
        self._current_engine: Optional[str] = None
        self._initialize_engines()

    def _initialize_engines(self):
        """Initialize available engines"""
        # Always add local engine
        self._engines['local'] = LocalEngine(self.config)

        # Add Ollama engine (local LLM)
        ollama_config = AIEngineConfig(
            engine_type='ollama',
            model_name=os.getenv('OLLAMA_MODEL', 'qwen2.5:3b'),
            timeout=120  # Longer timeout for local inference
        )
        self._engines['ollama'] = OllamaEngine(ollama_config)

        # Add OpenAI if configured
        openai_config = AIEngineConfig(
            engine_type='openai',
            api_key=os.getenv('OPENAI_API_KEY'),
            model_name='gpt-4'
        )
        self._engines['openai'] = OpenAIEngine(openai_config)

        # Add Anthropic if configured
        anthropic_config = AIEngineConfig(
            engine_type='anthropic',
            api_key=os.getenv('ANTHROPIC_API_KEY'),
            model_name='claude-3-sonnet-20240229'
        )
        self._engines['anthropic'] = AnthropicEngine(anthropic_config)

        # Set default engine based on AI_ENGINE env var
        self._current_engine = os.getenv('AI_ENGINE', self.config.engine_type)
        if self._current_engine not in self._engines:
            # Fallback: prefer ollama if available, else local
            if self._engines['ollama'].is_available():
                self._current_engine = 'ollama'
            else:
                self._current_engine = 'local'

    def set_engine(self, engine_type: str) -> bool:
        """Set the current AI engine"""
        if engine_type in self._engines:
            self._current_engine = engine_type
            return True
        return False

    def get_current_engine(self) -> AIEngineBase:
        """Get the current engine"""
        return self._engines[self._current_engine]

    def list_engines(self) -> List[Dict[str, Any]]:
        """List all available engines"""
        return [
            {
                'name': name,
                'available': engine.is_available(),
                'current': name == self._current_engine
            }
            for name, engine in self._engines.items()
        ]

    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate text using current engine"""
        engine = self.get_current_engine()
        return await engine.generate(prompt, **kwargs)

    async def generate_code(self, prompt: str, language: str = "dart", **kwargs) -> str:
        """Generate code using current engine"""
        engine = self.get_current_engine()
        return await engine.generate_code(prompt, language, **kwargs)

    async def analyze(self, content: str, task: str, **kwargs) -> Dict[str, Any]:
        """Analyze content using current engine"""
        engine = self.get_current_engine()
        return await engine.analyze(content, task, **kwargs)

    async def analyze_image(self, image: Union[str, bytes], prompt: str, **kwargs) -> Dict[str, Any]:
        """Analyze image using current engine's vision capability"""
        engine = self.get_current_engine()
        return await engine.analyze_image(image, prompt, **kwargs)


# Global AI Bridge instance
ai_bridge = AIBridge()
