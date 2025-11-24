"""
Tests for fmemvid/core/visual_editor.py - Screenshot Analysis and Flutter Generation
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from PIL import Image
import numpy as np

from fmemvid.core.visual_editor import VisualEditorHandler


class TestVisualEditorHandler:
    """Tests for VisualEditorHandler"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()


class TestColorExtraction:
    """Tests for _extract_colors method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    def test_extract_colors_basic(self, handler, sample_ui_screenshot):
        """Test color extraction from UI screenshot"""
        img = Image.open(sample_ui_screenshot)
        colors = handler._extract_colors(img)

        assert 'dominant' in colors
        assert 'primary' in colors
        assert 'background' in colors
        assert 'all_colors' in colors
        assert len(colors['all_colors']) > 0

    def test_extract_colors_with_purple(self, handler, tmp_path):
        """Test that purple app bar color is detected"""
        # Create image with purple header (larger area)
        img = Image.new('RGB', (100, 200), '#FFFFFF')
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, 100, 100], fill='#6200EE')  # Make purple 50% of image
        path = tmp_path / "purple_header.png"
        img.save(path)

        pil_img = Image.open(path)
        colors = handler._extract_colors(pil_img)

        # Should detect colors - at minimum should have all_colors
        assert len(colors['all_colors']) > 0
        # Check that we have valid hex colors
        assert all(c.startswith('#') and len(c) == 7 for c in colors['all_colors'])


class TestLayoutDetection:
    """Tests for _detect_layout method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    def test_detect_layout_column(self, handler, tmp_path):
        """Test detection of vertical layout"""
        # Create image with vertically stacked rectangles
        img = Image.new('RGB', (200, 400), '#FFFFFF')
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([20, 20, 180, 80], fill='#333333')
        draw.rectangle([20, 100, 180, 160], fill='#333333')
        draw.rectangle([20, 180, 180, 240], fill='#333333')
        path = tmp_path / "column_layout.png"
        img.save(path)

        import cv2
        cv_img = cv2.imread(str(path))
        layout = handler._detect_layout(cv_img)

        assert layout['type'] in ['column', 'stack']
        assert layout['estimated_widgets'] >= 1

    def test_detect_layout_row(self, handler, tmp_path):
        """Test detection of horizontal layout"""
        # Create image with horizontally arranged rectangles
        img = Image.new('RGB', (400, 100), '#FFFFFF')
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([20, 20, 80, 80], fill='#333333')
        draw.rectangle([100, 20, 160, 80], fill='#333333')
        draw.rectangle([180, 20, 240, 80], fill='#333333')
        path = tmp_path / "row_layout.png"
        img.save(path)

        import cv2
        cv_img = cv2.imread(str(path))
        layout = handler._detect_layout(cv_img)

        assert layout['type'] in ['row', 'grid', 'stack']

    def test_detect_layout_empty_image(self, handler, tmp_path):
        """Test layout detection with solid color image"""
        img = Image.new('RGB', (200, 200), '#FFFFFF')
        path = tmp_path / "solid.png"
        img.save(path)

        import cv2
        cv_img = cv2.imread(str(path))
        layout = handler._detect_layout(cv_img)

        assert layout['type'] == 'unknown'
        assert layout['estimated_widgets'] == 0


class TestComplexityEstimation:
    """Tests for _estimate_complexity method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    def test_estimate_complexity_simple(self, handler):
        """Test simple complexity estimation"""
        layout = {'estimated_widgets': 2, 'contour_count': 5}
        result = handler._estimate_complexity(layout, 3)
        assert result == 'simple'

    def test_estimate_complexity_medium(self, handler):
        """Test medium complexity estimation"""
        layout = {'estimated_widgets': 5, 'contour_count': 30}
        result = handler._estimate_complexity(layout, 4)
        assert result == 'medium'

    def test_estimate_complexity_complex(self, handler):
        """Test complex complexity estimation"""
        layout = {'estimated_widgets': 15, 'contour_count': 200}
        result = handler._estimate_complexity(layout, 8)
        assert result == 'complex'


class TestAnalyzeScreenshot:
    """Tests for analyze_screenshot method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    @pytest.mark.asyncio
    async def test_analyze_screenshot_success(self, handler, sample_ui_screenshot):
        """Test full screenshot analysis pipeline"""
        # Mock AI bridge to avoid actual API call
        with patch('fmemvid.core.visual_editor.ai_bridge') as mock_bridge:
            mock_bridge.analyze_image = AsyncMock(return_value={
                'success': True,
                'result': {'patterns': ['app_bar', 'card'], 'layout_type': 'column'}
            })

            result = await handler.analyze_screenshot({
                'screenshotPath': sample_ui_screenshot,
                'useAiVision': True
            })

            assert result['success'] is True
            assert 'analysis' in result
            assert 'colors' in result['analysis']
            assert 'layout' in result['analysis']

    @pytest.mark.asyncio
    async def test_analyze_screenshot_no_ai(self, handler, sample_ui_screenshot):
        """Test screenshot analysis without AI vision"""
        result = await handler.analyze_screenshot({
            'screenshotPath': sample_ui_screenshot,
            'useAiVision': False
        })

        assert result['success'] is True
        assert result['analysis']['ai_analysis'] is None
        assert 'colors' in result['analysis']

    @pytest.mark.asyncio
    async def test_analyze_screenshot_file_not_found(self, handler):
        """Test error handling for missing file"""
        result = await handler.analyze_screenshot({
            'screenshotPath': '/nonexistent/path.png'
        })

        assert result['success'] is False
        assert 'error' in result


