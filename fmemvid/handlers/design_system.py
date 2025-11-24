"""
Design System Handler for fmemvid
5 tools for design consistency and token management
"""

import re
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class DesignSystemHandler:
    """Handler for design system tools"""

    async def audit_design_consistency(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Audit design consistency across the project"""
        project_path = args.get('projectPath')

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        audit = {
            'hardcoded_colors': [],
            'hardcoded_spacing': [],
            'hardcoded_fonts': [],
            'inconsistencies': [],
            'score': 100
        }

        lib_path = Path(project_path) / 'lib'
        if not lib_path.exists():
            return {'success': False, 'error': 'lib directory not found'}

        for dart_file in lib_path.rglob('*.dart'):
            try:
                with open(dart_file, 'r') as f:
                    content = f.read()
                    lines = content.split('\n')

                rel_path = str(dart_file.relative_to(project_path))

                # Check for hardcoded colors
                color_pattern = r'Color\(0x[A-Fa-f0-9]{8}\)|Colors\.\w+'
                for i, line in enumerate(lines, 1):
                    if re.search(color_pattern, line):
                        if 'const' not in line and 'theme' not in line.lower():
                            audit['hardcoded_colors'].append({
                                'file': rel_path,
                                'line': i,
                                'code': line.strip()[:50]
                            })

                # Check for hardcoded spacing
                spacing_pattern = r'EdgeInsets\.(all|symmetric|only)\(\s*\d+\.?\d*\s*\)'
                for i, line in enumerate(lines, 1):
                    if re.search(spacing_pattern, line):
                        if 'const' not in line:
                            audit['hardcoded_spacing'].append({
                                'file': rel_path,
                                'line': i,
                                'code': line.strip()[:50]
                            })

                # Check for hardcoded fonts
                font_pattern = r"fontFamily:\s*['\"]"
                for i, line in enumerate(lines, 1):
                    if re.search(font_pattern, line):
                        audit['hardcoded_fonts'].append({
                            'file': rel_path,
                            'line': i,
                            'code': line.strip()[:50]
                        })

            except Exception as e:
                logger.error(f"Error auditing {dart_file}: {e}")

        # Calculate score
        total_issues = (
            len(audit['hardcoded_colors']) +
            len(audit['hardcoded_spacing']) +
            len(audit['hardcoded_fonts'])
        )
        audit['score'] = max(0, 100 - total_issues * 2)

        # Limit results
        audit['hardcoded_colors'] = audit['hardcoded_colors'][:20]
        audit['hardcoded_spacing'] = audit['hardcoded_spacing'][:20]
        audit['hardcoded_fonts'] = audit['hardcoded_fonts'][:10]

        return {
            'success': True,
            'audit': audit
        }

    async def extract_design_tokens(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Extract design tokens from project theme files"""
        project_path = args.get('projectPath')

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        tokens = {
            'colors': {},
            'spacing': {},
            'typography': {},
            'borders': {}
        }

        lib_path = Path(project_path) / 'lib'
        if not lib_path.exists():
            return {'success': True, 'tokens': tokens}

        # Find theme files
        theme_files = list(lib_path.rglob('*theme*.dart'))
        theme_files.extend(lib_path.rglob('*color*.dart'))
        theme_files.extend(lib_path.rglob('*style*.dart'))

        for theme_file in theme_files:
            try:
                with open(theme_file, 'r') as f:
                    content = f.read()

                # Extract color definitions
                color_matches = re.findall(
                    r'static\s+const\s+Color\s+(\w+)\s*=\s*Color\((0x[A-Fa-f0-9]{8})\)',
                    content
                )
                for name, value in color_matches:
                    tokens['colors'][name] = value

                # Extract spacing
                spacing_matches = re.findall(
                    r'static\s+const\s+double\s+(\w*spacing\w*|\w*margin\w*|\w*padding\w*)\s*=\s*([\d.]+)',
                    content, re.IGNORECASE
                )
                for name, value in spacing_matches:
                    tokens['spacing'][name] = float(value)

                # Extract typography
                text_style_matches = re.findall(
                    r'static\s+const\s+TextStyle\s+(\w+)',
                    content
                )
                for name in text_style_matches:
                    tokens['typography'][name] = {'defined': True}

            except Exception as e:
                logger.error(f"Error extracting from {theme_file}: {e}")

        return {
            'success': True,
            'tokens': tokens,
            'files_scanned': len(theme_files)
        }

    async def create_design_tokens(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create design system tokens"""
        tokens = args.get('tokens', [])
        format_type = args.get('format', 'dart')

        if format_type == 'dart':
            code = self._generate_dart_tokens(tokens)
        elif format_type == 'json':
            code = self._generate_json_tokens(tokens)
        elif format_type == 'css':
            code = self._generate_css_tokens(tokens)
        else:
            code = self._generate_dart_tokens(tokens)

        return {
            'success': True,
            'code': code,
            'format': format_type,
            'tokens_count': len(tokens)
        }

    def _generate_dart_tokens(self, tokens: List[Dict]) -> str:
        code = '''import 'package:flutter/material.dart';

/// Design System Tokens
/// Generated by fmemvid
class DesignTokens {
'''
        # Group by category
        categories = {}
        for token in tokens:
            cat = token.get('category', 'misc')
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(token)

        for category, cat_tokens in categories.items():
            code += f'\n  // {category.upper()} TOKENS\n'
            for token in cat_tokens:
                name = token.get('name', 'token')
                value = token.get('value')
                desc = token.get('description', '')

                if category == 'color':
                    code += f'  /// {desc}\n' if desc else ''
                    code += f"  static const Color {name} = Color(0xFF{str(value).replace('#', '')});\n"
                elif category == 'spacing':
                    code += f'  /// {desc}\n' if desc else ''
                    code += f'  static const double {name} = {value};\n'
                elif category == 'typography':
                    code += f'  /// {desc}\n' if desc else ''
                    code += f"  static const String {name} = '{value}';\n"

        code += '}\n'
        return code

    def _generate_json_tokens(self, tokens: List[Dict]) -> str:
        import json
        return json.dumps({'tokens': tokens}, indent=2)

    def _generate_css_tokens(self, tokens: List[Dict]) -> str:
        code = ':root {\n'
        for token in tokens:
            name = token.get('name', 'token').replace('_', '-')
            value = token.get('value')
            code += f'  --{name}: {value};\n'
        code += '}\n'
        return code

    async def generate_design_tokens(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate design token file from configuration"""
        name = args.get('name', 'AppTheme')
        colors = args.get('colors', {})
        typography = args.get('typography', {})
        spacing = args.get('spacing', {})
        breakpoints = args.get('breakpoints', {})

        code = f'''import 'package:flutter/material.dart';

/// {name} Design Tokens
/// Generated by fmemvid at {datetime.utcnow().isoformat()}

class {name} {{
'''
        # Colors
        if colors:
            code += '  // COLORS\n'
            for color_name, color_value in colors.items():
                hex_val = str(color_value).replace('#', '')
                code += f"  static const Color {color_name} = Color(0xFF{hex_val});\n"
            code += '\n'

        # Typography
        if typography:
            code += '  // TYPOGRAPHY\n'
            for typo_name, typo_value in typography.items():
                if isinstance(typo_value, dict):
                    code += f'  static const TextStyle {typo_name} = TextStyle(\n'
                    if 'fontSize' in typo_value:
                        code += f"    fontSize: {typo_value['fontSize']},\n"
                    if 'fontWeight' in typo_value:
                        code += f"    fontWeight: FontWeight.{typo_value['fontWeight']},\n"
                    code += '  );\n'
            code += '\n'

        # Spacing
        if spacing:
            code += '  // SPACING\n'
            for space_name, space_value in spacing.items():
                code += f'  static const double {space_name} = {space_value};\n'
            code += '\n'

        # Breakpoints
        if breakpoints:
            code += '  // BREAKPOINTS\n'
            for bp_name, bp_value in breakpoints.items():
                code += f'  static const double {bp_name} = {bp_value};\n'

        code += '}\n'

        return {
            'success': True,
            'code': code,
            'name': name
        }

    async def validate_design_system(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Validate design system usage across project"""
        project_path = args.get('projectPath')
        token_file = args.get('tokenFile')

        if not project_path or not Path(project_path).exists():
            return {'success': False, 'error': 'Project path not found'}

        validation = {
            'valid': True,
            'issues': [],
            'coverage': 0,
            'recommendations': []
        }

        lib_path = Path(project_path) / 'lib'
        if not lib_path.exists():
            return {'success': False, 'error': 'lib directory not found'}

        total_style_refs = 0
        theme_refs = 0

        for dart_file in lib_path.rglob('*.dart'):
            try:
                with open(dart_file, 'r') as f:
                    content = f.read()

                # Count total style references
                total_style_refs += content.count('Color(')
                total_style_refs += content.count('EdgeInsets')
                total_style_refs += content.count('TextStyle(')

                # Count theme references
                theme_refs += content.count('Theme.of(context)')
                theme_refs += content.count('theme.')
                theme_refs += content.count('AppTheme.')

            except:
                pass

        if total_style_refs > 0:
            validation['coverage'] = min(100, int((theme_refs / total_style_refs) * 100))
        else:
            validation['coverage'] = 100

        validation['valid'] = validation['coverage'] >= 70

        if validation['coverage'] < 50:
            validation['recommendations'].append('Consider extracting hardcoded values to theme')
        if validation['coverage'] < 80:
            validation['recommendations'].append('Use Theme.of(context) for dynamic theming')

        return {
            'success': True,
            'validation': validation
        }


handler = DesignSystemHandler()

register_flutter_tool(
    tool_id="audit_design_consistency",
    handler=handler.audit_design_consistency,
    category="Design System",
    description="Audit design consistency across the project",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="extract_design_tokens",
    handler=handler.extract_design_tokens,
    category="Design System",
    description="Extract design tokens from project theme files",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="create_design_tokens",
    handler=handler.create_design_tokens,
    category="Design System",
    description="Create design system tokens",
    params_schema={
        "type": "object",
        "properties": {
            "tokens": {"type": "array"},
            "format": {"type": "string", "enum": ["css", "scss", "js", "json", "dart"]}
        },
        "required": ["tokens", "format"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="generate_design_tokens",
    handler=handler.generate_design_tokens,
    category="Design System",
    description="Generate design token file from configuration",
    params_schema={
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "colors": {"type": "object"},
            "typography": {"type": "object"},
            "spacing": {"type": "object"},
            "breakpoints": {"type": "object"}
        },
        "required": ["name", "colors", "typography", "spacing", "breakpoints"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="validate_design_system",
    handler=handler.validate_design_system,
    category="Design System",
    description="Validate design system usage across project",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "tokenFile": {"type": "string"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)
