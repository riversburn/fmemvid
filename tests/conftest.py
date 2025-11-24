"""
Shared test fixtures for fmemvid tests
"""

import pytest
import asyncio
import io
import base64
from pathlib import Path
from PIL import Image, ImageDraw
from unittest.mock import AsyncMock, MagicMock, patch


# Pytest-asyncio configuration
@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============== Image Fixtures ==============

@pytest.fixture
def sample_rgb_image(tmp_path):
    """Create simple RGB test image"""
    img = Image.new('RGB', (100, 100), color='red')
    path = tmp_path / "test_rgb.png"
    img.save(path)
    return str(path)


@pytest.fixture
def sample_rgba_image(tmp_path):
    """Create RGBA test image with transparency"""
    img = Image.new('RGBA', (100, 100), color=(255, 0, 0, 128))
    path = tmp_path / "test_rgba.png"
    img.save(path)
    return str(path)


@pytest.fixture
def sample_large_image(tmp_path):
    """Create oversized image for optimization tests"""
    img = Image.new('RGB', (3000, 3000), color='blue')
    path = tmp_path / "large_image.png"
    img.save(path)
    return str(path)


@pytest.fixture
def sample_ui_screenshot(tmp_path):
    """Create mock UI screenshot with distinct regions"""
    img = Image.new('RGB', (400, 800), color='#FFFFFF')
    draw = ImageDraw.Draw(img)
    # App bar (purple)
    draw.rectangle([0, 0, 400, 60], fill='#6200EE')
    # Card 1
    draw.rectangle([20, 80, 380, 200], fill='#E0E0E0')
    # Card 2
    draw.rectangle([20, 220, 380, 340], fill='#E0E0E0')
    # FAB (teal)
    draw.ellipse([330, 720, 380, 770], fill='#03DAC6')
    path = tmp_path / "ui_screenshot.png"
    img.save(path)
    return str(path)


@pytest.fixture
def sample_image_base64():
    """Return base64 encoded test image"""
    img = Image.new('RGB', (10, 10), color='blue')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


@pytest.fixture
def sample_image_bytes():
    """Return test image as bytes"""
    img = Image.new('RGB', (10, 10), color='green')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return buffer.getvalue()


# ============== Mock Flutter Project Fixtures ==============

@pytest.fixture
def mock_flutter_project(tmp_path):
    """Create minimal mock Flutter project"""
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "main.dart").write_text("""
import 'package:flutter/material.dart';

void main() => runApp(MyApp());

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      home: Scaffold(
        body: Container(
          child: Text('Hello'),
        ),
      ),
    );
  }
}
""")
    (tmp_path / "pubspec.yaml").write_text("""
name: test_app
version: 1.0.0

dependencies:
  flutter:
    sdk: flutter
  provider: ^6.0.0
  dio: ^5.0.0

dev_dependencies:
  flutter_test:
    sdk: flutter
  mockito: ^5.0.0
""")
    return str(tmp_path)


@pytest.fixture
def mock_flutter_project_with_issues(tmp_path):
    """Create Flutter project with performance/accessibility issues"""
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "screen.dart").write_text("""
import 'package:flutter/material.dart';

class MyScreen extends StatefulWidget {
  @override
  _MyScreenState createState() => _MyScreenState();
}

class _MyScreenState extends State<MyScreen> {
  StreamSubscription? _subscription;
  AnimationController? _controller;
  TextEditingController _textController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _subscription = Stream.periodic(Duration(seconds: 1)).listen((_) {
      setState(() async {
        await Future.delayed(Duration(seconds: 1));
      });
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: ListView(
        children: [
          Image.network('https://example.com/img.png'),
          IconButton(onPressed: () {}, icon: Icon(Icons.add)),
          TextField(),
          Text('Hello', style: TextStyle(fontSize: 16)),
          Container(height: 20, width: 20),
        ],
      ),
    );
  }
  // Missing dispose method!
}
""")
    (tmp_path / "pubspec.yaml").write_text("""
name: test_app
dependencies:
  flutter:
    sdk: flutter
""")
    return str(tmp_path)


