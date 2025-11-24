"""
Visual Editor System for fmemvid
9 tools for visual editing, preview, and code transformation
"""

import json
import os
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import logging
import asyncio

import cv2
import numpy as np
from PIL import Image
from collections import Counter

from ..memvid_integration import register_flutter_tool
from .ai_bridge import ai_bridge

logger = logging.getLogger(__name__)


@dataclass
class PreviewConfig:
    """Preview configuration"""
    device_type: str = "mobile"
    platform: str = "android"
    width: int = 390
    height: int = 844
    enable_hot_reload: bool = True


class VisualEditorHandler:
    """
    Visual Editor System Handler
    Manages visual editing, code transformation, and preview
    """

    def __init__(self):
        self.initialized = False
        self.project_path: Optional[str] = None
        self.preview_config: PreviewConfig = PreviewConfig()
        self.transformed_files: Dict[str, str] = {}
        self.web_server_port: int = 3001
        self.cache_path = Path("/Users/kckc/Desktop/fmemvid/visual_cache")
        self.cache_path.mkdir(parents=True, exist_ok=True)

    # Tool 1: initialize_visual_editor
    async def initialize_visual_editor(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize the Flutter visual editor system with enhanced tracking"""
        project_path = args.get('projectPath')
        enable_hot_reload = args.get('enableHotReload', True)
        auto_inject_tracking = args.get('autoInjectTracking', True)

        self.project_path = project_path
        self.preview_config.enable_hot_reload = enable_hot_reload
        self.initialized = True

        # Scan for Dart files
        dart_files = []
        if project_path and Path(project_path).exists():
            lib_path = Path(project_path) / "lib"
            if lib_path.exists():
                dart_files = list(lib_path.rglob("*.dart"))

        return {
            'success': True,
            'project_path': project_path,
            'hot_reload_enabled': enable_hot_reload,
            'auto_inject_tracking': auto_inject_tracking,
            'dart_files_found': len(dart_files),
            'initialized': True
        }

    # Tool 2: transform_flutter_code
    async def transform_flutter_code(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Transform Flutter code to inject widget tracking IDs"""
        file_path = args.get('filePath')
        auto_inject_keys = args.get('autoInjectKeys', True)
        preserve_existing = args.get('preserveExisting', True)
        generate_key_file = args.get('generateKeyFile', True)

        if not file_path or not Path(file_path).exists():
            return {'success': False, 'error': 'File not found'}

        try:
            with open(file_path, 'r') as f:
                original_code = f.read()

            # Transform code
            transformed_code, injected_keys = self._inject_widget_keys(
                original_code, auto_inject_keys, preserve_existing
            )

            self.transformed_files[file_path] = transformed_code

            # Generate key file if requested
            key_file_path = None
            if generate_key_file and injected_keys:
                key_file_path = str(Path(file_path).with_suffix('.keys.json'))
                with open(key_file_path, 'w') as f:
                    json.dump({
                        'source_file': file_path,
                        'keys': injected_keys,
                        'generated_at': datetime.utcnow().isoformat()
                    }, f, indent=2)

            return {
                'success': True,
                'file_path': file_path,
                'keys_injected': len(injected_keys),
                'key_file': key_file_path,
                'transformed': True
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def _inject_widget_keys(self, code: str, auto_inject: bool, preserve_existing: bool) -> tuple:
        """Inject widget keys into Flutter code"""
        injected_keys = []

        if not auto_inject:
            return code, injected_keys

        # Pattern to find widgets without keys
        widget_patterns = [
            (r'(Container\()(?!.*key:)', 'Container'),
            (r'(Column\()(?!.*key:)', 'Column'),
            (r'(Row\()(?!.*key:)', 'Row'),
            (r'(Text\()(?!.*key:)', 'Text'),
            (r'(Scaffold\()(?!.*key:)', 'Scaffold'),
            (r'(Card\()(?!.*key:)', 'Card'),
        ]

        import uuid
        for pattern, widget_type in widget_patterns:
            matches = list(re.finditer(pattern, code))
            for match in reversed(matches):  # Reverse to maintain positions
                key_id = f"key_{widget_type.lower()}_{uuid.uuid4().hex[:6]}"
                key_code = f"key: const Key('{key_id}'), "
                insert_pos = match.end()
                code = code[:insert_pos] + key_code + code[insert_pos:]
                injected_keys.append({
                    'key_id': key_id,
                    'widget_type': widget_type,
                    'position': insert_pos
                })

        return code, injected_keys

    # Tool 3: start_visual_editor
    async def start_visual_editor(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Start the visual editor web interface"""
        port = args.get('port', 3001)
        open_browser = args.get('openBrowser', True)

        self.web_server_port = port

        # Generate visual editor HTML
        editor_html = self._generate_editor_html()
        editor_path = self.cache_path / "visual_editor.html"
        with open(editor_path, 'w') as f:
            f.write(editor_html)

        return {
            'success': True,
            'port': port,
            'url': f'http://localhost:{port}',
            'editor_file': str(editor_path),
            'open_browser': open_browser
        }

    def _generate_editor_html(self) -> str:
        """Generate visual editor HTML"""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>fmemvid Visual Editor</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; display: flex; height: 100vh; }
        .sidebar { width: 300px; background: #1e1e1e; color: white; padding: 20px; overflow-y: auto; }
        .main { flex: 1; display: flex; flex-direction: column; }
        .toolbar { background: #2d2d2d; padding: 10px; display: flex; gap: 10px; }
        .toolbar button { padding: 8px 16px; border: none; border-radius: 4px; cursor: pointer; background: #0078d4; color: white; }
        .preview { flex: 1; display: flex; justify-content: center; align-items: center; background: #f5f5f5; }
        .device-frame { width: 390px; height: 844px; background: white; border-radius: 40px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); padding: 20px; }
        .widget-tree { margin-top: 20px; }
        .widget-item { padding: 8px; margin: 4px 0; background: #333; border-radius: 4px; cursor: pointer; }
        .widget-item:hover { background: #444; }
        .properties { margin-top: 20px; }
        .property-row { display: flex; margin: 8px 0; }
        .property-row label { width: 100px; }
        .property-row input { flex: 1; padding: 4px; }
        h3 { margin: 16px 0 8px; color: #888; font-size: 12px; text-transform: uppercase; }
    </style>
</head>
<body>
    <div class="sidebar">
        <h2>fmemvid Visual Editor</h2>
        <h3>Widget Tree</h3>
        <div class="widget-tree" id="widgetTree">
            <div class="widget-item">Scaffold</div>
            <div class="widget-item" style="margin-left: 20px;">AppBar</div>
            <div class="widget-item" style="margin-left: 20px;">Column</div>
        </div>
        <h3>Properties</h3>
        <div class="properties">
            <div class="property-row">
                <label>Width</label>
                <input type="text" value="100%">
            </div>
            <div class="property-row">
                <label>Height</label>
                <input type="text" value="auto">
            </div>
            <div class="property-row">
                <label>Padding</label>
                <input type="text" value="16">
            </div>
        </div>
    </div>
    <div class="main">
        <div class="toolbar">
            <button onclick="saveChanges()">Save Changes</button>
            <button onclick="hotReload()">Hot Reload</button>
            <button onclick="exportCode()">Export Code</button>
        </div>
        <div class="preview">
            <div class="device-frame">
                <div id="previewContent">
                    <p style="text-align: center; padding-top: 100px; color: #666;">
                        Flutter Preview<br>
                        <small>Connect your app to see live preview</small>
                    </p>
                </div>
            </div>
        </div>
    </div>
    <script>
        const ws = new WebSocket('ws://localhost:8000/ws');
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'widget_tree') {
                updateWidgetTree(data.tree);
            }
        };
        function saveChanges() { alert('Changes saved!'); }
        function hotReload() { ws.send(JSON.stringify({type: 'hot_reload'})); }
        function exportCode() { alert('Code exported!'); }
        function updateWidgetTree(tree) { console.log('Widget tree updated:', tree); }
    </script>
</body>
</html>'''

    # Tool 4: setup_preview_frame
    async def setup_preview_frame(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Setup preview frame for real-time Flutter app preview"""
        device_type = args.get('deviceType', 'mobile')
        platform = args.get('platform', 'android')
        dimensions = args.get('dimensions', {})
        enable_hot_reload = args.get('enableHotReload', True)

        # Device presets
        presets = {
            'mobile': {'width': 390, 'height': 844},
            'tablet': {'width': 820, 'height': 1180},
            'desktop': {'width': 1280, 'height': 800}
        }

        dims = presets.get(device_type, presets['mobile'])
        if dimensions:
            dims.update(dimensions)

        self.preview_config = PreviewConfig(
            device_type=device_type,
            platform=platform,
            width=dims['width'],
            height=dims['height'],
            enable_hot_reload=enable_hot_reload
        )

        return {
            'success': True,
            'device_type': device_type,
            'platform': platform,
            'dimensions': dims,
            'hot_reload_enabled': enable_hot_reload
        }

    # Tool 5: save_visual_changes
    async def save_visual_changes(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Save changes from visual editor back to Flutter code"""
        screen_id = args.get('screenId')
        create_backup = args.get('createBackup', True)
        validate_code = args.get('validateCode', True)

        saved_files = []

        for file_path, transformed_code in self.transformed_files.items():
            try:
                # Create backup
                if create_backup:
                    backup_path = f"{file_path}.backup"
                    if Path(file_path).exists():
                        with open(file_path, 'r') as f:
                            original = f.read()
                        with open(backup_path, 'w') as f:
                            f.write(original)

                # Validate if requested
                if validate_code:
                    # Basic validation - check for balanced braces
                    if transformed_code.count('{') != transformed_code.count('}'):
                        continue
                    if transformed_code.count('(') != transformed_code.count(')'):
                        continue

                # Write transformed code
                with open(file_path, 'w') as f:
                    f.write(transformed_code)

                saved_files.append(file_path)
            except Exception as e:
                logger.error(f"Failed to save {file_path}: {e}")

        return {
            'success': True,
            'saved_files': saved_files,
            'backup_created': create_backup,
            'validated': validate_code
        }

    # Tool 6: export_visual_project
    async def export_visual_project(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Export visual editor project in various formats"""
        format_type = args.get('format', 'dart')
        target_path = args.get('targetPath', str(self.cache_path / 'export'))
        include_assets = args.get('includeAssets', True)
        optimize_code = args.get('optimizeCode', True)

        export_path = Path(target_path)
        export_path.mkdir(parents=True, exist_ok=True)

        exported_files = []

        if format_type == 'dart':
            # Export transformed Dart files
            for file_path, code in self.transformed_files.items():
                output_file = export_path / Path(file_path).name
                with open(output_file, 'w') as f:
                    f.write(code)
                exported_files.append(str(output_file))

        elif format_type == 'json':
            # Export as JSON structure
            export_data = {
                'project_path': self.project_path,
                'files': self.transformed_files,
                'preview_config': {
                    'device_type': self.preview_config.device_type,
                    'platform': self.preview_config.platform,
                    'dimensions': {
                        'width': self.preview_config.width,
                        'height': self.preview_config.height
                    }
                },
                'exported_at': datetime.utcnow().isoformat()
            }
            output_file = export_path / 'project.json'
            with open(output_file, 'w') as f:
                json.dump(export_data, f, indent=2)
            exported_files.append(str(output_file))

        return {
            'success': True,
            'format': format_type,
            'export_path': str(export_path),
            'exported_files': exported_files,
            'include_assets': include_assets
        }

    # Tool 7: get_visual_editor_status
    async def get_visual_editor_status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get status and statistics of the visual editor system"""
        return {
            'success': True,
            'initialized': self.initialized,
            'project_path': self.project_path,
            'preview_config': {
                'device_type': self.preview_config.device_type,
                'platform': self.preview_config.platform,
                'dimensions': {
                    'width': self.preview_config.width,
                    'height': self.preview_config.height
                },
                'hot_reload_enabled': self.preview_config.enable_hot_reload
            },
            'transformed_files': len(self.transformed_files),
            'web_server_port': self.web_server_port
        }

    # Tool 8: analyze_screenshot
    async def analyze_screenshot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a screenshot to extract layout, colors, and UI patterns using CV and AI vision"""
        screenshot_path = args.get('screenshotPath')
        output_format = args.get('outputFormat', 'json')
        use_ai_vision = args.get('useAiVision', True)

        if not screenshot_path or not Path(screenshot_path).exists():
            return {'success': False, 'error': 'Screenshot not found'}

        try:
            # Load image with PIL and OpenCV
            pil_image = Image.open(screenshot_path).convert('RGB')
            cv_image = cv2.imread(screenshot_path)
            if cv_image is None:
                return {'success': False, 'error': 'Failed to load image with OpenCV'}

            # Extract colors using k-means clustering
            colors = self._extract_colors(pil_image)

            # Detect layout using OpenCV edge/contour detection
            layout = self._detect_layout(cv_image)

            # Get image dimensions
            height, width = cv_image.shape[:2]

            # Use AI vision for pattern recognition if enabled
            patterns = []
            ai_analysis = None
            if use_ai_vision:
                vision_prompt = """Analyze this mobile app UI screenshot and identify:
1. UI patterns present (e.g., app_bar, bottom_nav, list_view, card, form, button, fab, drawer, tabs)
2. The overall layout structure (column, row, grid, stack)
3. Widget types visible
4. Estimated number of interactive elements

Respond in JSON format:
{
    "patterns": ["pattern1", "pattern2"],
    "layout_type": "column|row|grid|stack",
    "widgets": ["widget1", "widget2"],
    "interactive_elements": 5,
    "description": "brief description"
}"""
                ai_result = await ai_bridge.analyze_image(screenshot_path, vision_prompt, return_json=True)
                if ai_result.get('success'):
                    ai_analysis = ai_result.get('result')
                    if isinstance(ai_analysis, dict):
                        patterns = ai_analysis.get('patterns', [])
                        if ai_analysis.get('layout_type'):
                            layout['type'] = ai_analysis['layout_type']

            # Estimate complexity based on contour count and color variety
            complexity = self._estimate_complexity(layout, len(colors))

            analysis = {
                'layout': layout,
                'colors': colors,
                'patterns': patterns,
                'dimensions': {'width': width, 'height': height},
                'estimated_complexity': complexity,
                'ai_analysis': ai_analysis
            }

            return {
                'success': True,
                'screenshot_path': screenshot_path,
                'analysis': analysis,
                'format': output_format
            }

        except Exception as e:
            logger.error(f"Screenshot analysis error: {e}")
            return {'success': False, 'error': str(e)}

    def _extract_colors(self, pil_image: Image.Image, n_colors: int = 6) -> Dict[str, str]:
        """Extract dominant colors from image using k-means clustering"""
        # Resize for faster processing
        img = pil_image.copy()
        img.thumbnail((150, 150))

        # Get pixels as numpy array
        pixels = np.array(img).reshape(-1, 3)

        # Simple k-means implementation
        from sklearn.cluster import KMeans
        try:
            kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
            kmeans.fit(pixels)
            centers = kmeans.cluster_centers_.astype(int)
            labels = kmeans.labels_

            # Count occurrences to find dominant colors
            label_counts = Counter(labels)
            # Sort by count only, then pair with centers
            sorted_labels = sorted(label_counts.items(), key=lambda x: x[1], reverse=True)
            sorted_colors = [(count, centers[label]) for label, count in sorted_labels]

            # Convert to hex and classify
            hex_colors = ['#{:02x}{:02x}{:02x}'.format(c[0], c[1], c[2]).upper() for _, c in sorted_colors]

            # Classify colors by role
            colors = {
                'dominant': hex_colors[0] if len(hex_colors) > 0 else '#FFFFFF',
                'secondary': hex_colors[1] if len(hex_colors) > 1 else '#000000',
                'accent': hex_colors[2] if len(hex_colors) > 2 else '#0078D4',
                'all_colors': hex_colors
            }

            # Determine primary/background/text based on luminance
            for hex_color in hex_colors:
                r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
                luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255

                if luminance > 0.9 and 'background' not in colors:
                    colors['background'] = hex_color
                elif luminance < 0.2 and 'text' not in colors:
                    colors['text'] = hex_color
                elif 0.3 < luminance < 0.7 and 'primary' not in colors:
                    colors['primary'] = hex_color

            # Defaults if not detected
            colors.setdefault('background', '#FFFFFF')
            colors.setdefault('text', '#333333')
            colors.setdefault('primary', colors['dominant'])

            return colors

        except ImportError:
            # Fallback without sklearn - use simple color counting
            color_counts = Counter(tuple(p) for p in pixels)
            top_colors = color_counts.most_common(n_colors)
            hex_colors = ['#{:02x}{:02x}{:02x}'.format(c[0], c[1], c[2]).upper() for c, _ in top_colors]

            return {
                'dominant': hex_colors[0] if hex_colors else '#FFFFFF',
                'secondary': hex_colors[1] if len(hex_colors) > 1 else '#000000',
                'primary': hex_colors[0] if hex_colors else '#0078D4',
                'background': '#FFFFFF',
                'text': '#333333',
                'all_colors': hex_colors
            }

    def _detect_layout(self, cv_image: np.ndarray) -> Dict[str, Any]:
        """Detect layout structure using OpenCV edge and contour detection"""
        # Convert to grayscale
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

        # Edge detection
        edges = cv2.Canny(gray, 50, 150)

        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Filter significant contours (ignore tiny ones)
        height, width = cv_image.shape[:2]
        min_area = (width * height) * 0.001  # At least 0.1% of image
        significant_contours = [c for c in contours if cv2.contourArea(c) > min_area]

        # Analyze contour positions to determine layout
        if len(significant_contours) == 0:
            return {'type': 'unknown', 'alignment': 'center', 'estimated_widgets': 0, 'regions': []}

        # Get bounding boxes
        bboxes = [cv2.boundingRect(c) for c in significant_contours]

        # Analyze arrangement
        centers_x = [(x + w/2) for x, y, w, h in bboxes]
        centers_y = [(y + h/2) for x, y, w, h in bboxes]

        # Determine if primarily horizontal or vertical arrangement
        x_variance = np.var(centers_x) if centers_x else 0
        y_variance = np.var(centers_y) if centers_y else 0

        if y_variance > x_variance * 2:
            layout_type = 'column'
        elif x_variance > y_variance * 2:
            layout_type = 'row'
        else:
            layout_type = 'stack' if len(significant_contours) < 5 else 'grid'

        # Determine alignment
        center_x = width / 2
        avg_x = np.mean(centers_x) if centers_x else center_x
        if abs(avg_x - center_x) < width * 0.1:
            alignment = 'center'
        elif avg_x < center_x:
            alignment = 'start'
        else:
            alignment = 'end'

        # Identify regions (top, middle, bottom for app structure)
        regions = []
        for x, y, w, h in sorted(bboxes, key=lambda b: b[1]):  # Sort by y position
            region_type = 'top' if y < height * 0.15 else ('bottom' if y > height * 0.85 else 'body')
            regions.append({
                'type': region_type,
                'bounds': {'x': x, 'y': y, 'width': w, 'height': h}
            })

        return {
            'type': layout_type,
            'alignment': alignment,
            'estimated_widgets': len(significant_contours),
            'contour_count': len(contours),
            'regions': regions[:10]  # Limit to top 10 regions
        }

    def _estimate_complexity(self, layout: Dict[str, Any], color_count: int) -> str:
        """Estimate UI complexity based on layout and colors"""
        widget_count = layout.get('estimated_widgets', 0)
        contour_count = layout.get('contour_count', 0)

        score = 0
        score += min(widget_count * 2, 20)
        score += min(contour_count // 10, 20)
        score += min(color_count * 3, 15)

        if score < 15:
            return 'simple'
        elif score < 35:
            return 'medium'
        else:
            return 'complex'

    # Tool 9: generate_flutter_from_screenshot
    async def generate_flutter_from_screenshot(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Flutter widget code from a screenshot using AI vision analysis"""
        screenshot_path = args.get('screenshotPath')
        widget_name = args.get('widgetName', 'GeneratedWidget')
        stateful = args.get('stateful', False)
        output_path = args.get('outputPath')
        include_comments = args.get('includeComments', True)

        if not screenshot_path or not Path(screenshot_path).exists():
            return {'success': False, 'error': 'Screenshot not found'}

        try:
            # First, analyze the screenshot for colors and layout
            analysis_result = await self.analyze_screenshot({
                'screenshotPath': screenshot_path,
                'useAiVision': True
            })

            if not analysis_result.get('success'):
                return {'success': False, 'error': 'Failed to analyze screenshot'}

            analysis = analysis_result.get('analysis', {})
            colors = analysis.get('colors', {})
            layout = analysis.get('layout', {})

            # Use AI vision to generate detailed Flutter code
            vision_prompt = f"""Analyze this mobile app UI screenshot and generate Flutter/Dart code to recreate it.

Requirements:
- Widget class name: {widget_name}
- Widget type: {'StatefulWidget' if stateful else 'StatelessWidget'}
- Use Material 3 design
- Include proper theming with these extracted colors:
  - Primary: {colors.get('primary', '#6200EE')}
  - Background: {colors.get('background', '#FFFFFF')}
  - Text: {colors.get('text', '#333333')}

Generate COMPLETE, COMPILABLE Flutter code that recreates this UI as closely as possible.
Include:
1. All visible widgets (AppBar, buttons, text, images, cards, lists, etc.)
2. Proper layout structure (Column, Row, Stack as needed)
3. Accurate spacing and padding
4. Color values matching the screenshot
5. Text content visible in the screenshot

Output ONLY the Dart code, no explanations."""

            ai_result = await ai_bridge.analyze_image(screenshot_path, vision_prompt)

            if ai_result.get('success'):
                generated_code = ai_result.get('result', '')

                # Clean up the code (remove markdown if present)
                if '```dart' in generated_code:
                    generated_code = generated_code.split('```dart')[1].split('```')[0]
                elif '```' in generated_code:
                    generated_code = generated_code.split('```')[1].split('```')[0]

                code = generated_code.strip()

                # Ensure imports are present
                if "import 'package:flutter/material.dart';" not in code:
                    code = "import 'package:flutter/material.dart';\n\n" + code

                # Add generation comment if requested
                if include_comments:
                    header = f"""// Generated from screenshot: {screenshot_path}
// Generated at: {datetime.utcnow().isoformat()}
// Colors extracted: primary={colors.get('primary')}, bg={colors.get('background')}

"""
                    code = header + code
            else:
                # Fallback to template-based generation using analysis
                code = self._generate_fallback_code(
                    widget_name, stateful, colors, layout, analysis, include_comments, screenshot_path
                )

            # Save if output path provided
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'w') as f:
                    f.write(code)

            return {
                'success': True,
                'code': code,
                'widget_name': widget_name,
                'stateful': stateful,
                'output_path': output_path,
                'analysis_used': analysis
            }

        except Exception as e:
            logger.error(f"Flutter generation error: {e}")
            return {'success': False, 'error': str(e)}

    def _generate_fallback_code(self, widget_name: str, stateful: bool, colors: Dict,
                                 layout: Dict, analysis: Dict, include_comments: bool,
                                 screenshot_path: str) -> str:
        """Generate Flutter code using template when AI is unavailable"""
        primary_color = colors.get('primary', '#6200EE').replace('#', '')
        bg_color = colors.get('background', '#FFFFFF').replace('#', '')
        text_color = colors.get('text', '#333333').replace('#', '')

        layout_type = layout.get('type', 'column')
        patterns = analysis.get('patterns', [])

        widget_type = 'StatefulWidget' if stateful else 'StatelessWidget'

        header = ""
        if include_comments:
            header = f"""// Generated from screenshot: {screenshot_path}
// Generated at: {datetime.utcnow().isoformat()}
// Layout: {layout_type}, Patterns: {patterns}

"""

        code = f"""{header}import 'package:flutter/material.dart';

class {widget_name} extends {widget_type} {{
  const {widget_name}({{super.key}});

"""
        if stateful:
            code += f"""  @override
  State<{widget_name}> createState() => _{widget_name}State();
}}

class _{widget_name}State extends State<{widget_name}> {{
  @override
  Widget build(BuildContext context) {{
"""
        else:
            code += """  @override
  Widget build(BuildContext context) {
"""

        # Build scaffold based on detected patterns
        has_appbar = 'app_bar' in patterns or 'appbar' in [p.lower() for p in patterns]
        has_fab = 'fab' in patterns or 'floating_action_button' in patterns
        has_bottom_nav = 'bottom_nav' in patterns or 'bottom_navigation' in patterns

        code += f"""    return Scaffold(
      backgroundColor: const Color(0xFF{bg_color}),
"""
        if has_appbar:
            code += f"""      appBar: AppBar(
        title: const Text('Generated Screen'),
        backgroundColor: const Color(0xFF{primary_color}),
        foregroundColor: Colors.white,
      ),
"""

        # Body based on layout type
        if layout_type == 'column':
            code += f"""      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Content based on {len(layout.get('regions', []))} detected regions
            Padding(
              padding: const EdgeInsets.all(16.0),
              child: Text(
                'Generated Content',
                style: TextStyle(color: Color(0xFF{text_color})),
              ),
            ),
          ],
        ),
      ),
"""
        elif layout_type == 'grid':
            code += """      body: GridView.count(
        crossAxisCount: 2,
        padding: const EdgeInsets.all(16.0),
        children: const [
          // Grid items would go here
          Card(child: Center(child: Text('Item 1'))),
          Card(child: Center(child: Text('Item 2'))),
        ],
      ),
"""
        else:
            code += f"""      body: Center(
        child: Text(
          'Generated Content',
          style: TextStyle(color: Color(0xFF{text_color})),
        ),
      ),
"""

        if has_fab:
            code += f"""      floatingActionButton: FloatingActionButton(
        onPressed: () {{}},
        backgroundColor: Color(0xFF{primary_color}),
        child: const Icon(Icons.add),
      ),
"""

        if has_bottom_nav:
            code += f"""      bottomNavigationBar: BottomNavigationBar(
        selectedItemColor: Color(0xFF{primary_color}),
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.home), label: 'Home'),
          BottomNavigationBarItem(icon: Icon(Icons.search), label: 'Search'),
          BottomNavigationBarItem(icon: Icon(Icons.person), label: 'Profile'),
        ],
      ),
"""

        code += """    );
  }
}
"""
        return code


# Global handler instance
handler = VisualEditorHandler()


# Register all 9 tools
register_flutter_tool(
    tool_id="initialize_visual_editor",
    handler=handler.initialize_visual_editor,
    category="Visual Editor",
    description="Initialize the Flutter visual editor system with enhanced tracking",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "enableHotReload": {"type": "boolean"},
            "autoInjectTracking": {"type": "boolean"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="transform_flutter_code",
    handler=handler.transform_flutter_code,
    category="Visual Editor",
    description="Transform Flutter code to inject widget tracking IDs",
    params_schema={
        "type": "object",
        "properties": {
            "filePath": {"type": "string"},
            "autoInjectKeys": {"type": "boolean"},
            "preserveExisting": {"type": "boolean"},
            "generateKeyFile": {"type": "boolean"}
        },
        "required": ["filePath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="start_visual_editor",
    handler=handler.start_visual_editor,
    category="Visual Editor",
    description="Start the visual editor web interface",
    params_schema={
        "type": "object",
        "properties": {
            "port": {"type": "number"},
            "openBrowser": {"type": "boolean"}
        }
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="setup_preview_frame",
    handler=handler.setup_preview_frame,
    category="Visual Editor",
    description="Setup preview frame for real-time Flutter app preview",
    params_schema={
        "type": "object",
        "properties": {
            "deviceType": {"type": "string", "enum": ["mobile", "tablet", "desktop", "custom"]},
            "platform": {"type": "string", "enum": ["android", "ios", "web", "windows", "macos", "linux"]},
            "dimensions": {"type": "object"},
            "enableHotReload": {"type": "boolean"}
        },
        "required": ["deviceType", "platform"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="save_visual_changes",
    handler=handler.save_visual_changes,
    category="Visual Editor",
    description="Save changes from visual editor back to Flutter code",
    params_schema={
        "type": "object",
        "properties": {
            "screenId": {"type": "string"},
            "createBackup": {"type": "boolean"},
            "validateCode": {"type": "boolean"}
        },
        "required": ["screenId"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="export_visual_project",
    handler=handler.export_visual_project,
    category="Visual Editor",
    description="Export visual editor project in various formats",
    params_schema={
        "type": "object",
        "properties": {
            "format": {"type": "string", "enum": ["dart", "json", "yaml"]},
            "targetPath": {"type": "string"},
            "includeAssets": {"type": "boolean"},
            "optimizeCode": {"type": "boolean"}
        },
        "required": ["format"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="get_visual_editor_status",
    handler=handler.get_visual_editor_status,
    category="Visual Editor",
    description="Get status and statistics of the visual editor system",
    params_schema={
        "type": "object",
        "properties": {}
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="analyze_screenshot",
    handler=handler.analyze_screenshot,
    category="Visual Editor",
    description="Analyze a screenshot to extract layout, colors, and UI patterns",
    params_schema={
        "type": "object",
        "properties": {
            "screenshotPath": {"type": "string"},
            "outputFormat": {"type": "string", "enum": ["json", "summary", "detailed"]}
        },
        "required": ["screenshotPath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="generate_flutter_from_screenshot",
    handler=handler.generate_flutter_from_screenshot,
    category="Visual Editor",
    description="Generate Flutter widget code from a screenshot",
    params_schema={
        "type": "object",
        "properties": {
            "screenshotPath": {"type": "string"},
            "widgetName": {"type": "string"},
            "stateful": {"type": "boolean"},
            "outputPath": {"type": "string"},
            "includeComments": {"type": "boolean"}
        },
        "required": ["screenshotPath"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)
