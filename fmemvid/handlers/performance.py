"""
Performance Handler for fmemvid
2 tools for performance analysis and asset optimization with real image processing
"""

import os
import json
import shutil
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
import logging

from PIL import Image
import numpy as np

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class PerformanceHandler:
    """Handler for performance analysis and optimization tools"""

    def __init__(self):
        pass

    async def analyze_performance(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze Flutter app performance and provide optimization suggestions"""
        project_path = args.get('projectPath')
        check_render_performance = args.get('checkRenderPerformance', True)
        check_memory_leaks = args.get('checkMemoryLeaks', True)
        analyze_build_size = args.get('analyzeBuildSize', True)

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        analysis = {
            'project_path': project_path,
            'analyzed_at': datetime.utcnow().isoformat(),
            'issues': [],
            'suggestions': [],
            'scores': {}
        }

        lib_path = Path(project_path) / 'lib'
        dart_files = list(lib_path.rglob('*.dart')) if lib_path.exists() else []

        # Render performance analysis
        if check_render_performance:
            render_issues = self._analyze_render_performance(dart_files)
            analysis['issues'].extend(render_issues)
            analysis['scores']['render'] = max(0, 100 - len(render_issues) * 10)

        # Memory leak analysis
        if check_memory_leaks:
            memory_issues = self._analyze_memory_leaks(dart_files)
            analysis['issues'].extend(memory_issues)
            analysis['scores']['memory'] = max(0, 100 - len(memory_issues) * 15)

        # Build size analysis
        if analyze_build_size:
            size_analysis = self._analyze_build_size(project_path)
            analysis['build_size'] = size_analysis
            analysis['scores']['size'] = size_analysis.get('score', 70)

        # Generate suggestions
        analysis['suggestions'] = self._generate_suggestions(analysis['issues'])

        # Overall score
        scores = analysis['scores']
        if scores:
            analysis['overall_score'] = sum(scores.values()) // len(scores)
        else:
            analysis['overall_score'] = 70

        return {
            'success': True,
            'analysis': analysis
        }

    def _analyze_render_performance(self, dart_files: List[Path]) -> List[Dict[str, Any]]:
        """Analyze render performance issues"""
        issues = []

        for file_path in dart_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    lines = content.split('\n')

                # Check for common render issues
                for i, line in enumerate(lines, 1):
                    # Inline styles in build method
                    if 'TextStyle(' in line and 'build(' in content[:content.find(line)]:
                        if 'const ' not in line:
                            issues.append({
                                'type': 'render',
                                'severity': 'medium',
                                'file': str(file_path),
                                'line': i,
                                'message': 'Non-const TextStyle in build method causes rebuilds',
                                'suggestion': 'Extract TextStyle to a const or use theme'
                            })

                    # setState with async operations
                    if 'setState(' in line and 'await' in content[content.find(line):content.find(line)+200]:
                        issues.append({
                            'type': 'render',
                            'severity': 'high',
                            'file': str(file_path),
                            'line': i,
                            'message': 'Async operation inside setState may cause issues',
                            'suggestion': 'Move async logic outside setState'
                        })

                    # Large lists without ListView.builder
                    if 'ListView(' in line and 'children:' in content[content.find(line):content.find(line)+100]:
                        issues.append({
                            'type': 'render',
                            'severity': 'medium',
                            'file': str(file_path),
                            'line': i,
                            'message': 'Using ListView with children instead of ListView.builder',
                            'suggestion': 'Use ListView.builder for large or dynamic lists'
                        })

            except Exception as e:
                logger.error(f"Error analyzing {file_path}: {e}")

        return issues[:20]  # Limit issues

    def _analyze_memory_leaks(self, dart_files: List[Path]) -> List[Dict[str, Any]]:
        """Analyze potential memory leaks"""
        issues = []

        for file_path in dart_files:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                    lines = content.split('\n')

                # Check for memory leak patterns
                has_stream_subscription = 'StreamSubscription' in content
                has_cancel_in_dispose = 'cancel()' in content and 'dispose()' in content

                if has_stream_subscription and not has_cancel_in_dispose:
                    issues.append({
                        'type': 'memory',
                        'severity': 'high',
                        'file': str(file_path),
                        'message': 'StreamSubscription may not be cancelled in dispose',
                        'suggestion': 'Cancel all StreamSubscriptions in dispose()'
                    })

                # AnimationController without dispose
                if 'AnimationController' in content:
                    if 'dispose()' not in content or '.dispose()' not in content:
                        issues.append({
                            'type': 'memory',
                            'severity': 'high',
                            'file': str(file_path),
                            'message': 'AnimationController may not be disposed',
                            'suggestion': 'Dispose AnimationController in dispose() method'
                        })

                # TextEditingController without dispose
                if 'TextEditingController' in content and 'TextEditingController.dispose' not in content:
                    if '.dispose()' not in content:
                        issues.append({
                            'type': 'memory',
                            'severity': 'medium',
                            'file': str(file_path),
                            'message': 'TextEditingController may not be disposed',
                            'suggestion': 'Dispose TextEditingController in dispose() method'
                        })

            except Exception as e:
                logger.error(f"Error analyzing {file_path}: {e}")

        return issues[:15]

    def _analyze_build_size(self, project_path: str) -> Dict[str, Any]:
        """Analyze build size"""
        build_path = Path(project_path) / 'build'
        analysis = {
            'total_size_mb': 0,
            'breakdown': {},
            'score': 80
        }

        if build_path.exists():
            # Android APK
            apk_path = build_path / 'app' / 'outputs' / 'flutter-apk'
            if apk_path.exists():
                for apk in apk_path.glob('*.apk'):
                    size_mb = apk.stat().st_size / (1024 * 1024)
                    analysis['breakdown']['android_apk'] = round(size_mb, 2)
                    analysis['total_size_mb'] += size_mb

            # iOS
            ios_path = build_path / 'ios'
            if ios_path.exists():
                total_ios = sum(f.stat().st_size for f in ios_path.rglob('*') if f.is_file())
                analysis['breakdown']['ios'] = round(total_ios / (1024 * 1024), 2)

            # Web
            web_path = build_path / 'web'
            if web_path.exists():
                total_web = sum(f.stat().st_size for f in web_path.rglob('*') if f.is_file())
                analysis['breakdown']['web'] = round(total_web / (1024 * 1024), 2)

        # Calculate score based on size
        if analysis['total_size_mb'] > 100:
            analysis['score'] = 40
        elif analysis['total_size_mb'] > 50:
            analysis['score'] = 60
        elif analysis['total_size_mb'] > 20:
            analysis['score'] = 80
        else:
            analysis['score'] = 95

        return analysis

    def _generate_suggestions(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Generate optimization suggestions"""
        suggestions = set()

        for issue in issues:
            if issue.get('suggestion'):
                suggestions.add(issue['suggestion'])

        # Add general suggestions
        general = [
            'Use const constructors where possible',
            'Implement pagination for large lists',
            'Use cached_network_image for network images',
            'Profile app with Flutter DevTools',
            'Enable tree shaking for release builds'
        ]

        all_suggestions = list(suggestions) + general[:3]
        return all_suggestions[:10]

    async def optimize_assets(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize images and assets for better performance with real image processing"""
        assets_path = args.get('assetsPath')
        compress_images = args.get('compressImages', True)
        generate_webp = args.get('generateWebP', True)
        remove_unused = args.get('removeUnused', False)
        apply_optimization = args.get('applyOptimization', False)  # Actually modify files
        quality = args.get('quality', 85)  # JPEG/WebP quality
        max_dimension = args.get('maxDimension', 2048)  # Max width/height

        if not assets_path or not Path(assets_path).exists():
            return {'success': False, 'error': 'Assets path not found'}

        assets_dir = Path(assets_path)
        analysis = {
            'total_files': 0,
            'total_size_mb': 0,
            'original_size_mb': 0,
            'by_type': {},
            'optimization_potential': [],
            'optimized_files': [],
            'suggestions': []
        }

        # Analyze and optionally optimize assets
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}

        for file_path in assets_dir.rglob('*'):
            if file_path.is_file():
                analysis['total_files'] += 1
                original_size = file_path.stat().st_size
                size_mb = original_size / (1024 * 1024)
                analysis['total_size_mb'] += size_mb
                analysis['original_size_mb'] += size_mb

                ext = file_path.suffix.lower()
                if ext not in analysis['by_type']:
                    analysis['by_type'][ext] = {'count': 0, 'size_mb': 0, 'original_mb': 0}
                analysis['by_type'][ext]['count'] += 1
                analysis['by_type'][ext]['size_mb'] += size_mb
                analysis['by_type'][ext]['original_mb'] += size_mb

                # Process images
                if ext in image_extensions:
                    optimization_info = self._analyze_image(file_path, max_dimension)

                    if optimization_info.get('can_optimize'):
                        potential = {
                            'file': str(file_path),
                            'original_size_mb': round(size_mb, 3),
                            'dimensions': optimization_info.get('dimensions'),
                            'suggestion': optimization_info.get('suggestion', ''),
                            'potential_savings': optimization_info.get('potential_savings', '')
                        }
                        analysis['optimization_potential'].append(potential)

                        # Actually optimize if requested
                        if apply_optimization:
                            result = self._optimize_image(
                                file_path, compress_images, generate_webp, quality, max_dimension
                            )
                            if result.get('success'):
                                new_size_mb = result.get('new_size_mb', size_mb)
                                savings = size_mb - new_size_mb
                                analysis['total_size_mb'] -= savings
                                analysis['by_type'][ext]['size_mb'] -= savings
                                analysis['optimized_files'].append({
                                    'file': str(file_path),
                                    'original_mb': round(size_mb, 3),
                                    'optimized_mb': round(new_size_mb, 3),
                                    'savings_mb': round(savings, 3),
                                    'savings_percent': round((savings / size_mb) * 100, 1) if size_mb > 0 else 0,
                                    'webp_created': result.get('webp_created', False)
                                })

        # Calculate total savings
        total_savings = analysis['original_size_mb'] - analysis['total_size_mb']

        # Generate suggestions
        if not apply_optimization:
            if compress_images and analysis['optimization_potential']:
                analysis['suggestions'].append(f"Set applyOptimization=true to compress {len(analysis['optimization_potential'])} images")
            if generate_webp:
                png_count = analysis['by_type'].get('.png', {}).get('count', 0)
                jpg_count = analysis['by_type'].get('.jpg', {}).get('count', 0) + analysis['by_type'].get('.jpeg', {}).get('count', 0)
                if png_count + jpg_count > 0:
                    analysis['suggestions'].append(f"WebP conversion available for {png_count + jpg_count} images (typically 30% smaller)")

        if analysis['total_size_mb'] > 10:
            analysis['suggestions'].append('Consider lazy loading large assets')
        if analysis['by_type'].get('.gif', {}).get('count', 0) > 0:
            analysis['suggestions'].append('Consider converting GIFs to Lottie animations for better performance')

        analysis['total_size_mb'] = round(analysis['total_size_mb'], 2)
        analysis['original_size_mb'] = round(analysis['original_size_mb'], 2)

        return {
            'success': True,
            'assets_path': str(assets_path),
            'analysis': analysis,
            'optimization_applied': apply_optimization,
            'total_savings_mb': round(total_savings, 2),
            'settings': {
                'compress_images': compress_images,
                'generate_webp': generate_webp,
                'quality': quality,
                'max_dimension': max_dimension
            }
        }

    def _analyze_image(self, file_path: Path, max_dimension: int) -> Dict[str, Any]:
        """Analyze an image for optimization potential"""
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                file_size = file_path.stat().st_size
                ext = file_path.suffix.lower()

                result = {
                    'dimensions': {'width': width, 'height': height},
                    'format': img.format,
                    'mode': img.mode,
                    'can_optimize': False,
                    'suggestion': '',
                    'potential_savings': ''
                }

                reasons = []

                # Check if oversized
                if width > max_dimension or height > max_dimension:
                    reasons.append(f'Resize from {width}x{height} to max {max_dimension}px')
                    result['can_optimize'] = True

                # Check if PNG could be JPEG (no transparency)
                if ext == '.png' and img.mode in ('RGB', 'L'):
                    reasons.append('PNG without transparency - consider JPEG/WebP')
                    result['can_optimize'] = True

                # Check if large file that could benefit from compression
                if file_size > 500 * 1024:  # > 500KB
                    reasons.append('Large file - compression recommended')
                    result['can_optimize'] = True

                # Estimate savings
                if ext in ('.png', '.jpg', '.jpeg'):
                    result['potential_savings'] = '20-40% with WebP conversion'

                result['suggestion'] = '; '.join(reasons) if reasons else 'Already optimized'
                return result

        except Exception as e:
            logger.error(f"Error analyzing image {file_path}: {e}")
            return {'can_optimize': False, 'error': str(e)}

    def _optimize_image(self, file_path: Path, compress: bool, generate_webp: bool,
                        quality: int, max_dimension: int) -> Dict[str, Any]:
        """Actually optimize an image file"""
        try:
            with Image.open(file_path) as img:
                original_size = file_path.stat().st_size
                width, height = img.size

                # Convert to RGB if necessary for JPEG/WebP (remove alpha if present)
                if img.mode in ('RGBA', 'P'):
                    # Create white background for transparent images
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')

                # Resize if needed
                resized = False
                if width > max_dimension or height > max_dimension:
                    ratio = min(max_dimension / width, max_dimension / height)
                    new_size = (int(width * ratio), int(height * ratio))
                    img = img.resize(new_size, Image.Resampling.LANCZOS)
                    resized = True

                result = {'success': True, 'webp_created': False}

                # Save optimized version (always save if resized or compress requested)
                ext = file_path.suffix.lower()
                if compress or resized:
                    if ext in ('.jpg', '.jpeg'):
                        img.save(file_path, 'JPEG', quality=quality, optimize=True)
                    elif ext == '.png':
                        img.save(file_path, 'PNG', optimize=True)
                    else:
                        # Fallback for other formats
                        img.save(file_path)

                # Generate WebP version
                if generate_webp:
                    webp_path = file_path.with_suffix('.webp')
                    img.save(webp_path, 'WebP', quality=quality)
                    result['webp_created'] = True
                    result['webp_path'] = str(webp_path)
                    result['webp_size_mb'] = webp_path.stat().st_size / (1024 * 1024)

                new_size = file_path.stat().st_size
                result['new_size_mb'] = new_size / (1024 * 1024)
                result['original_size_mb'] = original_size / (1024 * 1024)

                return result

        except Exception as e:
            logger.error(f"Error optimizing image {file_path}: {e}")
            return {'success': False, 'error': str(e)}


# Global handler instance
handler = PerformanceHandler()

# Register tools
register_flutter_tool(
    tool_id="analyze_performance",
    handler=handler.analyze_performance,
    category="Performance",
    description="Analyze Flutter app performance and provide optimization suggestions",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "checkRenderPerformance": {"type": "boolean"},
            "checkMemoryLeaks": {"type": "boolean"},
            "analyzeBuildSize": {"type": "boolean"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="optimize_assets",
    handler=handler.optimize_assets,
    category="Performance",
    description="Optimize images and assets for better performance",
    params_schema={
        "type": "object",
        "properties": {
            "assetsPath": {"type": "string"},
            "compressImages": {"type": "boolean"},
            "generateWebP": {"type": "boolean"},
            "removeUnused": {"type": "boolean"}
        },
        "required": ["assetsPath"]
    },
    memvid_collections=["flutter-patterns"]
)
