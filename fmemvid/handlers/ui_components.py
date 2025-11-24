"""
UI Components Handler for fmemvid
1 tool for generating reusable UI components
"""

from typing import Dict, Any, List
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class UIComponentsHandler:
    """Handler for UI component generation"""

    async def generate_ui_component(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate reusable UI component"""
        component_type = args.get('componentType', 'button')
        name = args.get('name', 'CustomComponent')
        custom_props = args.get('customProperties', {})
        include_tests = args.get('includeTests', True)

        generators = {
            'button': self._generate_button,
            'card': self._generate_card,
            'list': self._generate_list,
            'form': self._generate_form,
            'dialog': self._generate_dialog,
            'navbar': self._generate_navbar,
            'drawer': self._generate_drawer,
        }

        generator = generators.get(component_type, self._generate_button)
        code = generator(name, custom_props)

        test_code = None
        if include_tests:
            test_code = self._generate_test(name, component_type)

        return {
            'success': True,
            'code': code,
            'test_code': test_code,
            'component_type': component_type,
            'name': name
        }

    def _generate_button(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatelessWidget {{
  final String label;
  final VoidCallback? onPressed;
  final bool isLoading;
  final Color? backgroundColor;
  final Color? textColor;

  const {name}({{
    super.key,
    required this.label,
    this.onPressed,
    this.isLoading = false,
    this.backgroundColor,
    this.textColor,
  }});

  @override
  Widget build(BuildContext context) {{
    return ElevatedButton(
      onPressed: isLoading ? null : onPressed,
      style: ElevatedButton.styleFrom(
        backgroundColor: backgroundColor ?? Theme.of(context).primaryColor,
        foregroundColor: textColor ?? Colors.white,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(8),
        ),
      ),
      child: isLoading
          ? const SizedBox(
              width: 20,
              height: 20,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
              ),
            )
          : Text(label),
    );
  }}
}}
'''

    def _generate_card(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatelessWidget {{
  final Widget? child;
  final String? title;
  final String? subtitle;
  final Widget? leading;
  final Widget? trailing;
  final VoidCallback? onTap;
  final double elevation;
  final EdgeInsets padding;

  const {name}({{
    super.key,
    this.child,
    this.title,
    this.subtitle,
    this.leading,
    this.trailing,
    this.onTap,
    this.elevation = 2,
    this.padding = const EdgeInsets.all(16),
  }});

  @override
  Widget build(BuildContext context) {{
    return Card(
      elevation: elevation,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: padding,
          child: child ?? _buildDefaultContent(),
        ),
      ),
    );
  }}

  Widget _buildDefaultContent() {{
    return Row(
      children: [
        if (leading != null) ...[leading!, const SizedBox(width: 16)],
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              if (title != null)
                Text(
                  title!,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              if (subtitle != null) ...[
                const SizedBox(height: 4),
                Text(
                  subtitle!,
                  style: TextStyle(
                    fontSize: 14,
                    color: Colors.grey[600],
                  ),
                ),
              ],
            ],
          ),
        ),
        if (trailing != null) trailing!,
      ],
    );
  }}
}}
'''

    def _generate_list(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name}<T> extends StatelessWidget {{
  final List<T> items;
  final Widget Function(BuildContext context, T item, int index) itemBuilder;
  final Widget? emptyWidget;
  final bool isLoading;
  final Future<void> Function()? onRefresh;
  final ScrollController? scrollController;

  const {name}({{
    super.key,
    required this.items,
    required this.itemBuilder,
    this.emptyWidget,
    this.isLoading = false,
    this.onRefresh,
    this.scrollController,
  }});

  @override
  Widget build(BuildContext context) {{
    if (isLoading) {{
      return const Center(child: CircularProgressIndicator());
    }}

    if (items.isEmpty) {{
      return emptyWidget ?? const Center(
        child: Text('No items found'),
      );
    }}

    final listView = ListView.builder(
      controller: scrollController,
      itemCount: items.length,
      itemBuilder: (context, index) => itemBuilder(context, items[index], index),
    );

    if (onRefresh != null) {{
      return RefreshIndicator(
        onRefresh: onRefresh!,
        child: listView,
      );
    }}

    return listView;
  }}
}}
'''

    def _generate_form(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatefulWidget {{
  final void Function(Map<String, dynamic> values)? onSubmit;
  final String submitLabel;

  const {name}({{
    super.key,
    this.onSubmit,
    this.submitLabel = 'Submit',
  }});

  @override
  State<{name}> createState() => _{name}State();
}}

class _{name}State extends State<{name}> {{
  final _formKey = GlobalKey<FormState>();
  final _values = <String, dynamic>{{}};
  bool _isSubmitting = false;

  void _submit() async {{
    if (_formKey.currentState?.validate() ?? false) {{
      _formKey.currentState?.save();
      setState(() => _isSubmitting = true);

      try {{
        widget.onSubmit?.call(_values);
      }} finally {{
        if (mounted) {{
          setState(() => _isSubmitting = false);
        }}
      }}
    }}
  }}

  @override
  Widget build(BuildContext context) {{
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            decoration: const InputDecoration(
              labelText: 'Field 1',
              border: OutlineInputBorder(),
            ),
            validator: (value) =>
                value?.isEmpty ?? true ? 'Required' : null,
            onSaved: (value) => _values['field1'] = value,
          ),
          const SizedBox(height: 16),
          ElevatedButton(
            onPressed: _isSubmitting ? null : _submit,
            child: _isSubmitting
                ? const CircularProgressIndicator()
                : Text(widget.submitLabel),
          ),
        ],
      ),
    );
  }}
}}
'''

    def _generate_dialog(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatelessWidget {{
  final String title;
  final String? content;
  final Widget? customContent;
  final String confirmLabel;
  final String cancelLabel;
  final VoidCallback? onConfirm;
  final VoidCallback? onCancel;
  final bool isDangerous;

  const {name}({{
    super.key,
    required this.title,
    this.content,
    this.customContent,
    this.confirmLabel = 'Confirm',
    this.cancelLabel = 'Cancel',
    this.onConfirm,
    this.onCancel,
    this.isDangerous = false,
  }});

  static Future<bool?> show(BuildContext context, {{
    required String title,
    String? content,
    Widget? customContent,
    String confirmLabel = 'Confirm',
    String cancelLabel = 'Cancel',
    bool isDangerous = false,
  }}) {{
    return showDialog<bool>(
      context: context,
      builder: (context) => {name}(
        title: title,
        content: content,
        customContent: customContent,
        confirmLabel: confirmLabel,
        cancelLabel: cancelLabel,
        isDangerous: isDangerous,
        onConfirm: () => Navigator.of(context).pop(true),
        onCancel: () => Navigator.of(context).pop(false),
      ),
    );
  }}

  @override
  Widget build(BuildContext context) {{
    return AlertDialog(
      title: Text(title),
      content: customContent ?? (content != null ? Text(content!) : null),
      actions: [
        TextButton(
          onPressed: onCancel ?? () => Navigator.of(context).pop(false),
          child: Text(cancelLabel),
        ),
        ElevatedButton(
          onPressed: onConfirm,
          style: isDangerous
              ? ElevatedButton.styleFrom(backgroundColor: Colors.red)
              : null,
          child: Text(confirmLabel),
        ),
      ],
    );
  }}
}}
'''

    def _generate_navbar(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatelessWidget {{
  final int currentIndex;
  final ValueChanged<int> onTap;
  final List<NavItem> items;

  const {name}({{
    super.key,
    required this.currentIndex,
    required this.onTap,
    required this.items,
  }});

  @override
  Widget build(BuildContext context) {{
    return BottomNavigationBar(
      currentIndex: currentIndex,
      onTap: onTap,
      type: BottomNavigationBarType.fixed,
      items: items
          .map((item) => BottomNavigationBarItem(
                icon: Icon(item.icon),
                activeIcon: Icon(item.activeIcon ?? item.icon),
                label: item.label,
              ))
          .toList(),
    );
  }}
}}

class NavItem {{
  final IconData icon;
  final IconData? activeIcon;
  final String label;

  const NavItem({{
    required this.icon,
    this.activeIcon,
    required this.label,
  }});
}}
'''

    def _generate_drawer(self, name: str, props: Dict) -> str:
        return f'''import 'package:flutter/material.dart';

class {name} extends StatelessWidget {{
  final String? headerTitle;
  final String? headerSubtitle;
  final Widget? headerImage;
  final List<DrawerMenuItem> items;
  final VoidCallback? onLogout;

  const {name}({{
    super.key,
    this.headerTitle,
    this.headerSubtitle,
    this.headerImage,
    required this.items,
    this.onLogout,
  }});

  @override
  Widget build(BuildContext context) {{
    return Drawer(
      child: ListView(
        padding: EdgeInsets.zero,
        children: [
          DrawerHeader(
            decoration: BoxDecoration(
              color: Theme.of(context).primaryColor,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                if (headerImage != null) ...[
                  CircleAvatar(radius: 30, child: headerImage),
                  const SizedBox(height: 8),
                ],
                if (headerTitle != null)
                  Text(
                    headerTitle!,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                if (headerSubtitle != null)
                  Text(
                    headerSubtitle!,
                    style: const TextStyle(color: Colors.white70),
                  ),
              ],
            ),
          ),
          ...items.map((item) => ListTile(
                leading: Icon(item.icon),
                title: Text(item.title),
                onTap: item.onTap,
              )),
          if (onLogout != null) ...[
            const Divider(),
            ListTile(
              leading: const Icon(Icons.logout, color: Colors.red),
              title: const Text('Logout', style: TextStyle(color: Colors.red)),
              onTap: onLogout,
            ),
          ],
        ],
      ),
    );
  }}
}}

class DrawerMenuItem {{
  final IconData icon;
  final String title;
  final VoidCallback? onTap;

  const DrawerMenuItem({{
    required this.icon,
    required this.title,
    this.onTap,
  }});
}}
'''

    def _generate_test(self, name: str, component_type: str) -> str:
        return f'''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../lib/widgets/{name.lower()}.dart';

void main() {{
  group('{name} Tests', () {{
    testWidgets('renders correctly', (tester) async {{
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: {name}(),
          ),
        ),
      );

      expect(find.byType({name}), findsOneWidget);
    }});

    testWidgets('handles interactions', (tester) async {{
      bool tapped = false;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: {name}(
              onTap: () => tapped = true,
            ),
          ),
        ),
      );

      // Add specific interaction tests
    }});
  }});
}}
'''


handler = UIComponentsHandler()

register_flutter_tool(
    tool_id="generate_ui_component",
    handler=handler.generate_ui_component,
    category="UI Components",
    description="Generate reusable UI component",
    params_schema={
        "type": "object",
        "properties": {
            "componentType": {"type": "string", "enum": ["button", "card", "list", "form", "dialog", "navbar", "drawer"]},
            "name": {"type": "string"},
            "customProperties": {"type": "object"},
            "includeTests": {"type": "boolean"}
        },
        "required": ["componentType", "name"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)
