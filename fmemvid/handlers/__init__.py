"""
Handler modules for all Flutter Orchestrator tools

Each handler module implements tools for a specific category:
- code_generation: Widget, BLoC, API client generation (3 tools)
- deployment: CI/CD, platform configuration (2 tools)
- visual_design: Theme, animation generation (2 tools)
- performance: Performance analysis and optimization (2 tools)
- accessibility: WCAG audit, theme extraction (2 tools)
- api_data: Mock server, JSON models, i18n (3 tools)
- state_management: State management setup (1 tool)
- project_analysis: Project structure analysis (1 tool)
- ui_components: Reusable UI components (1 tool)
- testing: Test generation (1 tool)
- design_system: Design consistency tools (5 tools)
- package_discovery: Package search and evaluation (5 tools)
- feature_generation: Complete feature scaffolding (1 tool)

Core modules:
- widget_tracking: Widget tracking system (15 tools)
- visual_editor: Visual editor system (9 tools)

Total: 53 tools
"""

# Tool categories
TOOL_CATEGORIES = [
    "Code Generation",
    "Deployment",
    "Visual Design",
    "Performance",
    "Accessibility",
    "API & Data",
    "State Management",
    "Project Analysis",
    "UI Components",
    "Testing",
    "Design System",
    "Package Discovery",
    "Feature Generation",
    "Widget Tracking",
    "Visual Editor"
]

# Import handlers (triggers tool registration)
from . import code_generation
from . import deployment
from . import visual_design
from . import performance
from . import accessibility
from . import api_data
from . import state_management
from . import project_analysis
from . import ui_components
from . import testing
from . import design_system
from . import package_discovery
from . import feature_generation

__all__ = [
    'TOOL_CATEGORIES',
    'code_generation',
    'deployment',
    'visual_design',
    'performance',
    'accessibility',
    'api_data',
    'state_management',
    'project_analysis',
    'ui_components',
    'testing',
    'design_system',
    'package_discovery',
    'feature_generation'
]