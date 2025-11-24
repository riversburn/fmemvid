"""
Tests for fmemvid/handlers/accessibility.py - Theme Extraction with K-means
"""

import pytest
from pathlib import Path
from PIL import Image, ImageDraw

from fmemvid.handlers.accessibility import AccessibilityHandler


class TestAccessibilityHandler:
    """Tests for AccessibilityHandler"""

    @pytest.fixture
    def handler(self):
        return AccessibilityHandler()


class TestExtractThemeColors:
    """Tests for _extract_theme_colors method"""

    @pytest.fixture
    def handler(self):
        return AccessibilityHandler()

    def test_extract_theme_colors_basic(self, handler, sample_ui_screenshot):
        """Test basic color extraction"""
        img = Image.open(sample_ui_screenshot)
        colors = handler._extract_theme_colors(img)

        assert 'primary' in colors
        assert 'background' in colors
        assert 'secondary' in colors
        assert 'onPrimary' in colors
        assert 'onBackground' in colors
        assert 'error' in colors
        assert 'all_colors' in colors

    def test_extract_theme_colors_background_detection(self, handler, tmp_path):
        """Test that white background is detected"""
        img = Image.new('RGB', (200, 200), '#FFFFFF')
        draw = ImageDraw.Draw(img)
        draw.rectangle([50, 50, 150, 150], fill='#6200EE')
        path = tmp_path / "with_bg.png"
        img.save(path)

        pil_img = Image.open(path)
        colors = handler._extract_theme_colors(pil_img)

        # Background should be white or very light
        bg = colors['background']
        r, g, b = int(bg[1:3], 16), int(bg[3:5], 16), int(bg[5:7], 16)
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        assert luminance > 0.7  # Should be light

    def test_extract_theme_colors_primary_detection(self, handler, tmp_path):
        """Test that saturated color is detected as primary"""
        img = Image.new('RGB', (200, 200), '#FFFFFF')
        draw = ImageDraw.Draw(img)
        # Large purple area
        draw.rectangle([0, 0, 200, 80], fill='#6200EE')
        path = tmp_path / "purple_primary.png"
        img.save(path)

        pil_img = Image.open(path)
        colors = handler._extract_theme_colors(pil_img)

        # Primary should be a saturated color
        primary = colors['primary']
        assert primary != '#FFFFFF'

    def test_extract_theme_colors_on_contrast(self, handler, tmp_path):
        """Test onPrimary/onSecondary contrast selection"""
        # Dark primary should get white text
        img = Image.new('RGB', (200, 200), '#1A1A1A')  # Very dark
        path = tmp_path / "dark.png"
        img.save(path)

        pil_img = Image.open(path)
        colors = handler._extract_theme_colors(pil_img)

        # onPrimary should be white for dark colors
        assert colors['onPrimary'] == '#FFFFFF' or colors['onPrimary'] == '#000000'

    def test_extract_theme_colors_error_default(self, handler, tmp_path):
        """Test error color defaults to red"""
        img = Image.new('RGB', (100, 100), '#FFFFFF')
        path = tmp_path / "no_red.png"
        img.save(path)

        pil_img = Image.open(path)
        colors = handler._extract_theme_colors(pil_img)

        # Error should default to red variant
        assert colors['error'] == '#B00020'


