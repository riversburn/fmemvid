"""
API & Data Handler for fmemvid
3 tools for mock servers, JSON models, and i18n
"""

import json
from typing import Dict, Any, List
from datetime import datetime
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class ApiDataHandler:
    """Handler for API and data tools"""

    async def create_mock_server(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create mock API server for development"""
        port = args.get('port', 3000)
        endpoints = args.get('endpoints', [])
        delay_ms = args.get('delayMs', 0)
        use_faker = args.get('usefaker', True)

        server_code = f'''// Mock Server for Flutter Development
// Port: {port}

const express = require('express');
const cors = require('cors');
const app = express();

app.use(cors());
app.use(express.json());

// Delay middleware
app.use((req, res, next) => {{
  setTimeout(next, {delay_ms});
}});

'''
        for endpoint in endpoints:
            method = endpoint.get('method', 'GET').lower()
            path = endpoint.get('path', '/')
            response = endpoint.get('response', {})

            server_code += f'''
app.{method}('{path}', (req, res) => {{
  res.json({json.dumps(response, indent=2)});
}});
'''

        server_code += f'''
app.listen({port}, () => {{
  console.log('Mock server running on port {port}');
}});
'''

        return {
            'success': True,
            'code': server_code,
            'port': port,
            'endpoints': len(endpoints),
            'delay_ms': delay_ms
        }

    async def generate_json_models(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate JSON serialization models from schema"""
        schema = args.get('schema', {})
        class_name = args.get('className', 'Model')
        include_from_json = args.get('includeFromJson', True)
        include_to_json = args.get('includeToJson', True)
        immutable = args.get('immutable', True)

        fields = []
        constructor_params = []
        from_json_fields = []
        to_json_fields = []

        for field_name, field_type in schema.get('properties', {}).items():
            dart_type = self._json_type_to_dart(field_type)
            fields.append(f"  final {dart_type} {field_name};")
            constructor_params.append(f"{'required ' if immutable else ''}this.{field_name}")
            from_json_fields.append(f"      {field_name}: json['{field_name}'] as {dart_type}")
            to_json_fields.append(f"      '{field_name}': {field_name}")

        code = f'''import 'package:json_annotation/json_annotation.dart';

part '{class_name.lower()}.g.dart';

@JsonSerializable()
class {class_name} {{
{chr(10).join(fields)}

  {"const " if immutable else ""}{class_name}({{
    {", ".join(constructor_params)},
  }});
'''

        if include_from_json:
            code += f'''
  factory {class_name}.fromJson(Map<String, dynamic> json) =>
      _${class_name}FromJson(json);
'''

        if include_to_json:
            code += f'''
  Map<String, dynamic> toJson() => _${class_name}ToJson(this);
'''

        code += '''}
'''

        return {
            'success': True,
            'code': code,
            'class_name': class_name,
            'fields_count': len(fields),
            'immutable': immutable
        }

    def _json_type_to_dart(self, field_type: Any) -> str:
        """Convert JSON schema type to Dart type"""
        if isinstance(field_type, dict):
            type_str = field_type.get('type', 'dynamic')
        else:
            type_str = str(field_type)

        type_map = {
            'string': 'String',
            'integer': 'int',
            'number': 'double',
            'boolean': 'bool',
            'array': 'List<dynamic>',
            'object': 'Map<String, dynamic>'
        }
        return type_map.get(type_str, 'dynamic')

    async def generate_i18n(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate internationalization files and setup"""
        languages = args.get('languages', ['en'])
        default_language = args.get('defaultLanguage', 'en')
        translation_keys = args.get('translationKeys', [])

        files = {}

        # Generate ARB files for each language
        for lang in languages:
            arb_content = {
                "@@locale": lang,
            }
            for key_info in translation_keys:
                key = key_info.get('key', '')
                value = key_info.get(lang, key_info.get('default', key))
                arb_content[key] = value

            files[f'app_{lang}.arb'] = json.dumps(arb_content, indent=2, ensure_ascii=False)

        # Generate l10n.yaml
        l10n_yaml = f'''arb-dir: lib/l10n
template-arb-file: app_{default_language}.arb
output-localization-file: app_localizations.dart
'''
        files['l10n.yaml'] = l10n_yaml

        # Generate usage example
        usage_code = '''// Add to pubspec.yaml:
// flutter:
//   generate: true
//
// dependencies:
//   flutter_localizations:
//     sdk: flutter
//   intl: any

// In MaterialApp:
// localizationsDelegates: AppLocalizations.localizationsDelegates,
// supportedLocales: AppLocalizations.supportedLocales,

// Usage:
// AppLocalizations.of(context)!.yourKey
'''
        files['i18n_usage.dart'] = usage_code

        return {
            'success': True,
            'files': files,
            'languages': languages,
            'default_language': default_language,
            'keys_count': len(translation_keys)
        }


handler = ApiDataHandler()

register_flutter_tool(
    tool_id="create_mock_server",
    handler=handler.create_mock_server,
    category="API & Data",
    description="Create mock API server for development",
    params_schema={
        "type": "object",
        "properties": {
            "port": {"type": "number"},
            "endpoints": {"type": "array"},
            "delayMs": {"type": "number"},
            "usefaker": {"type": "boolean"}
        },
        "required": ["port", "endpoints"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="generate_json_models",
    handler=handler.generate_json_models,
    category="API & Data",
    description="Generate JSON serialization models from schema",
    params_schema={
        "type": "object",
        "properties": {
            "schema": {"type": "object"},
            "className": {"type": "string"},
            "includeFromJson": {"type": "boolean"},
            "includeToJson": {"type": "boolean"},
            "immutable": {"type": "boolean"}
        },
        "required": ["schema", "className"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="generate_i18n",
    handler=handler.generate_i18n,
    category="API & Data",
    description="Generate internationalization files and setup",
    params_schema={
        "type": "object",
        "properties": {
            "languages": {"type": "array", "items": {"type": "string"}},
            "defaultLanguage": {"type": "string"},
            "translationKeys": {"type": "array"}
        },
        "required": ["languages", "defaultLanguage"]
    },
    memvid_collections=["flutter-patterns"]
)