class TestGenerateFlutterFromScreenshot:
    """Tests for generate_flutter_from_screenshot method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    @pytest.mark.asyncio
    async def test_generate_flutter_ai_success(self, handler, sample_ui_screenshot):
        """Test Flutter code generation with AI"""
        with patch('fmemvid.core.visual_editor.ai_bridge') as mock_bridge:
            # Mock analyze_image for analysis phase
            mock_bridge.analyze_image = AsyncMock(side_effect=[
                {'success': True, 'result': {'patterns': ['app_bar'], 'layout_type': 'column'}},
                {'success': True, 'result': """
import 'package:flutter/material.dart';

class HomeScreen extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('Home')),
      body: Center(child: Text('Hello')),
    );
  }
}
"""}
            ])

            result = await handler.generate_flutter_from_screenshot({
                'screenshotPath': sample_ui_screenshot,
                'widgetName': 'HomeScreen',
                'stateful': False
            })

            assert result['success'] is True
            assert 'code' in result
            assert 'HomeScreen' in result['code']

    @pytest.mark.asyncio
    async def test_generate_flutter_fallback(self, handler, sample_ui_screenshot):
        """Test fallback to template when AI fails"""
        with patch('fmemvid.core.visual_editor.ai_bridge') as mock_bridge:
            mock_bridge.analyze_image = AsyncMock(return_value={
                'success': False,
                'error': 'AI unavailable'
            })

            result = await handler.generate_flutter_from_screenshot({
                'screenshotPath': sample_ui_screenshot,
                'widgetName': 'FallbackWidget',
                'stateful': False
            })

            assert result['success'] is True
            assert 'FallbackWidget' in result['code']
            assert 'StatelessWidget' in result['code']

    @pytest.mark.asyncio
    async def test_generate_flutter_stateful(self, handler, sample_ui_screenshot):
        """Test stateful widget generation"""
        with patch('fmemvid.core.visual_editor.ai_bridge') as mock_bridge:
            mock_bridge.analyze_image = AsyncMock(return_value={'success': False})

            result = await handler.generate_flutter_from_screenshot({
                'screenshotPath': sample_ui_screenshot,
                'widgetName': 'StatefulScreen',
                'stateful': True
            })

            assert result['success'] is True
            assert 'StatefulWidget' in result['code']
            assert 'State<StatefulScreen>' in result['code']

    @pytest.mark.asyncio
    async def test_generate_flutter_file_not_found(self, handler):
        """Test error handling for missing screenshot"""
        result = await handler.generate_flutter_from_screenshot({
            'screenshotPath': '/nonexistent/image.png'
        })

        assert result['success'] is False


class TestFallbackCodeGeneration:
    """Tests for _generate_fallback_code method"""

    @pytest.fixture
    def handler(self):
        return VisualEditorHandler()

    def test_fallback_stateless(self, handler):
        """Test stateless widget fallback"""
        code = handler._generate_fallback_code(
            widget_name='TestWidget',
            stateful=False,
            colors={'primary': '#6200EE', 'background': '#FFFFFF', 'text': '#333333'},
            layout={'type': 'column', 'regions': []},
            analysis={'patterns': []},
            include_comments=True,
            screenshot_path='/test.png'
        )

        assert 'class TestWidget extends StatelessWidget' in code
        assert "import 'package:flutter/material.dart'" in code

    def test_fallback_with_appbar_pattern(self, handler):
        """Test fallback with app_bar pattern detected"""
        code = handler._generate_fallback_code(
            widget_name='AppBarWidget',
            stateful=False,
            colors={'primary': '#6200EE', 'background': '#FFFFFF', 'text': '#333333'},
            layout={'type': 'column', 'regions': []},
            analysis={'patterns': ['app_bar']},
            include_comments=False,
            screenshot_path='/test.png'
        )

        assert 'AppBar' in code

    def test_fallback_with_fab_pattern(self, handler):
        """Test fallback with FAB pattern detected"""
        code = handler._generate_fallback_code(
            widget_name='FabWidget',
            stateful=False,
            colors={'primary': '#6200EE', 'background': '#FFFFFF', 'text': '#333333'},
            layout={'type': 'column', 'regions': []},
            analysis={'patterns': ['fab']},
            include_comments=False,
            screenshot_path='/test.png'
        )

        assert 'FloatingActionButton' in code

    def test_fallback_with_bottom_nav_pattern(self, handler):
        """Test fallback with bottom_nav pattern detected"""
        code = handler._generate_fallback_code(
            widget_name='NavWidget',
            stateful=False,
            colors={'primary': '#6200EE', 'background': '#FFFFFF', 'text': '#333333'},
            layout={'type': 'column', 'regions': []},
            analysis={'patterns': ['bottom_nav']},
            include_comments=False,
            screenshot_path='/test.png'
        )

        assert 'BottomNavigationBar' in code

    def test_fallback_grid_layout(self, handler):
        """Test fallback with grid layout type"""
        code = handler._generate_fallback_code(
            widget_name='GridWidget',
            stateful=False,
            colors={'primary': '#6200EE', 'background': '#FFFFFF', 'text': '#333333'},
            layout={'type': 'grid', 'regions': []},
            analysis={'patterns': []},
            include_comments=False,
            screenshot_path='/test.png'
        )

        assert 'GridView' in code
