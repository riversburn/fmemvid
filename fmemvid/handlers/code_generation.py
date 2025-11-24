"""
Code Generation Handlers

Implements:
- generate_flutter_widget: Generate Flutter widgets with customizable properties
- generate_bloc_pattern: Generate BLoC pattern with events, states, and bloc logic
- generate_api_client: Generate API client with Dio or HTTP
"""

import json
import subprocess
from typing import Dict, Any, List, Optional
from pathlib import Path
from datetime import datetime
from jinja2 import Template

from fmemvid.memvid_integration import register_flutter_tool


class CodeGenerationHandler:
    """Handler for code generation tools"""

    def __init__(self):
        self.memvid_cli = Path("/Users/kckc/Desktop/fmemvid/memvid") / "bin" / "memvid"

    def _search_memvid(self, query: str, collection: str = "flutter-patterns", top_k: int = 1) -> Optional[str]:
        """Search Memvid for inspiration"""
        try:
            if not self.memvid_cli.exists():
                return None

            result = subprocess.run(
                [str(self.memvid_cli), "query", collection, query, "--top-k", str(top_k)],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                data = json.loads(result.stdout)
                if data.get("results"):
                    return data["results"][0]
        except Exception as e:
            print(f"Memvid search error: {e}")

        return None

    async def generate_flutter_widget(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a Flutter widget with customizable properties"""
        name = args.get("name", "CustomWidget")
        widget_type = args.get("type", "stateless")
        props = args.get("props", [])
        include_animation = args.get("includeAnimation", False)

        # Search Memvid for similar widgets
        inspiration = self._search_memvid(f"{name} widget {widget_type}")

        # Generate widget code
        code_parts = []

        # Imports
        imports = ["import 'package:flutter/material.dart';"]
        if include_animation:
            imports.append("import 'package:flutter/animation.dart';")

        code_parts.append("\n".join(imports))
        code_parts.append("")

        # Generate props class if needed
        if props:
            code_parts.append(f"class {name}Props {{")
            for prop in props:
                prop_type = prop.get("type", "dynamic")
                prop_name = prop.get("name", "value")
                prop_required = prop.get("required", False)

                if prop_required:
                    code_parts.append(f"  final {prop_type} {prop_name};")
                else:
                    code_parts.append(f"  final {prop_type}? {prop_name};")

            # Constructor
            code_parts.append("")
            code_parts.append(f"  const {name}Props({{")
            for prop in props:
                prop_name = prop.get("name", "value")
                prop_required = prop.get("required", False)
                if prop_required:
                    code_parts.append(f"    required this.{prop_name},")
                else:
                    code_parts.append(f"    this.{prop_name},")
            code_parts.append("  });")
            code_parts.append("}")
            code_parts.append("")

        # Generate widget class
        if widget_type == "stateless":
            code_parts.append(f"class {name} extends StatelessWidget {{")

            # Add props
            if props:
                code_parts.append(f"  final {name}Props props;")
                code_parts.append("")
                code_parts.append(f"  const {name}({{")
                code_parts.append("    super.key,")
                code_parts.append("    required this.props,")
                code_parts.append("  });")
            else:
                code_parts.append(f"  const {name}({{super.key}});")

            code_parts.append("")
            code_parts.append("  @override")
            code_parts.append("  Widget build(BuildContext context) {")
            code_parts.append("    return Container(")
            code_parts.append("      padding: const EdgeInsets.all(16),")
            code_parts.append("      decoration: BoxDecoration(")
            code_parts.append("        color: Theme.of(context).primaryColor,")
            code_parts.append("        borderRadius: BorderRadius.circular(8),")
            code_parts.append("      ),")
            code_parts.append("      child: const Text(")
            code_parts.append(f"        '{name}',")
            code_parts.append("        style: TextStyle(color: Colors.white),")
            code_parts.append("      ),")
            code_parts.append("    );")
            code_parts.append("  }")
            code_parts.append("}")

        elif widget_type == "stateful":
            # Stateful widget
            code_parts.append(f"class {name} extends StatefulWidget {{")

            if props:
                code_parts.append(f"  final {name}Props props;")
                code_parts.append("")
                code_parts.append(f"  const {name}({{")
                code_parts.append("    super.key,")
                code_parts.append("    required this.props,")
                code_parts.append("  });")
            else:
                code_parts.append(f"  const {name}({{super.key}});")

            code_parts.append("")
            code_parts.append("  @override")
            code_parts.append(f"  State<{name}> createState() => _{name}State();")
            code_parts.append("}")
            code_parts.append("")

            # State class
            code_parts.append(f"class _{name}State extends State<{name}>")

            if include_animation:
                code_parts.append("    with SingleTickerProviderStateMixin {")
                code_parts.append("  late AnimationController _controller;")
                code_parts.append("  late Animation<double> _animation;")
                code_parts.append("")
                code_parts.append("  @override")
                code_parts.append("  void initState() {")
                code_parts.append("    super.initState();")
                code_parts.append("    _controller = AnimationController(")
                code_parts.append("      duration: const Duration(milliseconds: 300),")
                code_parts.append("      vsync: this,")
                code_parts.append("    );")
                code_parts.append("    _animation = CurvedAnimation(")
                code_parts.append("      parent: _controller,")
                code_parts.append("      curve: Curves.easeInOut,")
                code_parts.append("    );")
                code_parts.append("    _controller.forward();")
                code_parts.append("  }")
                code_parts.append("")
                code_parts.append("  @override")
                code_parts.append("  void dispose() {")
                code_parts.append("    _controller.dispose();")
                code_parts.append("    super.dispose();")
                code_parts.append("  }")
            else:
                code_parts.append(" {")

            code_parts.append("")
            code_parts.append("  @override")
            code_parts.append("  Widget build(BuildContext context) {")

            if include_animation:
                code_parts.append("    return FadeTransition(")
                code_parts.append("      opacity: _animation,")
                code_parts.append("      child: Container(")
            else:
                code_parts.append("    return Container(")

            code_parts.append("      padding: const EdgeInsets.all(16),")
            code_parts.append("      decoration: BoxDecoration(")
            code_parts.append("        color: Theme.of(context).primaryColor,")
            code_parts.append("        borderRadius: BorderRadius.circular(8),")
            code_parts.append("      ),")
            code_parts.append("      child: Column(")
            code_parts.append("        children: [")
            code_parts.append(f"          Text(")
            code_parts.append(f"            '{name}',")
            code_parts.append("            style: const TextStyle(")
            code_parts.append("              color: Colors.white,")
            code_parts.append("              fontSize: 18,")
            code_parts.append("            ),")
            code_parts.append("          ),")

            # Add prop display if available
            if props:
                code_parts.append("          const SizedBox(height: 8),")
                for prop in props[:2]:  # Show first 2 props as example
                    prop_name = prop.get("name", "value")
                    code_parts.append(f"          if (widget.props.{prop_name} != null)")
                    code_parts.append(f"            Text(")
                    code_parts.append(f"              '{prop_name}: ${{widget.props.{prop_name}}}',")
                    code_parts.append("              style: const TextStyle(color: Colors.white70),")
                    code_parts.append("            ),")

            code_parts.append("        ],")
            code_parts.append("      ),")

            if include_animation:
                code_parts.append("    );")

            code_parts.append("    );")
            code_parts.append("  }")
            code_parts.append("}")

        elif widget_type == "hook":
            # Hook widget (requires flutter_hooks)
            imports.append("import 'package:flutter_hooks/flutter_hooks.dart';")
            code_parts[0] = "\n".join(imports)  # Update imports

            code_parts.append(f"class {name} extends HookWidget {{")

            if props:
                code_parts.append(f"  final {name}Props props;")
                code_parts.append("")
                code_parts.append(f"  const {name}({{")
                code_parts.append("    super.key,")
                code_parts.append("    required this.props,")
                code_parts.append("  });")
            else:
                code_parts.append(f"  const {name}({{super.key}});")

            code_parts.append("")
            code_parts.append("  @override")
            code_parts.append("  Widget build(BuildContext context) {")
            code_parts.append("    final counter = useState(0);")
            code_parts.append("    final isVisible = useState(true);")
            code_parts.append("")
            code_parts.append("    return Container(")
            code_parts.append("      padding: const EdgeInsets.all(16),")
            code_parts.append("      decoration: BoxDecoration(")
            code_parts.append("        color: Theme.of(context).primaryColor,")
            code_parts.append("        borderRadius: BorderRadius.circular(8),")
            code_parts.append("      ),")
            code_parts.append("      child: Column(")
            code_parts.append("        children: [")
            code_parts.append(f"          Text(")
            code_parts.append(f"            '{name}',")
            code_parts.append("            style: const TextStyle(")
            code_parts.append("              color: Colors.white,")
            code_parts.append("              fontSize: 18,")
            code_parts.append("            ),")
            code_parts.append("          ),")
            code_parts.append("          Text(")
            code_parts.append("            'Count: ${counter.value}',")
            code_parts.append("            style: const TextStyle(color: Colors.white70),")
            code_parts.append("          ),")
            code_parts.append("          ElevatedButton(")
            code_parts.append("            onPressed: () => counter.value++,")
            code_parts.append("            child: const Text('Increment'),")
            code_parts.append("          ),")
            code_parts.append("        ],")
            code_parts.append("      ),")
            code_parts.append("    );")
            code_parts.append("  }")
            code_parts.append("}")

        code = "\n".join(code_parts)

        # Add inspiration comment if found
        if inspiration:
            code = f"// INSPIRATION FOUND from Memvid:\n// {inspiration[:200]}...\n\n{code}"

        return {
            "success": True,
            "code": code,
            "widget_name": name,
            "widget_type": widget_type,
            "props_count": len(props),
            "includes_animation": include_animation,
            "inspiration_found": bool(inspiration)
        }

    async def generate_bloc_pattern(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate BLoC pattern with events, states, and bloc logic"""
        feature_name = args.get("featureName", "Feature")
        events = args.get("events", ["Load", "Refresh"])
        states = args.get("states", ["Initial", "Loading", "Loaded", "Error"])
        use_cubit = args.get("useCubit", False)

        # Search Memvid for BLoC patterns
        inspiration = self._search_memvid(f"BLoC pattern {feature_name}")

        files = {}

        # Generate event file
        event_code = [
            "import 'package:equatable/equatable.dart';",
            "",
            f"abstract class {feature_name}Event extends Equatable {{",
            f"  const {feature_name}Event();",
            "",
            "  @override",
            "  List<Object?> get props => [];",
            "}",
            ""
        ]

        for event in events:
            event_code.append(f"class {event}{feature_name}Event extends {feature_name}Event {{")

            # Add common parameters based on event type
            if event.lower() in ["load", "fetch", "get"]:
                event_code.append("  final String? id;")
                event_code.append(f"  const {event}{feature_name}Event({{this.id}});")
                event_code.append("  @override")
                event_code.append("  List<Object?> get props => [id];")
            elif event.lower() in ["update", "save", "create"]:
                event_code.append("  final Map<String, dynamic> data;")
                event_code.append(f"  const {event}{feature_name}Event({{required this.data}});")
                event_code.append("  @override")
                event_code.append("  List<Object?> get props => [data];")
            else:
                event_code.append(f"  const {event}{feature_name}Event();")

            event_code.append("}")
            event_code.append("")

        files[f"{feature_name.lower()}_event.dart"] = "\n".join(event_code)

        # Generate state file
        state_code = [
            "import 'package:equatable/equatable.dart';",
            "",
            f"abstract class {feature_name}State extends Equatable {{",
            f"  const {feature_name}State();",
            "",
            "  @override",
            "  List<Object?> get props => [];",
            "}",
            ""
        ]

        for state in states:
            state_code.append(f"class {feature_name}{state}State extends {feature_name}State {{")

            # Add common properties based on state type
            if state.lower() in ["loaded", "success"]:
                state_code.append("  final dynamic data;")
                state_code.append(f"  const {feature_name}{state}State({{required this.data}});")
                state_code.append("  @override")
                state_code.append("  List<Object?> get props => [data];")
            elif state.lower() in ["error", "failure"]:
                state_code.append("  final String message;")
                state_code.append(f"  const {feature_name}{state}State({{required this.message}});")
                state_code.append("  @override")
                state_code.append("  List<Object?> get props => [message];")
            elif state.lower() == "loading":
                state_code.append("  final double? progress;")
                state_code.append(f"  const {feature_name}{state}State({{this.progress}});")
                state_code.append("  @override")
                state_code.append("  List<Object?> get props => [progress];")
            else:
                state_code.append(f"  const {feature_name}{state}State();")

            state_code.append("}")
            state_code.append("")

        files[f"{feature_name.lower()}_state.dart"] = "\n".join(state_code)

        # Generate BLoC or Cubit file
        if use_cubit:
            # Generate Cubit
            cubit_code = [
                "import 'package:flutter_bloc/flutter_bloc.dart';",
                f"import '{feature_name.lower()}_state.dart';",
                "",
                f"class {feature_name}Cubit extends Cubit<{feature_name}State> {{",
                f"  {feature_name}Cubit() : super(const {feature_name}InitialState());",
                ""
            ]

            # Add methods for each event-like action
            for event in events:
                method_name = event[0].lower() + event[1:]
                cubit_code.append(f"  Future<void> {method_name}() async {{")

                if event.lower() in ["load", "fetch", "get"]:
                    cubit_code.append(f"    emit(const {feature_name}LoadingState());")
                    cubit_code.append("    try {")
                    cubit_code.append("      // TODO: Implement data fetching")
                    cubit_code.append("      await Future.delayed(const Duration(seconds: 1));")
                    cubit_code.append("      final data = {}; // Replace with actual data")
                    cubit_code.append(f"      emit({feature_name}LoadedState(data: data));")
                    cubit_code.append("    } catch (e) {")
                    cubit_code.append(f"      emit({feature_name}ErrorState(message: e.toString()));")
                    cubit_code.append("    }")
                else:
                    cubit_code.append("    // TODO: Implement logic")
                    cubit_code.append(f"    emit(const {feature_name}LoadingState());")

                cubit_code.append("  }")
                cubit_code.append("")

            cubit_code.append("}")

            files[f"{feature_name.lower()}_cubit.dart"] = "\n".join(cubit_code)

        else:
            # Generate BLoC
            bloc_code = [
                "import 'package:flutter_bloc/flutter_bloc.dart';",
                f"import '{feature_name.lower()}_event.dart';",
                f"import '{feature_name.lower()}_state.dart';",
                "",
                f"class {feature_name}Bloc extends Bloc<{feature_name}Event, {feature_name}State> {{",
                f"  {feature_name}Bloc() : super(const {feature_name}InitialState()) {{",
            ]

            # Register event handlers
            for event in events:
                bloc_code.append(f"    on<{event}{feature_name}Event>(_on{event});")

            bloc_code.append("  }")
            bloc_code.append("")

            # Generate event handlers
            for event in events:
                bloc_code.append(f"  Future<void> _on{event}(")
                bloc_code.append(f"    {event}{feature_name}Event event,")
                bloc_code.append(f"    Emitter<{feature_name}State> emit,")
                bloc_code.append("  ) async {")

                if event.lower() in ["load", "fetch", "get"]:
                    bloc_code.append(f"    emit(const {feature_name}LoadingState());")
                    bloc_code.append("    try {")
                    bloc_code.append("      // TODO: Implement data fetching")
                    bloc_code.append("      await Future.delayed(const Duration(seconds: 1));")
                    bloc_code.append("      final data = {}; // Replace with actual data")
                    bloc_code.append(f"      emit({feature_name}LoadedState(data: data));")
                    bloc_code.append("    } catch (e) {")
                    bloc_code.append(f"      emit({feature_name}ErrorState(message: e.toString()));")
                    bloc_code.append("    }")
                else:
                    bloc_code.append("    // TODO: Implement logic")
                    bloc_code.append(f"    emit(const {feature_name}LoadingState());")

                bloc_code.append("  }")
                bloc_code.append("")

            bloc_code.append("}")

            files[f"{feature_name.lower()}_bloc.dart"] = "\n".join(bloc_code)

        # Add inspiration comment if found
        if inspiration:
            for filename in files:
                files[filename] = f"// INSPIRATION FOUND from Memvid:\n// {inspiration[:200]}...\n\n{files[filename]}"

        return {
            "success": True,
            "files": files,
            "feature_name": feature_name,
            "pattern_type": "cubit" if use_cubit else "bloc",
            "events_count": len(events),
            "states_count": len(states),
            "inspiration_found": bool(inspiration)
        }

    async def generate_api_client(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate API client with Dio or HTTP"""
        base_url = args.get("baseUrl", "https://api.example.com")
        endpoints = args.get("endpoints", [])
        use_interceptors = args.get("useInterceptors", False)
        auth_type = args.get("authType", "none")

        # Search Memvid for API client patterns
        inspiration = self._search_memvid(f"Dio API client {auth_type}")

        code_parts = [
            "import 'package:dio/dio.dart';",
            "import 'dart:convert';",
            ""
        ]

        # Add auth imports if needed
        if auth_type != "none":
            code_parts.append("import 'package:shared_preferences/shared_preferences.dart';")
            code_parts.append("")

        # Generate API client class
        code_parts.append("class ApiClient {")
        code_parts.append("  late final Dio _dio;")
        code_parts.append(f'  static const String baseUrl = "{base_url}";')
        code_parts.append("")

        # Constructor
        code_parts.append("  ApiClient() {")
        code_parts.append("    _dio = Dio(BaseOptions(")
        code_parts.append("      baseUrl: baseUrl,")
        code_parts.append("      connectTimeout: const Duration(seconds: 30),")
        code_parts.append("      receiveTimeout: const Duration(seconds: 30),")
        code_parts.append("      headers: {")
        code_parts.append("        'Content-Type': 'application/json',")
        code_parts.append("        'Accept': 'application/json',")
        code_parts.append("      },")
        code_parts.append("    ));")

        if use_interceptors:
            code_parts.append("")
            code_parts.append("    _setupInterceptors();")

        code_parts.append("  }")
        code_parts.append("")

        # Setup interceptors
        if use_interceptors:
            code_parts.append("  void _setupInterceptors() {")
            code_parts.append("    _dio.interceptors.add(")
            code_parts.append("      InterceptorsWrapper(")
            code_parts.append("        onRequest: (options, handler) async {")

            if auth_type == "bearer":
                code_parts.append("          // Add bearer token")
                code_parts.append("          final prefs = await SharedPreferences.getInstance();")
                code_parts.append("          final token = prefs.getString('auth_token');")
                code_parts.append("          if (token != null) {")
                code_parts.append("            options.headers['Authorization'] = 'Bearer $token';")
                code_parts.append("          }")
            elif auth_type == "basic":
                code_parts.append("          // Add basic auth")
                code_parts.append("          final prefs = await SharedPreferences.getInstance();")
                code_parts.append("          final username = prefs.getString('username');")
                code_parts.append("          final password = prefs.getString('password');")
                code_parts.append("          if (username != null && password != null) {")
                code_parts.append("            final credentials = base64Encode(utf8.encode('$username:$password'));")
                code_parts.append("            options.headers['Authorization'] = 'Basic $credentials';")
                code_parts.append("          }")

            code_parts.append("          handler.next(options);")
            code_parts.append("        },")
            code_parts.append("        onResponse: (response, handler) {")
            code_parts.append("          // Log response")
            code_parts.append("          print('Response: ${response.statusCode} ${response.data}');")
            code_parts.append("          handler.next(response);")
            code_parts.append("        },")
            code_parts.append("        onError: (error, handler) {")
            code_parts.append("          // Handle errors")
            code_parts.append("          print('Error: ${error.message}');")
            code_parts.append("          handler.next(error);")
            code_parts.append("        },")
            code_parts.append("      ),")
            code_parts.append("    );")
            code_parts.append("  }")
            code_parts.append("")

        # Generate endpoint methods
        for endpoint in endpoints:
            method = endpoint.get("method", "GET").upper()
            path = endpoint.get("path", "/")
            name = endpoint.get("name", "request")
            has_body = method in ["POST", "PUT", "PATCH"]
            has_path_params = "{" in path

            # Method signature
            params = []
            if has_path_params:
                # Extract path parameters
                import re
                path_params = re.findall(r'{(\w+)}', path)
                for param in path_params:
                    params.append(f"required String {param}")

            if has_body:
                params.append("required Map<String, dynamic> data")

            params.append("Map<String, dynamic>? queryParams")

            param_str = ", ".join([f"{{{p}}}" for p in params]) if params else ""

            code_parts.append(f"  Future<Response> {name}({param_str}) async {{")

            # Build path with parameters
            if has_path_params:
                code_parts.append(f'    final path = "{path}"')
                for param in re.findall(r'{(\w+)}', path):
                    code_parts.append(f'        .replaceAll("{{{param}}}", {param});')
            else:
                code_parts.append(f'    const path = "{path}";')

            code_parts.append("")
            code_parts.append("    try {")

            # Make request based on method
            if method == "GET":
                code_parts.append("      final response = await _dio.get(")
                code_parts.append("        path,")
                code_parts.append("        queryParameters: queryParams,")
                code_parts.append("      );")
            elif method == "POST":
                code_parts.append("      final response = await _dio.post(")
                code_parts.append("        path,")
                code_parts.append("        data: data,")
                code_parts.append("        queryParameters: queryParams,")
                code_parts.append("      );")
            elif method == "PUT":
                code_parts.append("      final response = await _dio.put(")
                code_parts.append("        path,")
                code_parts.append("        data: data,")
                code_parts.append("        queryParameters: queryParams,")
                code_parts.append("      );")
            elif method == "PATCH":
                code_parts.append("      final response = await _dio.patch(")
                code_parts.append("        path,")
                code_parts.append("        data: data,")
                code_parts.append("        queryParameters: queryParams,")
                code_parts.append("      );")
            elif method == "DELETE":
                code_parts.append("      final response = await _dio.delete(")
                code_parts.append("        path,")
                code_parts.append("        queryParameters: queryParams,")
                code_parts.append("      );")

            code_parts.append("      return response;")
            code_parts.append("    } on DioException catch (e) {")
            code_parts.append("      // Handle Dio errors")
            code_parts.append("      throw _handleError(e);")
            code_parts.append("    }")
            code_parts.append("  }")
            code_parts.append("")

        # Error handling method
        code_parts.append("  Exception _handleError(DioException error) {")
        code_parts.append("    switch (error.type) {")
        code_parts.append("      case DioExceptionType.connectionTimeout:")
        code_parts.append("      case DioExceptionType.sendTimeout:")
        code_parts.append("      case DioExceptionType.receiveTimeout:")
        code_parts.append("        return Exception('Connection timeout');")
        code_parts.append("      case DioExceptionType.badResponse:")
        code_parts.append("        final statusCode = error.response?.statusCode;")
        code_parts.append("        final data = error.response?.data;")
        code_parts.append("        return Exception('Error $statusCode: ${data?['message'] ?? 'Unknown error'}');")
        code_parts.append("      case DioExceptionType.cancel:")
        code_parts.append("        return Exception('Request cancelled');")
        code_parts.append("      default:")
        code_parts.append("        return Exception('Network error: ${error.message}');")
        code_parts.append("    }")
        code_parts.append("  }")

        code_parts.append("}")

        code = "\n".join(code_parts)

        # Add inspiration comment if found
        if inspiration:
            code = f"// INSPIRATION FOUND from Memvid:\n// {inspiration[:200]}...\n\n{code}"

        return {
            "success": True,
            "code": code,
            "base_url": base_url,
            "endpoints_count": len(endpoints),
            "has_interceptors": use_interceptors,
            "auth_type": auth_type,
            "inspiration_found": bool(inspiration)
        }


# Create handler instance
handler = CodeGenerationHandler()

# Register tools with QR codes
register_flutter_tool(
    tool_id="generate_flutter_widget",
    handler=handler.generate_flutter_widget,
    category="Code Generation",
    description="Generate Flutter widget with customizable properties",
    params_schema={
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Widget name"},
            "type": {"type": "string", "enum": ["stateless", "stateful", "hook"], "description": "Widget type"},
            "props": {"type": "array", "items": {"type": "object"}, "description": "Widget properties"},
            "includeAnimation": {"type": "boolean", "description": "Include animations"}
        },
        "required": ["name", "type"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="generate_bloc_pattern",
    handler=handler.generate_bloc_pattern,
    category="Code Generation",
    description="Generate BLoC pattern with events, states, and bloc logic",
    params_schema={
        "type": "object",
        "properties": {
            "featureName": {"type": "string", "description": "Feature name for BLoC"},
            "events": {"type": "array", "items": {"type": "string"}, "description": "Event names"},
            "states": {"type": "array", "items": {"type": "string"}, "description": "State names"},
            "useCubit": {"type": "boolean", "description": "Use Cubit instead of BLoC"}
        },
        "required": ["featureName"]
    },
    memvid_collections=["flutter-patterns", "flutter-packages"]
)

register_flutter_tool(
    tool_id="generate_api_client",
    handler=handler.generate_api_client,
    category="Code Generation",
    description="Generate API client with Dio or HTTP",
    params_schema={
        "type": "object",
        "properties": {
            "baseUrl": {"type": "string", "description": "API base URL"},
            "endpoints": {"type": "array", "items": {"type": "object"}, "description": "API endpoints"},
            "useInterceptors": {"type": "boolean", "description": "Include interceptors"},
            "authType": {"type": "string", "enum": ["none", "bearer", "basic", "oauth2"]}
        },
        "required": ["baseUrl", "endpoints"]
    },
    memvid_collections=["flutter-patterns", "flutter-packages"]
)