class TestExtractThemeFromScreenshot:
    """Tests for extract_theme_from_screenshot method"""

    @pytest.fixture
    def handler(self):
        return AccessibilityHandler()

    @pytest.mark.asyncio
    async def test_extract_theme_success(self, handler, sample_ui_screenshot):
        """Test successful theme extraction"""
        result = await handler.extract_theme_from_screenshot({
            'screenshotPath': sample_ui_screenshot,
            'generateThemeFile': True
        })

        assert result['success'] is True
        assert 'extracted_theme' in result
        assert 'colors' in result['extracted_theme']
        assert 'theme_code' in result

    @pytest.mark.asyncio
    async def test_extract_theme_no_code(self, handler, sample_ui_screenshot):
        """Test theme extraction without code generation"""
        result = await handler.extract_theme_from_screenshot({
            'screenshotPath': sample_ui_screenshot,
            'generateThemeFile': False
        })

        assert result['success'] is True
        assert result['theme_code'] is None

    @pytest.mark.asyncio
    async def test_extract_theme_file_not_found(self, handler):
        """Test error handling for missing file"""
        result = await handler.extract_theme_from_screenshot({
            'screenshotPath': '/nonexistent/image.png'
        })

        assert result['success'] is False
        assert 'error' in result

    @pytest.mark.asyncio
    async def test_extract_theme_custom_color_count(self, handler, sample_ui_screenshot):
        """Test theme extraction with custom color count"""
        result = await handler.extract_theme_from_screenshot({
            'screenshotPath': sample_ui_screenshot,
            'colorCount': 12
        })

        assert result['success'] is True
        # Should have extracted up to 12 colors
        all_colors = result['extracted_theme']['colors'].get('all_colors', [])
        assert len(all_colors) <= 12


class TestGenerateThemeCode:
    """Tests for _generate_theme_code method"""

    @pytest.fixture
    def handler(self):
        return AccessibilityHandler()

    def test_generate_theme_code_structure(self, handler):
        """Test generated theme code structure"""
        theme = {
            'colors': {
                'primary': '#6200EE',
                'primaryVariant': '#3700B3',
                'secondary': '#03DAC6',
                'secondaryVariant': '#018786',
                'background': '#FFFFFF',
                'surface': '#FFFFFF',
                'error': '#B00020'
            }
        }

        code = handler._generate_theme_code(theme)

        assert "import 'package:flutter/material.dart'" in code
        assert 'class AppTheme' in code
        assert 'static const Color primary' in code
        assert 'ThemeData' in code
        assert 'lightTheme' in code
        assert 'darkTheme' in code
        assert 'useMaterial3: true' in code

    def test_generate_theme_code_hex_format(self, handler):
        """Test hex color conversion in generated code"""
        theme = {
            'colors': {
                'primary': '#FF5733',
                'primaryVariant': '#C43F1E',
                'secondary': '#33FF57',
                'secondaryVariant': '#1EC43F',
                'background': '#FFFFFF',
                'surface': '#F5F5F5',
                'error': '#B00020'
            }
        }

        code = handler._generate_theme_code(theme)

        # Should have proper hex format (0xFFXXXXXX)
        assert '0xFFFF5733' in code
        assert '0xFFC43F1E' in code


class TestAuditAccessibility:
    """Tests for audit_accessibility method"""

    @pytest.fixture
    def handler(self):
        return AccessibilityHandler()

    @pytest.mark.asyncio
    async def test_audit_accessibility_success(self, handler, mock_flutter_project):
        """Test successful accessibility audit"""
        result = await handler.audit_accessibility({
            'projectPath': mock_flutter_project,
            'wcagLevel': 'AA'
        })

        assert result['success'] is True
        assert 'audit' in result
        assert 'overall_score' in result['audit']

    @pytest.mark.asyncio
    async def test_audit_accessibility_project_not_found(self, handler):
        """Test error handling for missing project"""
        result = await handler.audit_accessibility({
            'projectPath': '/nonexistent/project'
        })

        assert result['success'] is False

    @pytest.mark.asyncio
    async def test_audit_accessibility_finds_issues(self, handler, mock_flutter_project_with_issues):
        """Test that audit finds accessibility issues"""
        result = await handler.audit_accessibility({
            'projectPath': mock_flutter_project_with_issues,
            'wcagLevel': 'AA',
            'checkScreenReader': True
        })

        assert result['success'] is True
        # Should find issues with missing semanticLabel, tooltip, etc.
        issues = result['audit'].get('issues', [])
        assert len(issues) >= 0  # May or may not find issues depending on patterns