@pytest.fixture
def mock_assets_directory(tmp_path):
    """Create mock assets directory with various images"""
    assets = tmp_path / "assets"
    assets.mkdir()
    # Create different image types
    Image.new('RGB', (500, 500), 'red').save(assets / "image1.png")
    Image.new('RGB', (500, 500), 'blue').save(assets / "image2.jpg")
    Image.new('RGBA', (500, 500), (0, 255, 0, 128)).save(assets / "image3.png")
    # Create a large image
    Image.new('RGB', (3000, 3000), 'yellow').save(assets / "large.png")
    return str(assets)


# ============== Mock API Response Fixtures ==============

@pytest.fixture
def mock_pubdev_package_response():
    """Mock pub.dev package API response"""
    return {
        "name": "provider",
        "latest": {
            "version": "6.0.5",
            "pubspec": {
                "name": "provider",
                "description": "A wrapper around InheritedWidget to make them easier to use and more reusable.",
                "homepage": "https://github.com/rrousselGit/provider",
                "repository": "https://github.com/rrousselGit/provider",
                "environment": {
                    "sdk": ">=2.17.0 <4.0.0"
                }
            },
            "published": "2023-10-01T00:00:00.000Z"
        }
    }


@pytest.fixture
def mock_pubdev_score_response():
    """Mock pub.dev score API response"""
    return {
        "likeCount": 5000,
        "grantedPoints": 130,
        "maxPoints": 140,
        "popularityScore": 0.95
    }


@pytest.fixture
def mock_pubdev_search_response():
    """Mock pub.dev search API response"""
    return {
        "packages": [
            {"package": "provider"},
            {"package": "riverpod"},
            {"package": "bloc"}
        ]
    }


@pytest.fixture
def mock_ollama_response():
    """Mock Ollama generate API response"""
    return {"response": "Generated text response"}


@pytest.fixture
def mock_ollama_vision_response():
    """Mock Ollama vision API response"""
    return {
        "message": {
            "content": '{"patterns": ["app_bar", "card", "fab"], "layout_type": "column", "widgets": ["Scaffold", "AppBar", "Card"], "interactive_elements": 3}'
        }
    }


@pytest.fixture
def mock_ollama_tags_response():
    """Mock Ollama /api/tags response"""
    return {
        "models": [
            {"name": "qwen2.5:3b"},
            {"name": "qwen2.5vl:7b"},
            {"name": "llava:latest"},
            {"name": "minicpm-v:latest"}
        ]
    }


# ============== Mock Helpers ==============

@pytest.fixture
def mock_aiohttp_get():
    """Helper to mock aiohttp GET requests"""
    def _mock(response_data, status=200):
        mock_response = AsyncMock()
        mock_response.status = status
        mock_response.json = AsyncMock(return_value=response_data)
        mock_response.text = AsyncMock(return_value=str(response_data))
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=None)
        return mock_response
    return _mock


@pytest.fixture
def mock_aiohttp_session(mock_aiohttp_get):
    """Mock aiohttp ClientSession"""
    def _mock(responses):
        """
        responses: dict mapping URL patterns to (data, status) tuples
        """
        session = MagicMock()

        def get_side_effect(url, **kwargs):
            for pattern, (data, status) in responses.items():
                if pattern in url:
                    return mock_aiohttp_get(data, status)
            return mock_aiohttp_get({}, 404)

        def post_side_effect(url, **kwargs):
            for pattern, (data, status) in responses.items():
                if pattern in url:
                    return mock_aiohttp_get(data, status)
            return mock_aiohttp_get({}, 404)

        session.get = MagicMock(side_effect=get_side_effect)
        session.post = MagicMock(side_effect=post_side_effect)
        session.__aenter__ = AsyncMock(return_value=session)
        session.__aexit__ = AsyncMock(return_value=None)
        return session
    return _mock
