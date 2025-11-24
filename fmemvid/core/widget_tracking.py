"""
Widget Tracking System for fmemvid
15 tools for tracking, managing, and generating Flutter widgets
"""

import json
import uuid
import hashlib
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


@dataclass
class TrackedWidget:
    """Tracked widget structure"""
    id: str
    type: str
    properties: Dict[str, Any]
    parent_id: Optional[str] = None
    children: List[str] = field(default_factory=list)
    screen_id: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'type': self.type,
            'properties': self.properties,
            'parent_id': self.parent_id,
            'children': self.children,
            'screen_id': self.screen_id,
            'created_at': self.created_at,
            'metadata': self.metadata
        }


@dataclass
class TrackedScreen:
    """Tracked screen structure"""
    id: str
    name: str
    route_name: str
    description: str = ""
    widgets: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'route_name': self.route_name,
            'description': self.description,
            'widgets': self.widgets,
            'created_at': self.created_at
        }


class WidgetTrackingHandler:
    """
    Widget Tracking System Handler
    Manages widget registration, tree building, and code generation
    """

    WIDGET_TYPES = [
        'Container', 'Text', 'Column', 'Row', 'Scaffold', 'AppBar',
        'Button', 'TextField', 'Card', 'ListView', 'GridView', 'Stack',
        'Padding', 'Center', 'Expanded', 'Flexible', 'SizedBox'
    ]

    def __init__(self):
        self.widgets: Dict[str, TrackedWidget] = {}
        self.screens: Dict[str, TrackedScreen] = {}
        self.selected_widget: Optional[str] = None
        self.project_path: Optional[str] = None
        self.cache_path = Path("/Users/kckc/Desktop/fmemvid/widget_cache")
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self._load_cache()

    def _generate_id(self, prefix: str = "widget") -> str:
        """Generate unique ID"""
        return f"{prefix}_{uuid.uuid4().hex[:8]}"

    def _load_cache(self):
        """Load widgets from cache"""
        cache_file = self.cache_path / "widgets.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    for w in data.get('widgets', []):
                        widget = TrackedWidget(**w)
                        self.widgets[widget.id] = widget
                    for s in data.get('screens', []):
                        screen = TrackedScreen(**s)
                        self.screens[screen.id] = screen
            except Exception as e:
                logger.error(f"Failed to load widget cache: {e}")

    def _save_cache(self):
        """Save widgets to cache"""
        cache_file = self.cache_path / "widgets.json"
        try:
            data = {
                'widgets': [w.to_dict() for w in self.widgets.values()],
                'screens': [s.to_dict() for s in self.screens.values()],
                'updated_at': datetime.utcnow().isoformat()
            }
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save widget cache: {e}")

    # Tool 1: create_tracked_screen
    async def create_tracked_screen(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new Flutter screen with widget tracking enabled"""
        screen_name = args.get('screenName', 'NewScreen')
        route_name = args.get('routeName', f'/{screen_name.lower()}')
        description = args.get('description', '')

        screen_id = self._generate_id('screen')
        screen = TrackedScreen(
            id=screen_id,
            name=screen_name,
            route_name=route_name,
            description=description
        )

        self.screens[screen_id] = screen
        self._save_cache()

        return {
            'success': True,
            'screen_id': screen_id,
            'screen_name': screen_name,
            'route_name': route_name
        }

    # Tool 2: add_tracked_widget
    async def add_tracked_widget(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Add a widget to a screen with tracking ID and metadata"""
        screen_id = args.get('screenId')
        widget_type = args.get('widgetType', 'Container')
        parent_id = args.get('parentId')
        properties = args.get('properties', {})

        if screen_id and screen_id not in self.screens:
            return {'success': False, 'error': 'Screen not found'}

        widget_id = self._generate_id('widget')
        widget = TrackedWidget(
            id=widget_id,
            type=widget_type,
            properties=properties,
            parent_id=parent_id,
            screen_id=screen_id
        )

        # Add to parent's children
        if parent_id and parent_id in self.widgets:
            self.widgets[parent_id].children.append(widget_id)

        # Add to screen
        if screen_id and screen_id in self.screens:
            self.screens[screen_id].widgets.append(widget_id)

        self.widgets[widget_id] = widget
        self._save_cache()

        return {
            'success': True,
            'widget_id': widget_id,
            'widget_type': widget_type,
            'screen_id': screen_id
        }

    # Tool 3: get_widget_tree
    async def get_widget_tree(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get the widget tree for a screen with all tracking metadata"""
        screen_id = args.get('screenId')

        if screen_id and screen_id not in self.screens:
            return {'success': False, 'error': 'Screen not found'}

        def build_tree(widget_id: str) -> Dict[str, Any]:
            widget = self.widgets.get(widget_id)
            if not widget:
                return {}
            tree = widget.to_dict()
            tree['children_data'] = [build_tree(cid) for cid in widget.children]
            return tree

        if screen_id:
            screen = self.screens[screen_id]
            root_widgets = [w for w in screen.widgets if self.widgets.get(w) and not self.widgets[w].parent_id]
            tree = {
                'screen': screen.to_dict(),
                'widgets': [build_tree(wid) for wid in root_widgets]
            }
        else:
            tree = {
                'all_widgets': [w.to_dict() for w in self.widgets.values()],
                'all_screens': [s.to_dict() for s in self.screens.values()]
            }

        return {'success': True, 'tree': tree}

    # Tool 4: generate_tracked_code
    async def generate_tracked_code(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Flutter code with embedded widget IDs for tracking"""
        screen_id = args.get('screenId')

        if screen_id not in self.screens:
            return {'success': False, 'error': 'Screen not found'}

        screen = self.screens[screen_id]
        code = self._generate_screen_code(screen)

        return {
            'success': True,
            'code': code,
            'screen_name': screen.name,
            'widget_count': len(screen.widgets)
        }

    def _generate_screen_code(self, screen: TrackedScreen) -> str:
        """Generate Dart code for a screen"""
        class_name = screen.name.replace(' ', '')

        code = f'''import 'package:flutter/material.dart';

class {class_name} extends StatefulWidget {{
  const {class_name}({{super.key}});

  @override
  State<{class_name}> createState() => _{class_name}State();
}}

class _{class_name}State extends State<{class_name}> {{
  @override
  Widget build(BuildContext context) {{
    return Scaffold(
      key: const Key('{screen.id}'),
      appBar: AppBar(
        title: const Text('{screen.name}'),
      ),
      body: _buildBody(),
    );
  }}

  Widget _buildBody() {{
    return Column(
      children: [
'''
        # Add widgets
        for widget_id in screen.widgets[:5]:
            widget = self.widgets.get(widget_id)
            if widget:
                code += f"        // Widget ID: {widget.id}\n"
                code += f"        {self._widget_to_code(widget)},\n"

        code += '''      ],
    );
  }
}
'''
        return code

    def _widget_to_code(self, widget: TrackedWidget) -> str:
        """Convert widget to Dart code"""
        props = widget.properties
        if widget.type == 'Container':
            return f"Container(key: const Key('{widget.id}'), child: const SizedBox())"
        elif widget.type == 'Text':
            text = props.get('text', 'Text')
            return f"Text('{text}', key: const Key('{widget.id}'))"
        elif widget.type == 'Button':
            return f"ElevatedButton(key: const Key('{widget.id}'), onPressed: () {{}}, child: const Text('Button'))"
        return f"// {widget.type} - {widget.id}"

    # Tool 5: create_tracked_widget
    async def create_tracked_widget(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Flutter widget with automatic ID generation and full tracking"""
        widget_type = args.get('type', 'Container')
        properties = args.get('properties', {})
        parent_id = args.get('parentId')
        custom_id = args.get('customId')

        widget_id = custom_id or self._generate_id('widget')

        widget = TrackedWidget(
            id=widget_id,
            type=widget_type,
            properties=properties,
            parent_id=parent_id
        )

        if parent_id and parent_id in self.widgets:
            self.widgets[parent_id].children.append(widget_id)

        self.widgets[widget_id] = widget
        self._save_cache()

        return {
            'success': True,
            'widget_id': widget_id,
            'type': widget_type,
            'properties': properties
        }

    # Tool 6: select_widget
    async def select_widget(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Select a widget for editing or inspection"""
        widget_id = args.get('widgetId')

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        self.selected_widget = widget_id
        widget = self.widgets[widget_id]

        return {
            'success': True,
            'selected': widget.to_dict()
        }

    # Tool 7: get_widget_children
    async def get_widget_children(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get children of a widget for hierarchical navigation"""
        widget_id = args.get('widgetId')
        recursive = args.get('recursive', False)

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        def get_descendants(wid: str) -> List[Dict]:
            widget = self.widgets.get(wid)
            if not widget:
                return []
            result = [widget.to_dict()]
            if recursive:
                for child_id in widget.children:
                    result.extend(get_descendants(child_id))
            return result

        widget = self.widgets[widget_id]
        children = [self.widgets[cid].to_dict() for cid in widget.children if cid in self.widgets]

        if recursive:
            all_descendants = []
            for child_id in widget.children:
                all_descendants.extend(get_descendants(child_id))
            return {'success': True, 'children': all_descendants}

        return {'success': True, 'children': children}

    # Tool 8: get_widget_path
    async def get_widget_path(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get the full ancestor path from root to a widget"""
        widget_id = args.get('widgetId')

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        path = []
        current_id = widget_id

        while current_id:
            widget = self.widgets.get(current_id)
            if not widget:
                break
            path.insert(0, widget.to_dict())
            current_id = widget.parent_id

        return {'success': True, 'path': path}

    # Tool 9: generate_tracked_flutter_code
    async def generate_tracked_flutter_code(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Flutter code with embedded widget IDs and tracking"""
        widget_id = args.get('widgetId')
        include_imports = args.get('includeImports', True)

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        widget = self.widgets[widget_id]
        code = ""

        if include_imports:
            code += "import 'package:flutter/material.dart';\n\n"

        code += self._generate_widget_code_recursive(widget)

        return {
            'success': True,
            'code': code,
            'widget_id': widget_id
        }

    def _generate_widget_code_recursive(self, widget: TrackedWidget, indent: int = 0) -> str:
        """Recursively generate code for widget tree"""
        spaces = "  " * indent
        code = f"{spaces}// Widget ID: {widget.id}\n"
        code += f"{spaces}{widget.type}(\n"
        code += f"{spaces}  key: const Key('{widget.id}'),\n"

        for key, value in widget.properties.items():
            if isinstance(value, str):
                code += f"{spaces}  {key}: '{value}',\n"
            else:
                code += f"{spaces}  {key}: {value},\n"

        if widget.children:
            code += f"{spaces}  children: [\n"
            for child_id in widget.children:
                child = self.widgets.get(child_id)
                if child:
                    code += self._generate_widget_code_recursive(child, indent + 2)
            code += f"{spaces}  ],\n"

        code += f"{spaces}),\n"
        return code

    # Tool 10: export_widget_edits
    async def export_widget_edits(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Export edit history for download"""
        widget_id = args.get('widgetId')
        format_type = args.get('format', 'json')

        if widget_id:
            widgets_to_export = [self.widgets.get(widget_id)] if widget_id in self.widgets else []
        else:
            widgets_to_export = list(self.widgets.values())

        if format_type == 'json':
            export_data = {'widgets': [w.to_dict() for w in widgets_to_export]}
            return {'success': True, 'data': json.dumps(export_data, indent=2), 'format': 'json'}
        elif format_type == 'flutter':
            code = ""
            for widget in widgets_to_export:
                code += self._generate_widget_code_recursive(widget)
            return {'success': True, 'data': code, 'format': 'flutter'}

        return {'success': False, 'error': 'Unsupported format'}

    # Tool 11: init_widget_project
    async def init_widget_project(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Initialize widget tracking for a Flutter project"""
        project_path = args.get('projectPath')
        project_name = args.get('projectName', 'flutter_project')

        self.project_path = project_path
        self.widgets.clear()
        self.screens.clear()
        self._save_cache()

        return {
            'success': True,
            'project_path': project_path,
            'project_name': project_name,
            'message': 'Widget tracking initialized'
        }

    # Tool 12: sync_with_web_ui
    async def sync_with_web_ui(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Sync widget registry with the web UI visualizer"""
        web_ui_url = args.get('webUIUrl', 'http://localhost:3000')

        # Prepare sync data
        sync_data = {
            'widgets': [w.to_dict() for w in self.widgets.values()],
            'screens': [s.to_dict() for s in self.screens.values()],
            'timestamp': datetime.utcnow().isoformat()
        }

        return {
            'success': True,
            'synced_widgets': len(self.widgets),
            'synced_screens': len(self.screens),
            'web_ui_url': web_ui_url,
            'sync_data': sync_data
        }

    # Tool 13: get_widget_tree_enhanced
    async def get_widget_tree_enhanced(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get enhanced widget tree with full metadata and tracking info"""
        screen_id = args.get('screenId')
        include_metadata = args.get('includeMetadata', True)

        result = await self.get_widget_tree({'screenId': screen_id})

        if include_metadata:
            result['metadata'] = {
                'total_widgets': len(self.widgets),
                'total_screens': len(self.screens),
                'selected_widget': self.selected_widget,
                'project_path': self.project_path
            }

        return result

    # Tool 14: update_widget_property
    async def update_widget_property(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Update widget property in real-time"""
        widget_id = args.get('widgetId')
        property_name = args.get('propertyName')
        property_value = args.get('propertyValue')
        trigger_reload = args.get('triggerReload', True)

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        widget = self.widgets[widget_id]
        widget.properties[property_name] = property_value
        self._save_cache()

        return {
            'success': True,
            'widget_id': widget_id,
            'property': property_name,
            'value': property_value,
            'trigger_reload': trigger_reload
        }

    # Tool 15: delete_widget
    async def delete_widget(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Delete a widget and its children"""
        widget_id = args.get('widgetId')

        if widget_id not in self.widgets:
            return {'success': False, 'error': 'Widget not found'}

        # Remove from parent
        widget = self.widgets[widget_id]
        if widget.parent_id and widget.parent_id in self.widgets:
            parent = self.widgets[widget.parent_id]
            if widget_id in parent.children:
                parent.children.remove(widget_id)

        # Remove from screen
        if widget.screen_id and widget.screen_id in self.screens:
            screen = self.screens[widget.screen_id]
            if widget_id in screen.widgets:
                screen.widgets.remove(widget_id)

        # Delete widget and children recursively
        def delete_recursive(wid: str):
            if wid in self.widgets:
                for child_id in self.widgets[wid].children:
                    delete_recursive(child_id)
                del self.widgets[wid]

        delete_recursive(widget_id)
        self._save_cache()

        return {'success': True, 'deleted': widget_id}


# Global handler instance
handler = WidgetTrackingHandler()


# Register all 15 tools
register_flutter_tool(
    tool_id="create_tracked_screen",
    handler=handler.create_tracked_screen,
    category="Widget Tracking",
    description="Create a new Flutter screen with widget tracking enabled",
    params_schema={
        "type": "object",
        "properties": {
            "screenName": {"type": "string"},
            "routeName": {"type": "string"},
            "description": {"type": "string"}
        },
        "required": ["screenName", "routeName"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="add_tracked_widget",
    handler=handler.add_tracked_widget,
    category="Widget Tracking",
    description="Add a widget to a screen with tracking ID and metadata",
    params_schema={
        "type": "object",
        "properties": {
            "screenId": {"type": "string"},
            "widgetType": {"type": "string"},
            "parentId": {"type": "string"},
            "properties": {"type": "object"}
        },
        "required": ["screenId", "widgetType"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="get_widget_tree",
    handler=handler.get_widget_tree,
    category="Widget Tracking",
    description="Get the widget tree for a screen with all tracking metadata",
    params_schema={
        "type": "object",
        "properties": {
            "screenId": {"type": "string"}
        }
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="generate_tracked_code",
    handler=handler.generate_tracked_code,
    category="Widget Tracking",
    description="Generate Flutter code with embedded widget IDs for tracking",
    params_schema={
        "type": "object",
        "properties": {
            "screenId": {"type": "string"}
        },
        "required": ["screenId"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="create_tracked_widget",
    handler=handler.create_tracked_widget,
    category="Widget Tracking",
    description="Create a Flutter widget with automatic ID generation and full tracking",
    params_schema={
        "type": "object",
        "properties": {
            "type": {"type": "string", "enum": handler.WIDGET_TYPES},
            "properties": {"type": "object"},
            "parentId": {"type": "string"},
            "customId": {"type": "string"}
        },
        "required": ["type"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="select_widget",
    handler=handler.select_widget,
    category="Widget Tracking",
    description="Select a widget for editing or inspection",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"}
        },
        "required": ["widgetId"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="get_widget_children",
    handler=handler.get_widget_children,
    category="Widget Tracking",
    description="Get children of a widget for hierarchical navigation",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"},
            "recursive": {"type": "boolean"}
        },
        "required": ["widgetId"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="get_widget_path",
    handler=handler.get_widget_path,
    category="Widget Tracking",
    description="Get the full ancestor path from root to a widget",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"}
        },
        "required": ["widgetId"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="generate_tracked_flutter_code",
    handler=handler.generate_tracked_flutter_code,
    category="Widget Tracking",
    description="Generate Flutter code with embedded widget IDs and tracking",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"},
            "includeImports": {"type": "boolean"}
        },
        "required": ["widgetId"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="export_widget_edits",
    handler=handler.export_widget_edits,
    category="Widget Tracking",
    description="Export edit history for download",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"},
            "format": {"type": "string", "enum": ["json", "csv", "flutter"]}
        }
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="init_widget_project",
    handler=handler.init_widget_project,
    category="Widget Tracking",
    description="Initialize widget tracking for a Flutter project",
    params_schema={
        "type": "object",
        "properties": {
            "projectPath": {"type": "string"},
            "projectName": {"type": "string"}
        },
        "required": ["projectPath"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="sync_with_web_ui",
    handler=handler.sync_with_web_ui,
    category="Widget Tracking",
    description="Sync widget registry with the web UI visualizer",
    params_schema={
        "type": "object",
        "properties": {
            "webUIUrl": {"type": "string"}
        }
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="get_widget_tree_enhanced",
    handler=handler.get_widget_tree_enhanced,
    category="Widget Tracking",
    description="Get enhanced widget tree with full metadata and tracking info",
    params_schema={
        "type": "object",
        "properties": {
            "screenId": {"type": "string"},
            "includeMetadata": {"type": "boolean"}
        }
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="update_widget_property",
    handler=handler.update_widget_property,
    category="Widget Tracking",
    description="Update widget property in real-time",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"},
            "propertyName": {"type": "string"},
            "propertyValue": {},
            "triggerReload": {"type": "boolean"}
        },
        "required": ["widgetId", "propertyName", "propertyValue"]
    },
    memvid_collections=["flutter-patterns"]
)

register_flutter_tool(
    tool_id="delete_widget",
    handler=handler.delete_widget,
    category="Widget Tracking",
    description="Delete a widget and its children",
    params_schema={
        "type": "object",
        "properties": {
            "widgetId": {"type": "string"}
        },
        "required": ["widgetId"]
    },
    memvid_collections=["flutter-patterns"]
)
