"""
Accessibility Handler for fmemvid
2 tools for accessibility auditing and theme extraction
"""

import re
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import logging
from collections import Counter

import numpy as np
from PIL import Image

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class AccessibilityHandler:
    """Handler for accessibility and design tools"""

    WCAG_CONTRAST_RATIOS = {
        'AA': {'normal': 4.5, 'large': 3.0},
        'AAA': {'normal': 7.0, 'large': 4.5}
    }

    def __init__(self):
        pass

    async def audit_accessibility(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Audit Flutter app for accessibility compliance"""
        project_path = args.get('projectPath')
        wcag_level = args.get('wcagLevel', 'AA')
        check_screen_reader = args.get('checkScreenReader', True)
        include_color_contrast = args.get('includeColorContrast', True)

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        audit = {
            'project_path': project_path,
            'wcag_level': wcag_level,
            'audited_at': datetime.utcnow().isoformat(),
            'issues': [],
            'passed': [],
            'scores': {}
        }

        lib_path = Path(project_path) / 'lib'
        dart_files = list(lib_path.rglob('*.dart')) if lib_path.exists() else []

        # Screen reader accessibility
        if check_screen_reader:
            sr_issues, sr_passed = self._audit_screen_reader(dart_files)
            audit['issues'].extend(sr_issues)
            audit['passed'].extend(sr_passed)
            audit['scores']['screen_reader'] = self._calculate_score(sr_issues, sr_passed)

        # Color contrast
        if include_color_contrast:
            cc_issues = self._audit_color_contrast(dart_files, wcag_level)
            audit['issues'].extend(cc_issues)
            audit['scores']['color_contrast'] = max(0, 100 - len(cc_issues) * 10)

        # Touch target size
        tt_issues = self._audit_touch_targets(dart_files)
        audit['issues'].extend(tt_issues)
        audit['scores']['touch_targets'] = max(0, 100 - len(tt_issues) * 15)

        # Overall score
        scores = audit['scores']
        if scores:
            audit['overall_score'] = sum(scores.values()) // len(scores)
        else:
            audit['overall_score'] = 70

        audit['compliance'] = 'Pass' if audit['overall_score'] >= 80 else 'Fail'

        return {
            'success': True,
            'audit': audit
        }

    def _audit_screen_reader(self, dart_files: List[Path]) -> tuple:
        """Audit for screen reader accessibility"""
        issues = []
        passed = []

        for file_path in dart_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()

                # Check for Semantics widgets
                has_semantics = 'Semantics(' in content
                has_exclude_semantics = 'excludeFromSemantics' in content

                # Images without semanticLabel
                if 'Image.' in content or 'Image(' in content:
                    if 'semanticLabel' not in content:
                        issues.append({
                            'type': 'screen_reader',
                            'severity': 'high',
                            'file': str(file_path),
                            'message': 'Image missing semanticLabel',
                            'suggestion': 'Add semanticLabel to Image widgets for screen readers'
                        })
                    else:
                        passed.append({
                            'type': 'screen_reader',
                            'file': str(file_path),
                            'message': 'Images have semanticLabel'
                        })

                # Icon buttons without tooltip
                if 'IconButton(' in content:
                    if 'tooltip:' not in content:
                        issues.append({
                            'type': 'screen_reader',
                            'severity': 'medium',
                            'file': str(file_path),
                            'message': 'IconButton missing tooltip',
                            'suggestion': 'Add tooltip to IconButton for accessibility'
                        })

                # Check for proper labeling
                if 'TextField(' in content or 'TextFormField(' in content:
                    if 'labelText' not in content and 'hintText' not in content:
                        issues.append({
                            'type': 'screen_reader',
                            'severity': 'high',
                            'file': str(file_path),
                            'message': 'TextField missing label or hint',
                            'suggestion': 'Add labelText or hintText to TextField'
                        })

            except Exception as e:
                logger.error(f"Error auditing {file_path}: {e}")

        return issues[:15], passed[:10]

    def _audit_color_contrast(self, dart_files: List[Path], wcag_level: str) -> List[Dict[str, Any]]:
        """Audit for color contrast issues"""
        issues = []

        # Common problematic color combinations (simplified check)
        problematic_patterns = [
            (r'Color\(0xFF[89AB][0-9A-F]{5}\)', 'Light gray text may have low contrast'),
            (r'Colors\.grey\[?[34]', 'Light gray color may have contrast issues'),
        ]

        for file_path in dart_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()

                for pattern, message in problematic_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        issues.append({
                            'type': 'color_contrast',
                            'severity': 'medium',
                            'file': str(file_path),
                            'wcag_level': wcag_level,
                            'message': message,
                            'suggestion': f'Verify color contrast meets WCAG {wcag_level} requirements'
                        })

            except Exception as e:
                logger.error(f"Error auditing {file_path}: {e}")

        return issues[:10]

    def _audit_touch_targets(self, dart_files: List[Path]) -> List[Dict[str, Any]]:
        """Audit for touch target size issues"""
        issues = []

        for file_path in dart_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()

                # Check for small touch targets
                small_size_pattern = r'(height|width):\s*(1\d|2\d|3[0-9])[,\)]'
                if re.search(small_size_pattern, content):
                    issues.append({
                        'type': 'touch_target',
                        'severity': 'medium',
                        'file': str(file_path),
                        'message': 'Potential small touch target detected',
                        'suggestion': 'Ensure touch targets are at least 44x44 pixels'
                    })

                # GestureDetector without minimum size
                if 'GestureDetector(' in content:
                    if 'SizedBox' not in content and 'Container' not in content:
                        issues.append({
                            'type': 'touch_target',
                            'severity': 'low',
                            'file': str(file_path),
                            'message': 'GestureDetector may have undefined touch area',
                            'suggestion': 'Wrap GestureDetector content with minimum size constraint'
                        })

            except Exception as e:
                logger.error(f"Error auditing {file_path}: {e}")

        return issues[:10]

    def _calculate_score(self, issues: List, passed: List) -> int:
        """Calculate accessibility score"""
        total = len(issues) + len(passed)
        if total == 0:
            return 70
        return int((len(passed) / total) * 100)

    async def extract_theme_from_screenshot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Extract color theme from a screenshot for Flutter theming using real image analysis"""
        screenshot_path = args.get('screenshotPath')
        generate_theme_file = args.get('generateThemeFile', True)
        n_colors = args.get('colorCount', 8)

        if not screenshot_path or not Path(screenshot_path).exists():
            return {'success': False, 'error': 'Screenshot not found'}

        try:
            # Load and analyze image
            pil_image = Image.open(screenshot_path).convert('RGB')

            # Extract colors using k-means clustering
            colors = self._extract_theme_colors(pil_image, n_colors)

            # Build extracted theme with proper Material Design color roles
            extracted_theme = {
                'colors': colors,
                'typography': {
                    'headline': {'fontSize': 24, 'fontWeight': 'bold'},
                    'body': {'fontSize': 16, 'fontWeight': 'normal'},
                    'caption': {'fontSize': 12, 'fontWeight': 'normal'}
                },
                'raw_palette': colors.get('all_colors', [])
            }

            theme_code = None
            if generate_theme_file:
                theme_code = self._generate_theme_code(extracted_theme)

            return {
                'success': True,
                'screenshot_path': screenshot_path,
                'extracted_theme': extracted_theme,
                'theme_code': theme_code
            }

        except Exception as e:
            logger.error(f"Theme extraction error: {e}")
            return {'success': False, 'error': str(e)}

    def _extract_theme_colors(self, pil_image: Image.Image, n_colors: int = 8) -> Dict[str, str]:
        """Extract theme colors from image using k-means clustering"""
        # Resize for faster processing
        img = pil_image.copy()
        img.thumbnail((200, 200))

        # Get pixels as numpy array
        pixels = np.array(img).reshape(-1, 3)

        try:
            from sklearn.cluster import KMeans
            kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
            kmeans.fit(pixels)
            centers = kmeans.cluster_centers_.astype(int)
            labels = kmeans.labels_

            # Count occurrences to find dominant colors
            label_counts = Counter(labels)
            # Sort by count only, then pair with centers
            sorted_labels = sorted(label_counts.items(), key=lambda x: x[1], reverse=True)
            sorted_colors = [(count, centers[label]) for label, count in sorted_labels]

        except ImportError:
            # Fallback without sklearn
            color_counts = Counter(tuple(p) for p in pixels)
            top_colors = color_counts.most_common(n_colors)
            sorted_colors = [(count, np.array(color)) for color, count in top_colors]

        # Convert to hex
        hex_colors = ['#{:02X}{:02X}{:02X}'.format(c[0], c[1], c[2]) for _, c in sorted_colors]

        # Classify colors by luminance and saturation
        colors_with_info = []
        for hex_color in hex_colors:
            r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
            luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            # Calculate saturation (simplified)
            max_c, min_c = max(r, g, b), min(r, g, b)
            saturation = (max_c - min_c) / 255 if max_c > 0 else 0
            colors_with_info.append({
                'hex': hex_color,
                'luminance': luminance,
                'saturation': saturation,
                'rgb': (r, g, b)
            })

        # Identify color roles
        result = {'all_colors': hex_colors}

        # Background: highest luminance, low saturation
        backgrounds = sorted([c for c in colors_with_info if c['luminance'] > 0.8], key=lambda x: -x['luminance'])
        result['background'] = backgrounds[0]['hex'] if backgrounds else '#FFFFFF'

        # Surface: slightly darker than background
        surfaces = sorted([c for c in colors_with_info if 0.85 < c['luminance'] < 0.98], key=lambda x: -x['luminance'])
        result['surface'] = surfaces[0]['hex'] if surfaces else '#F5F5F5'

        # Primary: most saturated color with medium-high luminance
        primaries = sorted([c for c in colors_with_info if c['saturation'] > 0.3 and 0.2 < c['luminance'] < 0.8],
                          key=lambda x: -x['saturation'])
        result['primary'] = primaries[0]['hex'] if primaries else '#6200EE'

        # Primary variant: darker version of primary
        if primaries:
            p = primaries[0]['rgb']
            result['primaryVariant'] = '#{:02X}{:02X}{:02X}'.format(
                max(0, int(p[0] * 0.7)),
                max(0, int(p[1] * 0.7)),
                max(0, int(p[2] * 0.7))
            )
        else:
            result['primaryVariant'] = '#3700B3'

        # Secondary: second most saturated color
        secondaries = [c for c in colors_with_info if c['saturation'] > 0.2 and c['hex'] != result.get('primary')]
        secondaries = sorted(secondaries, key=lambda x: -x['saturation'])
        result['secondary'] = secondaries[0]['hex'] if secondaries else '#03DAC6'

        # Secondary variant
        if secondaries:
            s = secondaries[0]['rgb']
            result['secondaryVariant'] = '#{:02X}{:02X}{:02X}'.format(
                max(0, int(s[0] * 0.8)),
                max(0, int(s[1] * 0.8)),
                max(0, int(s[2] * 0.8))
            )
        else:
            result['secondaryVariant'] = '#018786'

        # Text/On colors based on contrast
        dark_colors = sorted([c for c in colors_with_info if c['luminance'] < 0.3], key=lambda x: x['luminance'])
        result['onBackground'] = dark_colors[0]['hex'] if dark_colors else '#333333'
        result['onSurface'] = result['onBackground']

        # On primary/secondary: white or black based on primary luminance
        primary_lum = next((c['luminance'] for c in colors_with_info if c['hex'] == result['primary']), 0.5)
        result['onPrimary'] = '#FFFFFF' if primary_lum < 0.5 else '#000000'
        result['onSecondary'] = '#FFFFFF' if primary_lum < 0.5 else '#000000'

        # Error color (standard red if not found)
        reds = [c for c in colors_with_info if c['rgb'][0] > 180 and c['rgb'][1] < 100 and c['rgb'][2] < 100]
        result['error'] = reds[0]['hex'] if reds else '#B00020'
        result['onError'] = '#FFFFFF'

        return result

    def _generate_theme_code(self, theme: Dict[str, Any]) -> str:
        """Generate Flutter theme code"""
        colors = theme['colors']
        return f'''import 'package:flutter/material.dart';

class AppTheme {{
  static const Color primary = Color(0xFF{colors['primary'][1:]});
  static const Color primaryVariant = Color(0xFF{colors['primaryVariant'][1:]});
  static const Color secondary = Color(0xFF{colors['secondary'][1:]});
  static const Color background = Color(0xFF{colors['background'][1:]});
  static const Color surface = Color(0xFF{colors['surface'][1:]});
  static const Color error = Color(0xFF{colors['error'][1:]});

  static ThemeData get lightTheme {{
    return ThemeData(
      useMaterial3: true,
      colorScheme: const ColorScheme.light(
        primary: primary,
        secondary: secondary,
        surface: surface,
        error: error,
      ),
    );
  }}

  static ThemeData get darkTheme {{
    return ThemeData(
      useMaterial3: true,
      colorScheme: const ColorScheme.dark(
        primary: primary,
        secondary: secondary,
        surface: Color(0xFF1E1E1E),
        error: error,
      ),
    );
  }}
}}
'''


# Global handler instance
handler = AccessibilityHandler()

# Register tools
register_flutter_tool(
    tool_id="audit_accessibility",
    handler=handler.audit_accessibility,
    category="Accessibility",
    description="Audit Flutter app for accessibility compliance",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "wcagLevel": {"type": "string", "enum": ["A", "AA", "AAA"]},
            "checkScreenReader": {"type": "boolean"},
            "includeColorContrast": {"type": "boolean"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="extract_theme_from_screenshot",
    handler=handler.extract_theme_from_screenshot,
    category="Accessibility",
    description="Extract color theme from a screenshot for Flutter theming",
    params_schema={
        "type": "object",
        "properties": {
            "screenshotPath": {"type": "string"},
            "generateThemeFile": {"type": "boolean"}
        },
        "required": ["screenshotPath"]
    },
    memvid_collections=["flutter-patterns"]
)
