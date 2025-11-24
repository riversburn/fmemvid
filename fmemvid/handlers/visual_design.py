"""
Visual Design Handler for fmemvid
2 tools for theme and animation generation
"""

from typing import Dict, Any, List
from datetime import datetime
import logging

from ..memvid_integration import register_flutter_tool

logger = logging.getLogger(__name__)


class VisualDesignHandler:
    """Handler for visual design tools"""

    async def generate_theme(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Generate complete Flutter theme with colors, typography, and components"""
        primary_color = args.get('primaryColor', '#0078D4')
        accent_color = args.get('accentColor', '#FF6B35')
        font_family = args.get('fontFamily', 'Roboto')
        dark_mode = args.get('darkMode', True)
        border_radius = args.get('borderRadius', 8)

        theme_code = f'''import 'package:flutter/material.dart';

class AppTheme {{
  // Colors
  static const Color primaryColor = Color(0xFF{primary_color[1:]});
  static const Color accentColor = Color(0xFF{accent_color[1:]});

  // Border Radius
  static const double borderRadius = {border_radius}.0;
  static final BorderRadius defaultBorderRadius = BorderRadius.circular(borderRadius);

  // Light Theme
  static ThemeData get lightTheme {{
    return ThemeData(
      useMaterial3: true,
      fontFamily: '{font_family}',
      colorScheme: ColorScheme.light(
        primary: primaryColor,
        secondary: accentColor,
        surface: Colors.white,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: primaryColor,
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primaryColor,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: defaultBorderRadius,
          ),
        ),
      ),
      cardTheme: CardTheme(
        elevation: 2,
        shape: RoundedRectangleBorder(
          borderRadius: defaultBorderRadius,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        border: OutlineInputBorder(
          borderRadius: defaultBorderRadius,
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: defaultBorderRadius,
          borderSide: const BorderSide(color: primaryColor, width: 2),
        ),
      ),
    );
  }}
'''
        if dark_mode:
            theme_code += f'''
  // Dark Theme
  static ThemeData get darkTheme {{
    return ThemeData(
      useMaterial3: true,
      fontFamily: '{font_family}',
      colorScheme: ColorScheme.dark(
        primary: primaryColor,
        secondary: accentColor,
        surface: const Color(0xFF1E1E1E),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: Color(0xFF1E1E1E),
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primaryColor,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: defaultBorderRadius,
          ),
        ),
      ),
      cardTheme: CardTheme(
        elevation: 2,
        color: const Color(0xFF2D2D2D),
        shape: RoundedRectangleBorder(
          borderRadius: defaultBorderRadius,
        ),
      ),
    );
  }}
'''
        theme_code += '}\n'

        return {
            'success': True,
            'code': theme_code,
            'primary_color': primary_color,
            'accent_color': accent_color,
            'font_family': font_family,
            'dark_mode': dark_mode
        }

    async def create_animation(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create Flutter animation with timeline and effects"""
        animation_type = args.get('animationType', 'fade')
        duration = args.get('duration', 300)
        curve = args.get('curve', 'easeInOut')
        repeat = args.get('repeat', False)
        reverse = args.get('reverseOnComplete', False)

        animations = {
            'fade': self._generate_fade_animation(duration, curve, repeat, reverse),
            'slide': self._generate_slide_animation(duration, curve, repeat, reverse),
            'scale': self._generate_scale_animation(duration, curve, repeat, reverse),
            'rotation': self._generate_rotation_animation(duration, curve, repeat, reverse),
        }

        code = animations.get(animation_type, animations['fade'])

        return {
            'success': True,
            'code': code,
            'animation_type': animation_type,
            'duration': duration,
            'curve': curve,
            'repeat': repeat,
            'reverse': reverse
        }

    def _generate_fade_animation(self, duration: int, curve: str, repeat: bool, reverse: bool) -> str:
        return f'''import 'package:flutter/material.dart';

class FadeAnimationWidget extends StatefulWidget {{
  final Widget child;

  const FadeAnimationWidget({{super.key, required this.child}});

  @override
  State<FadeAnimationWidget> createState() => _FadeAnimationWidgetState();
}}

class _FadeAnimationWidgetState extends State<FadeAnimationWidget>
    with SingleTickerProviderStateMixin {{
  late AnimationController _controller;
  late Animation<double> _animation;

  @override
  void initState() {{
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: {duration}),
      vsync: this,
    );
    _animation = CurvedAnimation(
      parent: _controller,
      curve: Curves.{curve},
    );
    {"_controller.repeat(reverse: true);" if repeat else "_controller.forward();"}
  }}

  @override
  void dispose() {{
    _controller.dispose();
    super.dispose();
  }}

  @override
  Widget build(BuildContext context) {{
    return FadeTransition(
      opacity: _animation,
      child: widget.child,
    );
  }}
}}
'''

    def _generate_slide_animation(self, duration: int, curve: str, repeat: bool, reverse: bool) -> str:
        return f'''import 'package:flutter/material.dart';

class SlideAnimationWidget extends StatefulWidget {{
  final Widget child;

  const SlideAnimationWidget({{super.key, required this.child}});

  @override
  State<SlideAnimationWidget> createState() => _SlideAnimationWidgetState();
}}

class _SlideAnimationWidgetState extends State<SlideAnimationWidget>
    with SingleTickerProviderStateMixin {{
  late AnimationController _controller;
  late Animation<Offset> _animation;

  @override
  void initState() {{
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: {duration}),
      vsync: this,
    );
    _animation = Tween<Offset>(
      begin: const Offset(-1, 0),
      end: Offset.zero,
    ).animate(CurvedAnimation(
      parent: _controller,
      curve: Curves.{curve},
    ));
    _controller.forward();
  }}

  @override
  void dispose() {{
    _controller.dispose();
    super.dispose();
  }}

  @override
  Widget build(BuildContext context) {{
    return SlideTransition(
      position: _animation,
      child: widget.child,
    );
  }}
}}
'''

    def _generate_scale_animation(self, duration: int, curve: str, repeat: bool, reverse: bool) -> str:
        return f'''import 'package:flutter/material.dart';

class ScaleAnimationWidget extends StatefulWidget {{
  final Widget child;

  const ScaleAnimationWidget({{super.key, required this.child}});

  @override
  State<ScaleAnimationWidget> createState() => _ScaleAnimationWidgetState();
}}

class _ScaleAnimationWidgetState extends State<ScaleAnimationWidget>
    with SingleTickerProviderStateMixin {{
  late AnimationController _controller;
  late Animation<double> _animation;

  @override
  void initState() {{
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: {duration}),
      vsync: this,
    );
    _animation = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.{curve}),
    );
    _controller.forward();
  }}

  @override
  void dispose() {{
    _controller.dispose();
    super.dispose();
  }}

  @override
  Widget build(BuildContext context) {{
    return ScaleTransition(
      scale: _animation,
      child: widget.child,
    );
  }}
}}
'''

    def _generate_rotation_animation(self, duration: int, curve: str, repeat: bool, reverse: bool) -> str:
        return f'''import 'package:flutter/material.dart';

class RotationAnimationWidget extends StatefulWidget {{
  final Widget child;

  const RotationAnimationWidget({{super.key, required this.child}});

  @override
  State<RotationAnimationWidget> createState() => _RotationAnimationWidgetState();
}}

class _RotationAnimationWidgetState extends State<RotationAnimationWidget>
    with SingleTickerProviderStateMixin {{
  late AnimationController _controller;

  @override
  void initState() {{
    super.initState();
    _controller = AnimationController(
      duration: const Duration(milliseconds: {duration}),
      vsync: this,
    ){"..repeat();" if repeat else "..forward();"}
  }}

  @override
  void dispose() {{
    _controller.dispose();
    super.dispose();
  }}

  @override
  Widget build(BuildContext context) {{
    return RotationTransition(
      turns: _controller,
      child: widget.child,
    );
  }}
}}
'''


handler = VisualDesignHandler()

register_flutter_tool(
    tool_id="generate_theme",
    handler=handler.generate_theme,
    category="Visual Design",
    description="Generate complete Flutter theme with colors, typography, and components",
    params_schema={
        "type": "object",
        "properties": {
            "primaryColor": {"type": "string"},
            "accentColor": {"type": "string"},
            "fontFamily": {"type": "string"},
            "darkMode": {"type": "boolean"},
            "borderRadius": {"type": "number"}
        },
        "required": ["primaryColor"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)

register_flutter_tool(
    tool_id="create_animation",
    handler=handler.create_animation,
    category="Visual Design",
    description="Create Flutter animation with timeline and effects",
    params_schema={
        "type": "object",
        "properties": {
            "animationType": {"type": "string", "enum": ["fade", "slide", "scale", "rotation", "custom"]},
            "duration": {"type": "number"},
            "curve": {"type": "string"},
            "repeat": {"type": "boolean"},
            "reverseOnComplete": {"type": "boolean"}
        },
        "required": ["animationType", "duration"]
    },
    memvid_collections=["flutter-patterns", "flutter-recipes"]
)
